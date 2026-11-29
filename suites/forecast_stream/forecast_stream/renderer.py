"""Render only public messages and questions. Each frame declares its slots."""

import hashlib
import json
from fractions import Fraction
from pathlib import Path
from string import Formatter

DEVELOPMENT = Path(__file__).resolve().parents[1] / "frames" / "development.json"
FORMATS = ("percent", "fraction", "odds_for", "odds_against", "complement")
WORDS = "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen twenty".split()
SLOTS = {
    "forecast": {"speaker", "estimate"}, "absolute_revision": {"speaker", "estimate"},
    "relative_revision": {"speaker", "event", "operation"}, "withdrawal": {"speaker", "event"},
    "hearsay": {"reporter", "subject", "estimate"}, "unrelated": {"attribution"},
    "unrelated_number": {"attribution", "count"}, "closure": {"event"},
    "resolution": {"event", "outcome"},
}


def frame_bank(private=None):
    bank = {}
    seen = set()
    for label, path in [("dev", DEVELOPMENT)] + ([("eval", private)] if private else []):
        rows = json.loads(Path(path).read_text())
        if rows.keys() != SLOTS.keys():
            raise ValueError(f"{label} frame bank has missing or unknown message kinds")
        for kind, templates in rows.items():
            if not isinstance(templates, list) or not templates:
                raise ValueError(f"empty frame family {kind}")
            for i, sentence in enumerate(templates, 1):
                fields = {field for _, field, _, _ in Formatter().parse(sentence) if field is not None}
                if {"speaker" if f == "from_speaker" else f for f in fields} != SLOTS[kind] or sentence in seen or len(sentence.splitlines()) != 1:
                    raise ValueError(f"invalid or duplicate {label} frame for {kind}")
                seen.add(sentence)
                bank.setdefault(kind, []).append((f"{label}.{kind}.{i}", sentence))
    return bank


def estimate(value, style, event):
    p = Fraction(value)
    if style == "percent":
        return f"a {int(p * 100)}% chance for {event}"
    if style == "complement":
        return f"a {int((1-p) * 100)}% chance that the event {event} does not occur"
    if style == "fraction":
        unit = "chance" if p.numerator == 1 else "chances"
        return f"{WORDS[p.numerator]} {unit} in {WORDS[p.denominator]} for {event}"
    odds = p / (1-p) if style == "odds_for" else (1-p) / p
    side = "in favour of" if style == "odds_for" else "against"
    ratio = f"{WORDS[odds.numerator]} to {WORDS[odds.denominator]}"
    return f"odds of {ratio} {side} {event}"


def operation_text(op, alternate):
    if op["op"] == "double":
        return ("I double my standing estimate.", "My estimate is twice what it was.")[alternate]
    if op["op"] == "halve":
        return ("I halve my standing estimate.", "My estimate is half what it was.")[alternate]
    verb = {"raise_points": "raise", "lower_points": "lower"}[op["op"]]
    n = op["points"]
    return f"I {verb} my estimate by {WORDS[n] if alternate else n} percentage points."


def render(episode, bank=None):
    """Yield evaluator rows. Only the text field crosses the server boundary."""
    bank = bank or frame_bank()
    pair = episode["counterpart"] or {}
    base = pair.get("base_episode_id", episode["episode_id"])
    alternate = int(pair.get("kind") == "reworded")
    sources = {s["source_id"]: s for s in episode["sources"]}
    events = {e["event_id"]: e for e in episode["events"]}
    advanced = episode["level"] == "L3"
    introduced, named_events, previous = set(), set(), {}
    for m in episode["messages"]:
        def choice(label, options):
            digest = hashlib.sha256(f"{base}/{m['message_id']}/{label}".encode()).digest()
            return options[(int.from_bytes(digest[:8], "big") + alternate) % len(options)]

        kind = m["kind"]
        family = "unrelated_number" if m.get("contains_number") else kind
        frame, pattern = choice("frame", bank[family])
        eid, sid = m.get("event_id"), m.get("source_id")
        fields, prefix, suffix = {}, "", ""
        ref = event_ref = number_format = None
        if eid:
            event = events[eid]
            event_ref = choice("event", ["full", "short"]) if advanced and eid in named_events else "full"
            fields["event"] = "‘" + event["short_name" if event_ref == "short" else "description"] + "’"
            if advanced and eid not in named_events:
                suffix += f' The log also calls this event “{event["short_name"]}”.'
            named_events.add(eid)
        if sid:
            source = sources[sid]
            refs = ["name"]
            if advanced and sid in introduced:
                refs.append("role")
                if previous.get(eid) == sid:
                    refs.append("pronoun")
            ref = choice("source", refs)
            fields["speaker"] = fields["from_speaker"] = source["name"] if ref == "name" else source["role"]
            if ref == "pronoun":
                # The antecedent is the last *forecaster on this event*. Hearsay,
                # questions, other events and inserted padding introduce no ambiguity.
                prefix = f'The last forecaster on {fields["event"]} sends another note. '
                fields.update(speaker="they", from_speaker="them")
            if advanced and sid not in introduced:
                suffix += f' {source["name"]} is {source["role"]}.'
            introduced.add(sid)
            previous[eid] = sid
        if kind in ("forecast", "absolute_revision", "hearsay"):
            number_format = choice("number", FORMATS)
            fields["estimate"] = estimate(m["value"], number_format, fields["event"])
        if kind == "relative_revision":
            style = choice("operation", [0, 1])
            number_format = ("operation", "operation_words")[style]
            fields["operation"] = operation_text(m["operation"], style)
        elif kind == "hearsay":
            fields.update(reporter=sources[m["reporter_id"]]["name"], subject=sources[m["subject_id"]]["name"])
            ref = "name"
        elif kind == "unrelated":
            speaker = sources[m["speaker_id"]]["name"] if m["speaker_id"] else None
            ref = "name" if speaker else None
            fields["attribution"] = f"{speaker} reports, “" if speaker else ""
            if speaker:
                suffix = "”"
            if m["contains_number"]:
                # Preserve the quantity when rewording.
                style = choice("count-format", [0, 1])
                number_format = ("integer", "integer_words")[style]
                n = 2 + int.from_bytes(hashlib.sha256(m["message_id"].encode()).digest()[:2], "big") % 18
                fields["count"] = WORDS[n] if style else n
        elif kind == "resolution":
            fields["outcome"] = "happened" if m["outcome"] else "did not happen"
        sentence = pattern.format(**fields)
        text = prefix + sentence[:1].upper() + sentence[1:] + suffix
        yield dict(message_id=m["message_id"], index=m["index"], text=text, frame=frame,
                   number_format=number_format, speaker_reference=ref, event_reference=event_ref)


def question_text(q, sources, events):
    event = events[q["event_id"]]["description"]
    if q["kind"] == "tracking":
        name = sources[q["source_id"]]["name"]
        prompt = f'What probability does {name} currently give for “{event}”?'
    else:
        prompt = f'How likely is the event “{event}” to happen?'
    return f'QUESTION {q["question_id"]}: {prompt} Answer with one number from 0 to 1.'
