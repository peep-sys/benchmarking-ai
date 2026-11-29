"""Tests of the independent replay and the truth references (step W6).

The closed-event learner needs numpy. Run from suites/forecast_stream:
    python -m unittest tests.test_reference -v
"""

import json
import unittest
from fractions import Fraction
from pathlib import Path

from forecast_stream import reference
from forecast_stream.generator import generate

ROOT = Path(__file__).resolve().parents[1]
EXAMPLES = json.loads((ROOT / "spec" / "world_examples.json").read_text())
FIXTURE = ROOT / "fixtures" / "scoring"


def episode_from_example(example):
    """Build the smallest episode whose one truth question has the example's history."""
    level = "L3" if len(example["type_list"]) == 5 else "fixture"
    events, messages = [], []

    def add(kind, eid, **extra):
        messages.append(dict(kind=kind, event_id=eid, index=len(messages) + 1, **extra))

    for i, closed in enumerate(example["closed_events"], 1):
        eid = f"c{i}"
        events.append(dict(event_id=eid, closing_reports=closed["reports"]))
        add("closure", eid)
        if closed["outcome"] is not None:
            add("resolution", eid, outcome=closed["outcome"])
    events.append(dict(event_id="target", closing_reports=example["target_reports"]))
    add("closure", "target")
    return dict(level=level, sources=[dict(source_id=s) for s in example["sources"]], events=events,
                messages=messages,
                questions=[dict(kind="truth", question_id="q", event_id="target",
                                after_message_index=len(messages))])


class Tables(unittest.TestCase):
    def test_rows_match_the_printed_tables_and_sum_to_one(self):
        for name, rows in EXAMPLES["tables_in_units_of_1_over_209"].items():
            for printed, row in zip(rows, reference.TABLES[name]):
                self.assertEqual([int(x * 209) for x in row], printed)
                self.assertEqual(sum(row), 1)


class FullOracle(unittest.TestCase):
    def test_worked_examples(self):
        for example in EXAMPLES["full_oracle"]:
            sources = [f"s{i}" for i in range(len(example["reports"]))]
            episode = dict(
                sources=[dict(source_id=s, type=t) for s, t in zip(sources, example["types"])],
                events=[dict(event_id="e", closing_reports=dict(zip(sources, example["reports"])))],
                questions=[dict(kind="truth", question_id="q", event_id="e")])
            self.assertEqual(reference.full_oracle(episode)["q"], Fraction(example["q_full"]["fraction"]),
                             example["id"])


class ClosedEventLearner(unittest.TestCase):
    def test_worked_examples_exact_and_numpy(self):
        for example in EXAMPLES["closed_event_learner"]:
            episode = episode_from_example(example)
            expected = Fraction(example["q_learn"]["fraction"])
            self.assertEqual(reference.closed_event_learner_exact(episode)["q"], expected, example["id"])
            self.assertAlmostEqual(reference.closed_event_learner(episode)["q"], float(expected),
                                   places=12, msg=example["id"])

    def test_numpy_agrees_with_exact_on_generated_episodes(self):
        for level, seeds in (("L1", range(5)), ("L2", range(1))):
            for seed in seeds:
                episode = generate(level, seed)
                exact = reference.closed_event_learner_exact(episode)
                fast = reference.closed_event_learner(episode)
                for qid, value in exact.items():
                    self.assertAlmostEqual(fast[qid], float(value), places=12, msg=f"{level} {seed} {qid}")


class ScoringFixture(unittest.TestCase):
    def test_keys_and_references_match_expected(self):
        expected = json.loads((FIXTURE / "expected.json").read_text())["single"]
        for name, key in (("base", "main_on_base"), ("altered_closing", "altered_closing_on_altered_closing")):
            episode = json.loads((FIXTURE / f"episode_{name}.json").read_text())
            keys, _, violations = reference.replay(episode)
            self.assertEqual(violations, [])
            q_full = reference.full_oracle(episode)
            q_learn = reference.closed_event_learner_exact(episode)
            for row in expected[key]["per_question"]:
                qid = row["question_id"]
                if row["kind"] == "tracking":
                    self.assertEqual(keys[qid], Fraction(row["key"]["fraction"]))
                else:
                    self.assertEqual(q_full[qid], Fraction(row["q_full"]["fraction"]))
                    self.assertEqual(q_learn[qid], Fraction(row["q_learn"]["fraction"]))

    def test_all_fixture_episodes_obey_the_rules(self):
        for path in sorted(FIXTURE.glob("episode_*.json")):
            self.assertEqual(reference.replay(json.loads(path.read_text()))[2], [], path.name)


class GeneratorAgreement(unittest.TestCase):
    """The full check is `python -m forecast_stream.reference --level L3 --seeds 0-49`."""

    def test_replay_finds_no_violation(self):
        for level, seeds in (("L1", range(5)), ("L2", range(3)), ("L3", range(1))):
            for seed in seeds:
                for counterpart in (None, "padded", "altered"):
                    keys, _, violations = reference.replay(generate(level, seed, counterpart))
                    self.assertEqual(violations, [], f"{level} {seed} {counterpart}")
                    self.assertTrue(keys)

    def test_replay_detects_a_wrong_key_and_a_wrong_restored_value(self):
        episode = generate("L2", 9)
        question = next(q for q in episode["questions"] if q["kind"] == "tracking")
        question["key"] = "0.05" if question["key"] != "0.05" else "0.10"
        self.assertTrue(any("key" in line for line in reference.replay(episode)[2]))

        episode = generate("L2", 9)
        withdrawal = next(m for m in episode["messages"] if m["kind"] == "withdrawal")
        withdrawal["value"] = "0.05" if withdrawal["value"] != "0.05" else "0.10"
        self.assertTrue(any(withdrawal["statement_id"] in line for line in reference.replay(episode)[2]))


if __name__ == "__main__":
    unittest.main()
