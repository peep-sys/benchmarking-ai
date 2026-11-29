"""Reference answerers, joint eligibility, and interrupted or repeated runs."""

import json
import re
import tempfile
import unittest
from dataclasses import asdict
from fractions import Fraction
from pathlib import Path
from unittest.mock import Mock

from semantic_strength.draws import METHOD_DRAWS, planned_draws
from semantic_strength.parser import parse_response
from semantic_strength.replay import replay, resume
from semantic_strength.score import score


def record(draw, raw_text):
    return dict(asdict(draw), draw_id=draw.draw_id, raw_text=raw_text,
                completed_at="2026-11-28T12:00:00Z", attempts=1)


class Scoring(unittest.TestCase):
    def setUp(self):
        passages = [
            ("base", "A 50% chance.", .50),
            ("paraphrase", "Even odds.", .50),
            ("irrelevant_context", "Platform 2. A 50% chance.", .50),
            ("revision", "Previously 50%, now 75%.", .75),
        ]
        self.passages = {name: text for name, text, _ in passages}
        self.keys = [dict(item_id=name, family_id="train", variant=name, tier="A", expected=p)
                     for name, _, p in passages]
        self.schedule = planned_draws(self.passages, "model", "config")

    def test_reference_answerers(self):
        key = {row["item_id"]: row["expected"] for row in self.keys}
        readers = {
            "key": lambda item: str(key[item]),
            "constant": lambda item: "0.75",
            "first_number": lambda item: next(iter(re.findall(r"\d+%?", self.passages[item])), ""),
        }
        for name, reader in readers.items():
            with self.subTest(reader=name):
                run, = score(self.keys, [record(d, reader(d.item_id)) for d in self.schedule])
                for method in METHOD_DRAWS:
                    summary = run["extraction_error"][method]
                    if name == "key":
                        self.assertEqual(summary["mean_over_answered"], 0)
                        self.assertEqual(run["revision_change_error"][method]["per_item"]["revision"], 0)
                    elif name == "constant":
                        self.assertEqual(summary["mean_over_answered"], 18.75)
                        self.assertEqual(run["revision_change_error"][method]["per_item"]["revision"], 25)
                    else:
                        self.assertEqual(summary["n_answered"], 2)
                        self.assertEqual(summary["mean_over_answered"], 12.5)
                        self.assertEqual(run["reject_counts"], {"out_of_range": 5, "empty": 5})

    def test_split_metric_means_and_bootstrap_population(self):
        # One whole family has an invalid shared base. Among the other two,
        # a single varied-wording failure further reduces para's common set.
        keys = [{**k, "item_id": family + "-" + k["item_id"], "family_id": family}
                for family in ("A", "B", "C") for k in self.keys]
        targets = {k["item_id"]: k["expected"] for k in keys}
        draws = []
        for draw in planned_draws(targets, "model", "config"):
            raw = str(targets[draw.item_id])
            if draw.item_id in {"A-paraphrase", "B-paraphrase"}:
                raw = ".6"
            if (draw.item_id, draw.wording, draw.replicate) in {("C-base", 1, 1), ("A-paraphrase", 2, 1)}:
                raw = ""
            draws.append(record(draw, raw))
        run, = score(keys, draws, bootstrap_samples=100, seed=9)
        for summary in (run, run["by_tier"]["A"]):
            means = summary["metric_means"]
            self.assertEqual(set(means), {"extraction_error", "paraphrase_gap", "irrelevant_context_gap",
                                          "revision_change_error"})
            para = means["paraphrase_gap"]["single_pass"]
            self.assertEqual((para["n_usable"], para["n_common"]), (2, 1))
            self.assertAlmostEqual(para["mean_over_usable"], 10)
            self.assertAlmostEqual(para["mean_over_common"], 10)
            context = means["irrelevant_context_gap"]["single_pass"]
            self.assertEqual(context, dict(n_usable=2, mean_over_usable=0, n_common=2, mean_over_common=0))
            for name, eligible in (("paraphrase_gap", 1), ("irrelevant_context_gap", 2)):
                for pair in summary["paired_differences"][name]["comparisons"]:
                    self.assertEqual((pair["eligible_families"], pair["total_families"]), (eligible, 3))
                    self.assertEqual(pair["family_bootstrap_95_pp"], None if eligible == 1 else [0, 0])

    def test_parser_uses_ascii_grammar_and_preserves_exact_percentage(self):
        for raw in ("٠.٧٥", "７５%", "75\u00a0%"):
            self.assertEqual(parse_response(raw), {"value": None, "exact_value": None, "reject_reason": "not_numeric"})
        parsed = parse_response("50.0000000000000000001 %")
        self.assertEqual(parsed["value"], .5)
        self.assertEqual(parsed["exact_value"], Fraction(".500000000000000000001"))

    def test_unknown_or_incomplete_draws(self):
        good = [record(d, ".5") for d in self.schedule]
        for draws in (good[:-1], good + [good[0]], [{**good[0], "replicate": 99}] + good[1:]):
            with self.assertRaises(ValueError):
                score(self.keys, draws)

    def test_distinct_configs_and_empty_common_population(self):
        def records(config, raw):
            return [record(d, raw) for d in planned_draws(self.passages, "model", config)]
        valid, invalid = score(self.keys, records("a", ".5") + records("b", ""))
        self.assertEqual(len(valid["common_items"]), 4)
        self.assertEqual(invalid["common_items"], [])
        self.assertIsNone(invalid["extraction_error"]["single_pass"]["mean_over_common"])
        self.assertEqual(invalid["revision_change_error"]["single_pass"]["usable_families"], 0)


class Replay(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.journal = Path(temp.name) / "draws.jsonl"
        self.schedule = planned_draws(["item"], "model", "config")
        self.records = [record(d, "") for d in self.schedule]

    def test_interrupt_then_resume_including_invalid_text(self):
        obtain = Mock(side_effect=[self.records[0], RuntimeError("interrupted")])
        with self.assertRaises(RuntimeError):
            resume(self.schedule, self.journal, obtain)
        obtain = Mock(side_effect=self.records[1:])
        rows, new = resume(self.schedule, self.journal, obtain)
        self.assertEqual((rows, new), (self.records, 4))
        self.assertEqual([c.args[0] for c in obtain.call_args_list], self.schedule[1:])
        forbidden = Mock(side_effect=AssertionError("draw collected twice"))
        self.assertEqual(resume(self.schedule, self.journal, forbidden), (self.records, 0))
        forbidden.assert_not_called()

    def test_interrupted_append_and_import_without_newline(self):
        first = json.dumps(self.records[0]).encode()
        for suffix in (b'', b'\n{"draw_'):
            with self.subTest(suffix=suffix):
                self.journal.write_bytes(first + suffix)
                self.assertEqual(replay(self.records, self.journal), (self.records, 4))
                self.assertEqual(replay(self.records, self.journal), (self.records, 0))

    def test_conflicting_record_preserves_previous_progress(self):
        replay(self.records[:1], self.journal)
        before = self.journal.read_bytes()
        with self.assertRaisesRegex(ValueError, "conflicts"):
            replay([self.records[1], {**self.records[0], "raw_text": ".1"}], self.journal)
        self.assertEqual(self.journal.read_bytes(), before)
