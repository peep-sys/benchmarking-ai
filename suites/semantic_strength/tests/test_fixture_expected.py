"""Checks the scorer against hand-computed values (step E1 of the execution plan).

Owner: Claude. The scorer under test is Codex's.

The test needs two callables from the package at suites/semantic_strength/semantic_strength:

    semantic_strength.parser.parse_response(raw_text: str) -> mapping
        with keys "value" (float from 0 to 1, or None) and "reject_reason"
        (None, "empty", "not_numeric" or "out_of_range").

    semantic_strength.score.score_files(draws_path, key_path) -> mapping
        with the same keys and nesting as fixtures/scorer/expected.json,
        for these keys: rejected_draws, valid_draw_count, total_draw_count,
        answers, coverage, common_items, extraction_error, invariance_gap,
        revision_change_error, cost. Method names are those in
        semantic_strength.draws.METHOD_DRAWS.

Until those exist, the tests that need them are skipped and the tests of the
fixture's own consistency still run.

Run from suites/semantic_strength:  python3 -m unittest discover -s tests -v
"""

import json
import math
import sys
import unittest
from pathlib import Path

SUITE = Path(__file__).resolve().parent.parent
FIXTURE = SUITE / "fixtures" / "scorer"
sys.path.insert(0, str(SUITE))

EXPECTED = json.loads((FIXTURE / "expected.json").read_text())
PARSER_CASES = json.loads((FIXTURE / "parser_cases.json").read_text())["cases"]
TOLERANCE_POINTS = EXPECTED["units"]["tolerance_points"]
# Answers are probabilities; one percentage point is 0.01.
TOLERANCE_PROBABILITY = TOLERANCE_POINTS / 100


def read_jsonl(path):
    return [json.loads(line) for line in path.read_text().splitlines() if line]


def load(module_name, attribute):
    try:
        module = __import__(module_name, fromlist=[attribute])
        return getattr(module, attribute)
    except (ImportError, AttributeError) as error:
        raise unittest.SkipTest(f"{module_name}.{attribute} is not available yet: {error}")


class FixtureConsistency(unittest.TestCase):
    """The fixture files agree with each other and with the formats in the plan."""

    def setUp(self):
        self.draws = read_jsonl(FIXTURE / "draws.jsonl")
        self.key = read_jsonl(FIXTURE / "key.jsonl")

    def test_counts(self):
        self.assertEqual(len(self.key), 8)
        self.assertEqual(len(self.draws), EXPECTED["total_draw_count"])
        self.assertEqual(len({d["draw_id"] for d in self.draws}), len(self.draws))

    def test_draw_identifier_format(self):
        for d in self.draws:
            expected_id = (
                f'{d["item_id"]}|{d["model"]}|{d["config_id"]}|w{d["wording"]}|r{d["replicate"]}'
            )
            self.assertEqual(d["draw_id"], expected_id)

    def test_each_item_has_the_five_planned_draws(self):
        planned = {(1, 1), (1, 2), (1, 3), (2, 1), (3, 1)}
        for k in self.key:
            got = {(d["wording"], d["replicate"]) for d in self.draws if d["item_id"] == k["item_id"]}
            self.assertEqual(got, planned, k["item_id"])

    def test_every_family_has_the_four_variants(self):
        variants = {"base", "paraphrase", "irrelevant_context", "revision"}
        for family in {k["family_id"] for k in self.key}:
            got = {k["variant"] for k in self.key if k["family_id"] == family}
            self.assertEqual(got, variants, family)

    def test_rejected_draws_exist(self):
        ids = {d["draw_id"] for d in self.draws}
        for draw_id in EXPECTED["rejected_draws"]:
            self.assertIn(draw_id, ids)


class Parser(unittest.TestCase):
    def test_parser_cases(self):
        parse_response = load("semantic_strength.parser", "parse_response")
        for case in PARSER_CASES:
            with self.subTest(raw_text=case["raw_text"]):
                result = parse_response(case["raw_text"])
                self.assertEqual(result["reject_reason"], case["reject_reason"])
                if case["value"] is None:
                    self.assertIsNone(result["value"])
                else:
                    self.assertTrue(
                        math.isclose(result["value"], case["value"], abs_tol=TOLERANCE_PROBABILITY)
                    )

    def test_fixture_draws(self):
        parse_response = load("semantic_strength.parser", "parse_response")
        rejected = EXPECTED["rejected_draws"]
        valid = 0
        for d in read_jsonl(FIXTURE / "draws.jsonl"):
            with self.subTest(draw_id=d["draw_id"]):
                result = parse_response(d["raw_text"])
                self.assertEqual(result["reject_reason"], rejected.get(d["draw_id"]))
                valid += result["value"] is not None
        self.assertEqual(valid, EXPECTED["valid_draw_count"])


class Scorer(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        score_files = load("semantic_strength.score", "score_files")
        cls.got = score_files(FIXTURE / "draws.jsonl", FIXTURE / "key.jsonl")

    def assert_matches(self, got, expected, tolerance, path):
        """Compare nested mappings. Numbers use the tolerance; None means no usable value."""
        if isinstance(expected, dict):
            self.assertIsInstance(got, dict, path)
            self.assertEqual(set(got), set(expected), path)
            for name, value in expected.items():
                self.assert_matches(got[name], value, tolerance, f"{path}.{name}")
        elif expected is None:
            self.assertIsNone(got, path)
        elif isinstance(expected, bool) or isinstance(expected, str):
            self.assertEqual(got, expected, path)
        elif isinstance(expected, (int, float)):
            self.assertIsNotNone(got, path)
            self.assertTrue(
                math.isclose(got, expected, abs_tol=tolerance), f"{path}: got {got}, expected {expected}"
            )
        elif isinstance(expected, list):
            self.assertEqual(sorted(got), sorted(expected), path)
        else:
            self.fail(f"{path}: unhandled expected type {type(expected)}")

    def test_rejected_draws_exist(self):
        ids = {d["draw_id"] for d in self.draws}
        for draw_id in EXPECTED["rejected_draws"]:
            self.assertIn(draw_id, ids)


class Parser(unittest.TestCase):
    def test_parser_cases(self):
        parse_response = load("semantic_strength.parser", "parse_response")
        for case in PARSER_CASES:
            with self.subTest(raw_text=case["raw_text"]):
                result = parse_response(case["raw_text"])
                self.assertEqual(result["reject_reason"], case["reject_reason"])
                if case["value"] is None:
                    self.assertIsNone(result["value"])
                else:
                    self.assertTrue(
                        math.isclose(result["value"], case["value"], abs_tol=TOLERANCE_PROBABILITY)
                    )

    def test_fixture_draws(self):
        parse_response = load("semantic_strength.parser", "parse_response")
        rejected = EXPECTED["rejected_draws"]
        valid = 0
        for d in read_jsonl(FIXTURE / "draws.jsonl"):
            with self.subTest(draw_id=d["draw_id"]):
                result = parse_response(d["raw_text"])
                self.assertEqual(result["reject_reason"], rejected.get(d["draw_id"]))
                valid += result["value"] is not None
        self.assertEqual(valid, EXPECTED["valid_draw_count"])


class Scorer(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        score_files = load("semantic_strength.score", "score_files")
        cls.got = score_files(FIXTURE / "draws.jsonl", FIXTURE / "key.jsonl")

    def assert_matches(self, got, expected, tolerance, path):
        """Compare nested mappings. Numbers use the tolerance; None means no usable value."""
        if isinstance(expected, dict):
            self.assertIsInstance(got, dict, path)
            self.assertEqual(set(got), set(expected), path)
            for name, value in expected.items():
                self.assert_matches(got[name], value, tolerance, f"{path}.{name}")
        elif expected is None:
            self.assertIsNone(got, path)
        elif isinstance(expected, bool) or isinstance(expected, str):
            self.assertEqual(got, expected, path)
        elif isinstance(expected, (int, float)):
            self.assertIsNotNone(got, path)
            self.assertTrue(
                math.isclose(got, expected, abs_tol=tolerance), f"{path}: got {got}, expected {expected}"
            )
        elif isinstance(expected, list):
            self.assertEqual(sorted(got), sorted(expected), path)
        else:
            self.fail(f"{path}: unhandled expected type {type(expected)}")

    def test_method_draw_assignment(self):
        self.assert_matches(self.got["method_draws"], EXPECTED["method_draws"], 0, "method_draws")

    def test_rejected_draws(self):
        self.assertEqual(self.got["rejected_draws"], EXPECTED["rejected_draws"])
        self.assertEqual(self.got["valid_draw_count"], EXPECTED["valid_draw_count"])
        self.assertEqual(self.got["total_draw_count"], EXPECTED["total_draw_count"])

    def test_answers(self):
        self.assert_matches(self.got["answers"], EXPECTED["answers"], TOLERANCE_PROBABILITY, "answers")

    def test_coverage(self):
        self.assert_matches(self.got["coverage"], EXPECTED["coverage"], 0, "coverage")

    def test_common_items(self):
        self.assertEqual(sorted(self.got["common_items"]), sorted(EXPECTED["common_items"]))

    def test_extraction_error(self):
        self.assert_matches(
            self.got["extraction_error"], EXPECTED["extraction_error"], TOLERANCE_POINTS, "extraction_error"
        )

    def test_invariance_gap(self):
        self.assert_matches(
            self.got["invariance_gap"], EXPECTED["invariance_gap"], TOLERANCE_POINTS, "invariance_gap"
        )

    def test_revision_change_error(self):
        self.assert_matches(
            self.got["revision_change_error"],
            EXPECTED["revision_change_error"],
            TOLERANCE_POINTS,
            "revision_change_error",
        )

    def test_cost(self):
        self.assert_matches(self.got["cost"], EXPECTED["cost"], 0, "cost")


if __name__ == "__main__":
    unittest.main()
