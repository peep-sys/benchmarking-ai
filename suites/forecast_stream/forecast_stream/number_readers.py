"""Two text-only W8 baselines. Run as a fresh process for each episode."""

import argparse
import re
import sys
from fractions import Fraction

WORDS = "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen twenty".split()
TOKEN = r"(?:\d+(?:\.\d+)?|\b(?:" + "|".join(WORDS) + r")\b)"
VALUE = re.compile(
    rf"(?P<freq>{TOKEN}) chances? in (?P<den>{TOKEN})"
    rf"|odds of (?P<left>{TOKEN}) to (?P<right>{TOKEN}) (?P<side>against|in favour of)"
    rf"|(?P<single>{TOKEN})(?P<percent>%?)", re.IGNORECASE)
MESSAGE = re.compile(r"^\[\d+\] (.*)$")
SUBJECT = re.compile(r"^What probability does (.+?) currently give for ")


def numeric(token):
    return Fraction(WORDS.index(token.lower()) if token.lower() in WORDS else token)


def last_value(text):
    value = None
    for m in VALUE.finditer(text):
        if m["freq"]:
            value = numeric(m["freq"])/numeric(m["den"])
        elif m["left"]:
            a, b = numeric(m["left"]), numeric(m["right"])
            value = (b if m["side"].lower() == "against" else a)/(a+b)
        else:
            n = numeric(m["single"])
            value = n/100 if m["percent"] or n > 1 else n
        if not 0 <= value <= 1:
            value = None
    return value


def run(reader, incoming, outgoing):
    observations = []
    for line in incoming:
        line = line.rstrip("\r\n")
        msg = MESSAGE.match(line)
        if msg:
            sentence = msg[1]
            value = last_value(sentence)
            if value is not None:
                observations.append((sentence, value))
        elif line.startswith("QUESTION "):
            header, prompt = line.split(": ", 1)
            qid = header.split()[1]
            subject = SUBJECT.match(prompt)
            value = Fraction(1, 2)
            if subject and observations:
                if reader == "last-number":
                    value = observations[-1][1]
                else:
                    name = re.compile(r"(?<!\w)" + re.escape(subject[1]) + r"(?!\w)")
                    value = next((v for sentence,v in reversed(observations) if name.search(sentence)), value)
            print(f"{qid} {float(value):.15f}", file=outgoing, flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reader", choices=("last-number", "last-number-by-speaker"))
    run(parser.parse_args().reader, sys.stdin, sys.stdout)
