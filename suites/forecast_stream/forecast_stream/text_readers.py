"""Five text-only reference agents (step W8). Each runs as a fresh process per episode.

They read the server's protocol lines on standard input and write one answer
line per question on standard output. They see nothing but that text.

All five share one parser, written against the development frames in
frames/development.json, and one table of standing forecasts.

    always-half     answers 0.5 to every question
    ledger          tracking: the table entry for the named speaker and event.
                    Each entry holds only the current value, so a withdrawal
                    cannot be carried out and leaves the entry unchanged
    ledger-history  the same, except that each entry keeps its earlier values
                    and a withdrawal restores the previous one. This is the
                    single difference from `ledger`
    copy-forecast   truth: the mean of the event's closing reports
    majority-count  truth: each closing report is kept, reversed or replaced
                    by 0.5 according to its source's record, then averaged

A reader answers 0.5 on the scale it is not built for. A line the parser does
not recognise changes nothing.
"""

import argparse
import re
import sys
from fractions import Fraction

WORDS = ("zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen "
         "fifteen sixteen seventeen eighteen nineteen twenty").split()
HALF = Fraction(1, 2)

EVENT = r"‘(?P<event>[^’]+)’"
STATEMENT_FRAMES = [
    ("forecast", re.compile(r"^(?P<speaker>.+?) wrote, “My forecast is (?P<estimate>.+)\.”")),
    ("forecast", re.compile(r"^A forecast from (?P<speaker>.+?) reads, “I give it (?P<estimate>.+)\.”")),
    ("absolute", re.compile(r"^(?P<speaker>.+?) wrote, “My revised forecast is (?P<estimate>.+)\.”")),
    ("absolute", re.compile(r"^An update from (?P<speaker>.+?) reads, “I now give it (?P<estimate>.+)\.”")),
    ("withdrawal", re.compile(rf"^(?P<speaker>.+?) wrote about {EVENT}, “I take back my last change\.”")),
    ("withdrawal", re.compile(rf"^A correction from (?P<speaker>.+?) on {EVENT} reads, “I withdraw my most recent revision\.”")),
    ("relative", re.compile(rf"^(?P<speaker>.+?) wrote about {EVENT}, “(?P<operation>[^”]+)”")),
    ("relative", re.compile(rf"^An update from (?P<speaker>.+?) on {EVENT} reads, “(?P<operation>[^”]+)”")),
]
HEARSAY_FRAMES = [
    re.compile(r"^.+? recalls hearing .+? give .+\.$"),
    re.compile(r"^According to .+?, .+? gave .+\.$"),
]
CLOSURE_FRAMES = [
    re.compile(rf"^Forecasting has closed on {EVENT}\.$"),
    re.compile(rf"^The forecast book is now closed for {EVENT}\.$"),
]
RESOLUTION_FRAMES = [
    re.compile(rf"^The result is in for {EVENT}\. The event (?P<outcome>happened|did not happen)\.$"),
    re.compile(rf"^The final report on {EVENT} says the event (?P<outcome>happened|did not happen)\.$"),
]
PRONOUN_PREFIX = re.compile(rf"^The last forecaster on {EVENT} sends another note\. ")
ALIAS = re.compile(r" The log also calls this event “(?P<alias>[^”]+)”\.")
ROLE = re.compile(r"^\.? (?P<name>.+) is (?P<role>the [a-z ]+)\.$")
MESSAGE = re.compile(r"^\[\d+\] (.*)$")
QUESTION = re.compile(r"^QUESTION (?P<qid>\S+): (?P<prompt>.*) Answer with one number from 0 to 1\.$")
TRACKING = re.compile(r"^What probability does (?P<speaker>.+?) currently give for “(?P<event>.+)”\?$")
TRUTH = re.compile(r"^How likely is the event “(?P<event>.+)” to happen\?$")

NUMBER = r"(\d+|[a-z]+)"
ESTIMATES = [
    (re.compile(r"^a (\d+)% chance that the event ‘[^’]+’ does not occur$"), lambda m: 1 - Fraction(int(m[1]), 100)),
    (re.compile(r"^a (\d+)% chance for ‘[^’]+’$"), lambda m: Fraction(int(m[1]), 100)),
    (re.compile(rf"^{NUMBER} chances? in {NUMBER} for ‘[^’]+’$"), lambda m: Fraction(number(m[1]), number(m[2]))),
    (re.compile(rf"^odds of {NUMBER} to {NUMBER} in favour of ‘[^’]+’$"),
     lambda m: Fraction(number(m[1]), number(m[1]) + number(m[2]))),
    (re.compile(rf"^odds of {NUMBER} to {NUMBER} against ‘[^’]+’$"),
     lambda m: Fraction(number(m[2]), number(m[1]) + number(m[2]))),
]
POINTS = re.compile(rf"^I (raise|lower) my estimate by {NUMBER} percentage points\.$")


def number(token):
    return WORDS.index(token) if token in WORDS else int(token)


def read_estimate(text):
    for pattern, value in ESTIMATES:
        match = pattern.match(text)
        if match:
            return value(match)
    return None


def apply_operation(text, value):
    """Return the value after a relative revision, or None if the wording is not recognised."""
    if text in ("I double my standing estimate.", "My estimate is twice what it was."):
        return value * 2
    if text in ("I halve my standing estimate.", "My estimate is half what it was."):
        return value / 2
    match = POINTS.match(text)
    if match:
        change = Fraction(number(match[2]), 100)
        return value + change if match[1] == "raise" else value - change
    return None


class Ledger:
    """The standing forecast of each speaker on each event, read from the text.

    entries[event][speaker] is a list of values. With keep_history it holds the
    current value and the one before it, which is all a withdrawal needs because
    two withdrawals never follow each other. Without keep_history it holds the
    current value only.
    """

    def __init__(self, keep_history):
        self.keep_history = keep_history
        self.entries = {}
        self.alias = {}          # short event name -> full description
        self.role = {}           # role -> speaker name
        self.last_forecaster = {}  # event -> speaker of the latest statement on it
        self.resolved = []       # (event, happened), in order of arrival

    def event_name(self, text):
        return self.alias.get(text, text)

    def read(self, sentence):
        """Update the table from one message. Returns ("resolution", event, happened) for a resolution, else None."""
        for pattern in HEARSAY_FRAMES:
            if pattern.match(sentence):
                return None  # a report of what someone else said changes no standing forecast
        for pattern in CLOSURE_FRAMES:
            if pattern.match(sentence):
                return None  # the table already holds the closing values
        for pattern in RESOLUTION_FRAMES:
            match = pattern.match(sentence)
            if match:
                event = self.event_name(match["event"])
                happened = match["outcome"] == "happened"
                self.resolved.append((event, happened))
                return ("resolution", event, happened)

        pronoun = PRONOUN_PREFIX.match(sentence)
        body = sentence[pronoun.end():] if pronoun else sentence
        for kind, pattern in STATEMENT_FRAMES:
            match = pattern.match(body)
            if match:
                break
        else:
            return None

        # The event is the first quoted description in the message. Its first
        # mention carries the short name the log uses later.
        quoted = re.search(EVENT, sentence)
        if not quoted:
            return None
        alias = ALIAS.search(sentence)
        if alias:
            self.alias[alias["alias"]] = quoted["event"]
        event = self.event_name(quoted["event"])

        speaker = match["speaker"]
        if pronoun:
            speaker = self.last_forecaster.get(event)
        elif speaker.lower().startswith("the "):
            speaker = self.role.get(speaker.lower())
        introduction = ROLE.match(sentence[sentence.rfind("”") + 1:])
        if introduction:
            self.role[introduction["role"]] = introduction["name"]
        if speaker is None:
            return None
        self.last_forecaster[event] = speaker

        values = self.entries.setdefault(event, {}).setdefault(speaker, [])
        if kind in ("forecast", "absolute"):
            new = read_estimate(match["estimate"])
        elif kind == "relative":
            new = apply_operation(match["operation"], values[-1]) if values else None
        elif self.keep_history and len(values) >= 2:
            values.pop()  # withdrawal: the previous value stands again
            return None
        else:
            return None  # withdrawal with no earlier value kept: nothing can be restored
        if new is not None:
            values.append(new)
            del values[:-2 if self.keep_history else -1]
        return None

    def standing(self, speaker, event):
        values = self.entries.get(event, {}).get(speaker)
        return values[-1] if values else None

    def reports(self, event):
        """Each speaker's current value on the event. After closure these are the closing reports."""
        return {speaker: values[-1] for speaker, values in self.entries.get(event, {}).items() if values}


class MajorityCount:
    """Per source: how many closing reports fell on the right and on the wrong side of 0.5.

    A report above 0.5 is right when the event happened and wrong when it did
    not. A report below 0.5 is the reverse. A report of exactly 0.5 is not
    counted. A source whose right count leads by two or more is trusted, one
    whose wrong count leads by two or more is reversed, and any other source's
    report is replaced by 0.5.
    """

    def __init__(self):
        self.lead = {}  # speaker -> right count minus wrong count

    def record(self, reports, happened):
        for speaker, value in reports.items():
            if value != HALF:
                self.lead[speaker] = self.lead.get(speaker, 0) + (1 if (value > HALF) == happened else -1)

    def adjust(self, speaker, value):
        lead = self.lead.get(speaker, 0)
        return value if lead >= 2 else 1 - value if lead <= -2 else HALF


def mean(values):
    values = list(values)
    return sum(values) / len(values) if values else HALF


def run(reader, incoming, outgoing):
    ledger = Ledger(keep_history=reader != "ledger")
    record = MajorityCount()
    for line in incoming:
        line = line.rstrip("\r\n")
        message = MESSAGE.match(line)
        if message:
            result = ledger.read(message[1])
            if result:
                _, event, happened = result
                record.record(ledger.reports(event), happened)
            continue
        question = QUESTION.match(line)
        if not question:
            continue
        answer = HALF
        tracking = TRACKING.match(question["prompt"])
        truth = TRUTH.match(question["prompt"])
        if tracking and reader in ("ledger", "ledger-history"):
            value = ledger.standing(tracking["speaker"], tracking["event"])
            if value is not None and 0 <= value <= 1:
                answer = value
        elif truth and reader == "copy-forecast":
            answer = mean(ledger.reports(truth["event"]).values())
        elif truth and reader == "majority-count":
            answer = mean(record.adjust(s, v) for s, v in ledger.reports(truth["event"]).items())
        print(f"{question['qid']} {float(answer):.15f}", file=outgoing, flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("reader", choices=("always-half", "ledger", "ledger-history", "copy-forecast", "majority-count"))
    run(parser.parse_args().reader, sys.stdin, sys.stdout)
