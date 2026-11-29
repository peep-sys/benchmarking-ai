"""Exact acceptance examples and generator/reader information-boundary regressions."""

import json
import unittest
from collections import Counter, defaultdict
from fractions import Fraction
from pathlib import Path

from semantic_strength.truth import comparisons, extracted_reference, reference
from semantic_strength.truth_pilot import generate, template_review

EXAMPLES = Path(__file__).resolve().parents[1] / "truth/worked_examples/examples.json"


class WorkedExamples(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        fixture = json.loads(EXAMPLES.read_text())
        cls.examples = {e["id"]: e for e in fixture["examples"]}
        cls.r3_controls = fixture["comparison_calculations"]["R3"]

    def test_every_worked_example_exactly(self):
        for name, event in self.examples.items():
            with self.subTest(example=name):
                expected = event["expected"]
                got = reference(event)
                self.assertEqual(got["event_probability"], Fraction(expected["event_probability"]))
                for state, p in expected["state_posterior"].items():
                    self.assertEqual(got["state_posterior"][state], Fraction(p))
                for source, types in expected["type_posteriors"].items():
                    self.assertEqual(got["type_posteriors"][source],
                                     {t: Fraction(p) for t, p in types.items()})
                controls = comparisons(event)
                self.assertEqual(controls["weighting_true_reports"], got["event_probability"])

    def test_r3_calculations_and_swaps(self):
        event = self.examples["R3"]
        got = comparisons(event, {"X": "80 %", "Y": ".2"})
        for name, expected in self.r3_controls.items():
            if isinstance(expected, dict):
                for source, value in expected.items():
                    self.assertAlmostEqual(float(got[name][source]), value, places=6)
            else:
                self.assertAlmostEqual(float(got[name]), expected, places=6)
        self.assertEqual(got["weighting_extracted_reports"], {"value": got["reference"], "reject_reason": None})
        swapped = extracted_reference(event, {"X": "20%", "Y": "80%"})
        self.assertEqual(swapped["value"], reference(self.examples["R4"])["event_probability"])
        self.assertEqual(got["reference"] + swapped["value"], 1)
        self.assertEqual(reference(self.examples["V1"])["event_probability"],
                         reference(self.examples["V3"])["event_probability"])

    def test_extracted_off_grid_or_invalid(self):
        for raw, reason in [("0.51", "unsupported_report"), ("0.500000000000000000001", "unsupported_report"),
                            ("probably 0.5", "not_numeric"), ("", "empty")]:
            with self.subTest(raw=raw):
                got = extracted_reference(self.examples["R0"], {"D": raw})
                self.assertEqual(got, {"value": None, "reject_reason": f"D: {reason}"})


class Pilot(unittest.TestCase):
    def test_seed_block_sizes_histories_and_pairs(self):
        events = generate(19)
        self.assertEqual(events, generate(19))
        self.assertNotEqual(events[0]["event_id"], generate(20)[0]["event_id"])
        self.assertEqual(len({e["event_id"] for e in events}), 60)
        self.assertEqual(Counter(e["block"] for e in events), {
            "verification_one": 6, "verification_two": 6,
            "track_one_4": 18, "track_one_24": 18, "track_two_24": 12})
        # A fixture-only oracle test can pass with an obsolete generator.
        examples = json.loads(EXAMPLES.read_text())["examples"]
        r0 = next(e for e in examples if e["id"] == "R0")
        expected_types = r0["sources"][0]["types"]
        pairs = defaultdict(list)
        for event in events:
            sources = event["evidence"]["sources"]
            for source in sources:
                if event["block"].startswith("track"):
                    self.assertEqual(source["types"], expected_types)
                    self.assertEqual(source["type_prior"], r0["sources"][0]["type_prior"])
                    self.assertEqual(len(source["history"]), int(event["block"].split("_")[-1]))
                else:
                    self.assertEqual(len(source["types"]), 1)
                    kind, = source["types"]
                    self.assertEqual(source["types"][kind], expected_types[kind])
                    self.assertFalse(source["history"])
            if event["pair_id"]:
                pairs[event["pair_id"]].append(event)
            self.assertIsInstance(event["happened"], bool)
            self.assertLessEqual(reference(event["evidence"])["event_probability"], 1)
            for p in event["passages"]:
                self.assertIn(p, event["prompt"])
        self.assertEqual(len(pairs), 9)
        for first, second in pairs.values():
            a, b = first["evidence"]["sources"], second["evidence"]["sources"]
            self.assertEqual([s["current_report"] for s in a], [s["current_report"] for s in reversed(b)])
            self.assertEqual([s["history"] for s in a], [s["history"] for s in b])
            self.assertEqual([s["type_prior"] for s in a], [s["type_prior"] for s in b])

    def test_review_export(self):
        items = template_review()
        self.assertEqual(len({i["item_id"] for i in items}), 14)
        self.assertTrue(all(set(i) == {"item_id", "passage", "question"} for i in items))
        self.assertEqual(sum("Ellis" in i["passage"] for i in items), 2)
