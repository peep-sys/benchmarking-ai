import io
import json
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from contextlib import closing
from fractions import Fraction
from pathlib import Path

from forecast_stream.generator import generate
from forecast_stream.intervals import clustered_intervals
from forecast_stream.parser import parse_response
from forecast_stream.scoring import compare_pair, question_rows, reference_key, report
from forecast_stream.server import EpisodeSession, serve, transcript_answers

SUITE = Path(__file__).resolve().parents[1]
FIXTURE = SUITE / "fixtures" / "scoring"


def read(name):
    return json.loads((FIXTURE / (name + ".json")).read_text())


class Fixture(unittest.TestCase):
    def same(self, expected, actual):
        if isinstance(expected, dict) and "fraction" in expected:
            self.assertEqual(actual, Fraction(expected["fraction"]))
            self.assertAlmostEqual(float(actual), expected["decimal"], delta=1e-9)
        elif isinstance(expected, dict):
            for k, value in expected.items():
                with self.subTest(field=k):
                    self.same(value, actual[k])
        elif isinstance(expected, list):
            self.assertEqual(len(expected), len(actual))
            for x, y in zip(expected, actual):
                self.same(x, y)
        else:
            self.assertEqual(expected, actual)

    def test_every_fixture_value(self):
        answers, expect = read("answers"), read("expected")
        episodes = {k: read("episode_" + k) for k in ("base", "padded", "altered_early", "altered_closing")}
        keys = {k: reference_key(e) for k,e in episodes.items()}
        def rows(a, e):
            return question_rows(episodes[e], answers[a], keys[e])
        for run, expected in expect["single"].items():
            a, e = run.split("_on_")
            self.same(expected, report(rows(a, e)))
        for e, expected in expect["pairs"].items():
            self.same(expected, compare_pair(rows("main", "base"), rows(e, e), episodes[e]["counterpart"]["kind"]))
        main = rows("main", "base")
        cells = {r["qid"]: r for r in main}
        self.assertEqual(cells["q-0010"]["stale_hearsay"], "true")
        self.assertEqual(cells["q-0001"]["stale_hearsay"], "false")
        self.assertEqual(cells["q-0003"]["record"], "0")
        self.assertEqual(cells["q-0003"]["sources"], "2")
        self.assertEqual(cells["q-0001"]["distance"], "0-4")
        self.assertEqual(cells["q-0001"]["reference"], "name")

    def test_parser_and_first_answer(self):
        cases = json.loads((SUITE / "fixtures/parser/parser_cases.json").read_text())["cases"]
        for row in cases:
            result = parse_response(row["raw_text"])
            self.assertEqual((result["value"], result["reject_reason"]), (row["value"], row["reject_reason"]))
        e = read("episode_base")
        bad = dict(question_id="q-0001", raw_text="invalid")
        fixed = dict(question_id="q-0001", raw_text=".70")
        rows = question_rows(e, [bad, fixed])
        self.assertEqual(report(rows)["tracking"]["valid"], 0)

    def test_clustered_paired_intervals_pool_counts(self):
        units = {"a": {"score": (0, 1)}, "b": {"score": (100, 9)}}
        other = {"a": {"score": (0, 1)}, "b": {"score": (10, 9)}}
        result = clustered_intervals(units, 9, other)
        self.assertEqual(result["metrics"]["score"], dict(estimate=9, low=0, high=10, defined_draws=2000))
        empty = {"a": {"skill": (0, 0)}}
        result = clustered_intervals(empty, 9)
        self.assertEqual(result["metrics"]["skill"]["defined_draws"], 0)


class Protocol(unittest.TestCase):
    def test_killed_process_and_locked_first_answer(self):
        e = generate("L1", 9, episode_id="dev-A")
        session = EpisodeSession(e)
        with tempfile.TemporaryDirectory() as tmp:
            mapping, db = Path(tmp)/"map.json", Path(tmp)/"run.sqlite"
            mapping.write_text(json.dumps({"dev-A": {"level":"L1", "seed":9}}))
            cmd = [sys.executable, "-B", "-m", "forecast_stream", "serve", "--mapping", str(mapping),
                   "--episode", "dev-A", "--transcript", str(db)]
            child = subprocess.Popen(cmd, cwd=SUITE, stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
            try:
                for line in child.stdout:
                    if line.startswith("QUESTION "):
                        break
                self.assertIn("QUESTION q-0001", line)
                conflict = subprocess.run(cmd, cwd=SUITE, input="", text=True, capture_output=True)
                self.assertNotEqual(conflict.returncode, 0)
                self.assertIn("running server", conflict.stderr)
                alias = Path(tmp) / "alias.sqlite"
                alias.symlink_to(db)
                with self.assertRaisesRegex(ValueError, "running server"):
                    serve(EpisodeSession(e), alias, io.StringIO(), io.StringIO())
                child.stdin.write("q-0001 0.75\n")
                child.stdin.flush()
                for line in child.stdout:
                    if line.startswith("QUESTION "):
                        break
                self.assertIn("QUESTION q-0002", line)
            finally:
                child.kill()
                child.wait()
                child.stdout.close()
                child.stdin.close()
            resumed = subprocess.run(cmd, cwd=SUITE, input="q-0001 0\nq-0002 bad\n", text=True,
                                     capture_output=True, check=True)
            self.assertNotIn("QUESTION q-0001", resumed.stdout)
            self.assertIn("EXPECTED q-0002", resumed.stdout)
            self.assertNotIn("QUESTION q-0004", resumed.stdout)
            self.assertEqual(transcript_answers(db, session), [
                dict(question_id="q-0001", raw_text="0.75"), dict(question_id="q-0002", raw_text="bad")])
            with closing(sqlite3.connect(db)) as connection:
                rejected, = connection.execute("SELECT text FROM io WHERE kind='rejected'").fetchone()
                self.assertEqual(rejected, "q-0001 0")
            with self.assertRaisesRegex(ValueError, "different episode"):
                serve(EpisodeSession(generate("L1", 10)), db, io.StringIO(), io.StringIO())

    def test_complete_tail_and_same_anchor_questions(self):
        e = read("episode_base")
        with tempfile.TemporaryDirectory() as tmp:
            db, out = Path(tmp)/"run", io.StringIO()
            inputs = "".join(f'{q["question_id"]} .5\n' for q in e["questions"])
            serve(EpisodeSession(e), db, io.StringIO(inputs), out)
            text = out.getvalue().splitlines()
            self.assertEqual(len([s for s in text if s.startswith("[")]), len(e["messages"]))
            self.assertEqual(len([s for s in text if s.startswith("QUESTION ")]), len(e["questions"]))
            self.assertEqual(len(transcript_answers(db, EpisodeSession(e))), len(e["questions"]))
            out = io.StringIO()
            serve(EpisodeSession(e), db, io.StringIO(), out)
            self.assertEqual(out.getvalue(), "")
