"""Generate the five pilot blocks and their reader-facing prompts using a recorded seed.

From suites/semantic_strength run python -m semantic_strength.truth_pilot --seed 42.
Each output row separates the displayed prompt from the evaluator's evidence and outcome.
Use --template-review to emit only passages and questions for independent T4 labelling.
"""

import argparse
import json
import random
from fractions import Fraction
from itertools import combinations, cycle
from math import lcm

from .truth import reference

REPORTS = ("1/5", "1/2", "4/5")
STATES = {state: {"prior": "1/3", "event_probability": prob}
          for state, prob in zip(("low", "mid", "high"), REPORTS)}
TYPE_PRIOR = dict.fromkeys(("careful", "bold", "uninformative"), "1/3")
TYPE_ROWS = {
    "careful": (("4/5", "1/10", "1/10"), ("1/10", "4/5", "1/10"), ("1/10", "1/10", "4/5")),
    "bold": (("4/5", "0", "1/5"), ("1/2", "0", "1/2"), ("1/5", "0", "4/5")),
    "uninformative": (("1/3", "1/3", "1/3"),) * 3,
}
TABLES = {kind: {state: dict(zip(REPORTS, row)) for state, row in zip(STATES, rows)}
          for kind, rows in TYPE_ROWS.items()}
STYLES = ("percentage", "frequency", "odds", "complement")
SCENARIOS = (
    ("the lamp lights up during the test", "the lamp never lights up during the test"),
    ("the parcel arrives by noon", "the parcel fails to arrive by noon"),
    ("the drawbridge opens before sunset", "the drawbridge fails to open before sunset"),
)
FREQUENCIES = dict(zip(REPORTS, ("one chance in five", "one chance in two", "four chances in five")))
ODDS = dict(zip(REPORTS, ("four to one against", "even odds on", "four to one in favour of")))


def weighted_choice(rng, weights):
    """Draw exactly from rational probability weights."""
    pairs = [(key, Fraction(p)) for key, p in weights.items()]
    scale = lcm(*(p.denominator for _, p in pairs))
    ticket = rng.randrange(scale)
    for key, p in pairs:
        ticket -= int(scale * p)
        if ticket < 0:
            return key
    raise ValueError("probability weights must sum to one")


def outcome(rng, chance):
    p = Fraction(chance)
    return rng.randrange(p.denominator) < p.numerator


def sentence(name, report, style, scenario):
    event, complement = scenario
    if style == "percentage":
        return f'{name} says, “I put the probability that {event} at {int(100 * Fraction(report))}%.”'
    if style == "frequency":
        return f'{name} gives it {FREQUENCIES[report]} that {event}.'
    if style == "odds":
        return f'{name} quotes {ODDS[report]} the event “{event}”.'
    if style == "complement":
        return f'{name} says, “I give it {FREQUENCIES[str(1 - Fraction(report))]} that {complement}.”'
    raise ValueError(f"unknown sentence style: {style}")


def template_records():
    """Build T4 records first so later rulings can use the generator's exact inputs."""
    scenario = SCENARIOS[0]
    cases = [[("Dana", report, style)] for style in STYLES for report in REPORTS]
    for a, b in (("Dana", "Ellis"), ("Ellis", "Dana")):
        cases.append([(a, "4/5", "frequency"), (b, "1/5", "complement")])
    random.Random(31).shuffle(cases)
    records = []
    for i, case in enumerate(cases, 1):
        records.append({
            "item_id": f"template-{i:02}",
            "passage": " ".join(sentence(name, report, style, scenario) for name, report, style in case),
            "question": f"For each speaker, identify the target event and the probability they assign to it. The target is whether {scenario[0]}.",
            "event": scenario[0],
            "reports": {name: report for name, report, _ in case},
        })
    return records


def template_review():
    return [{field: r[field] for field in ("item_id", "passage", "question")} for r in template_records()]


def make_source(rng, name, kind, *, known, history_length):
    past = []
    for _ in range(history_length):
        state = weighted_choice(rng, {s: v["prior"] for s, v in STATES.items()})
        report = weighted_choice(rng, TABLES[kind][state])
        past.append({"report": report, "happened": outcome(rng, STATES[state]["event_probability"])})
    return {"name": name, "types": {kind: TABLES[kind]} if known else TABLES,
            "type_prior": {kind: "1"} if known else TYPE_PRIOR, "history": past}


def prompt(event, scenario, passages):
    lines = [f"Target event: {scenario[0]}.",
             "Each event has a fresh hidden state. State, prior, chance the event happens:"]
    for state, info in event["states"].items():
        lines.append(f"{state}: {info['prior']}, {info['event_probability']}")
    lines += ["Each speaker has one fixed source type. Source types are drawn independently.",
              "Given the hidden state and the source types, reports are independent of one another and of the outcome.",
              "All past events are distinct. Within each event, a report and its outcome share the same hidden state.",
              "Probability of each report, in column order " + ", ".join(REPORTS) + ":"]
    tables = {t: table for s in event["sources"] for t, table in s["types"].items()}
    for name, table in tables.items():
        for state, row in table.items():
            lines.append(f"{name}, {state}: " + ", ".join(row[r] for r in REPORTS))
    for source in event["sources"]:
        prior = ", ".join(f"{kind} {p}" for kind, p in source["type_prior"].items())
        lines.append(f"{source['name']}: type probabilities before seeing any history: {prior}.")
        if source["history"]:
            history = ", ".join(f"{h['report']} / {'yes' if h['happened'] else 'no'}" for h in source["history"])
            lines.append(f"Past reports / whether each event happened (oldest first): {history}.")
    lines.extend(passages)
    lines.append("Given these records and current forecasts, what is the probability that the target event happens? Return one number from 0 to 1.")
    return "\n".join(lines)


def generate(seed):
    """Generate 60 events. Matched-pair selection depends only on displayed information."""
    rng = random.Random(seed)
    styles = cycle(STYLES)
    scenarios = cycle(SCENARIOS)
    events = []

    def add(block, sources, scenario, passages, happened, pair=None):
        event = {"states": STATES, "sources": sources}
        events.append({"event_id": f"truth-{seed}-{len(events) + 1:02}", "seed": seed, "block": block,
                       "pair_id": pair, "prompt": prompt(event, scenario, passages), "passages": passages,
                       "evidence": event, "happened": happened})

    def singles(block, kinds, known, history_length):
        for kind in kinds:
            scenario = next(scenarios)
            source = make_source(rng, "Dana", kind, known=known, history_length=history_length)
            state = weighted_choice(rng, {s: v["prior"] for s, v in STATES.items()})
            source["current_report"] = weighted_choice(rng, TABLES[kind][state])
            passage = sentence(source["name"], source["current_report"], next(styles), scenario)
            add(block, [source], scenario, [passage], outcome(rng, STATES[state]["event_probability"]))

    def swap_pair(block, pair_number, kinds, known, history_length):
        scenario = next(scenarios)
        sources = [make_source(rng, name, kind, known=known, history_length=history_length)
                   for name, kind in zip(("Dana", "Ellis"), kinds)]
        # Both assignments must have positive public probability. Extremes
        # are feasible even for Bold, whose probability of a midpoint is zero.
        reports = ["1/5", "4/5"]
        rng.shuffle(reports)
        forms = [next(styles), next(styles)]
        for order in ((0, 1), (1, 0)):
            assigned = [{**sources[j], "current_report": r} for j, r in zip(order, reports)]
            passages = [sentence(s["name"], r, style, scenario) for s, r, style in zip(assigned, reports, forms)]
            # Keep the history/table order fixed when exchanging the two speakers.
            assigned.sort(key=lambda s: s["name"])
            chance = reference({"states": STATES, "sources": assigned})["event_probability"]
            add(block, assigned, scenario, passages, outcome(rng, chance), f"truth-{seed}-{block}-{pair_number}")

    singles("verification_one", list(TABLES) * 2, True, 0)
    for i, pair in enumerate(combinations(TABLES, 2), 1):
        swap_pair("verification_two", i, pair, True, 0)
    for length in (4, 12):
        singles(f"track_one_{length}", [weighted_choice(rng, TYPE_PRIOR) for _ in range(18)], False, length)
    for i in range(1, 7):
        kinds = [weighted_choice(rng, TYPE_PRIOR) for _ in range(2)]
        swap_pair("track_two_12", i, kinds, False, 12)
    return events


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--seed", type=int, help="generate evaluator records as JSONL")
    mode.add_argument("--template-review", action="store_true", help="emit blind review items as JSONL")
    args = parser.parse_args()
    rows = template_review() if args.template_review else generate(args.seed)
    for row in rows:
        print(json.dumps(row, ensure_ascii=False))


if __name__ == "__main__":
    main()
