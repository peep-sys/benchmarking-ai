"""W3 record invariants. Run from suites/forecast_stream with unittest discovery."""

import json
import unittest
from collections import defaultdict
from pathlib import Path
from unittest.mock import patch

from forecast_stream.generator import counts, generate
from forecast_stream.structure import LEVELS
from forecast_stream.world import PEAKS, likelihood_weights


class GeneratorTests(unittest.TestCase):
    def test_all_likelihood_rows(self):
        example = Path(__file__).resolve().parents[1] / "spec/world_examples.json"
        expected = json.loads(example.read_text())["tables_in_units_of_1_over_209"]
        actual = {t: [likelihood_weights(p) for p in peaks] for t, peaks in PEAKS.items()}
        self.assertEqual(actual, expected)

    def check_episode(self, ep):
        cfg = LEVELS[ep["level"]]
        events = {e["event_id"]: e for e in ep["events"]}
        source_ids = {s["source_id"] for s in ep["sources"]}
        self.assertEqual(len(events), cfg.events)
        self.assertEqual(len(source_ids), cfg.sources)
        self.assertEqual(len({e["short_name"] for e in events.values()}), cfg.events)
        self.assertEqual(len({m["message_id"] for m in ep["messages"]}), len(ep["messages"]))
        self.assertEqual(len({q["question_id"] for q in ep["questions"]}), 2 * cfg.events)
        after = defaultdict(list)
        for question in ep["questions"]:
            after[question["after_message_index"]].append(question)

        standing, history = {}, defaultdict(list)
        open_events, closed, resolved = set(), {}, set()
        used_statements, truth_targets = set(), set()
        restored, flagged, relative_only = {}, 0, 0
        num_questions = 0
        for index, m in enumerate(ep["messages"], 1):
            self.assertEqual(m["index"], index)
            kind, eid = m["kind"], m.get("event_id")
            if "statement_id" in m:
                sid = m["source_id"]
                pair = eid, sid
                past = history[pair]
                self.assertIn(sid, events[eid]["participants"])
                self.assertNotIn(eid, closed)
                open_events.add(eid)
                self.assertLessEqual(len(open_events), cfg.open_limit)
                self.assertRegex(m["value"], r"^0\.\d[05]$")
                value = int(m["value"][2:])
                self.assertIn(value, range(5, 100, 5))
                if kind == "forecast":
                    self.assertFalse(past)
                    restored[pair] = False
                elif kind == "withdrawal":
                    self.assertIn(past[-1]["kind"], ("relative_revision", "absolute_revision"))
                    self.assertEqual(m["withdraws"], past[-1]["statement_id"])
                    self.assertEqual(m["value"], past[-2]["value"])
                    restored[pair] = True
                elif kind == "relative_revision":
                    op = m["operation"]
                    prev = int(past[-1]["value"][2:])
                    if op["op"] == "halve":
                        self.assertEqual(2*value, prev)
                    elif op["op"] == "double":
                        self.assertEqual(value, 2*prev)
                    else:
                        self.assertIn(op["points"], [5, 10, 15, 20])
                        sign = {"raise_points": 1, "lower_points": -1}[op["op"]]
                        self.assertEqual(value, prev + sign*op["points"])
                else:
                    self.assertEqual(kind, "absolute_revision")
                    self.assertTrue(0 < abs(value - int(past[-1]["value"][2:])) <= 30)
                    restored[pair] = False
                past.append(m)
                standing[pair] = m["value"]
            elif kind == "closure":
                open_events.remove(eid)
                closed[eid] = index
                self.assertEqual(events[eid]["closing_reports"],
                                 {s: standing[eid, s] for s in events[eid]["participants"]})
            elif kind == "resolution":
                self.assertNotIn(eid, resolved)
                resolved.add(eid)
                self.assertTrue(0 <= index-closed[eid]-1 <= cfg.max_lag)
                self.assertIs(m["outcome"], events[eid]["outcome"])
            elif kind == "hearsay":
                self.assertNotIn(eid, resolved)
                pair = eid, m["subject_id"]
                self.assertNotEqual(m["reporter_id"], m["subject_id"])
                quoted, = [r for r in history[pair] if r["statement_id"] == m["quoted_statement_id"]]
                self.assertEqual(m["value"], quoted["value"])
                self.assertIs(m["current_at_time"], m["value"] == standing[pair])
                if ep["level"] == "L2":
                    self.assertTrue(m["current_at_time"])
            else:
                self.assertEqual(kind, "unrelated")
                if ep["level"] == "L1":
                    self.assertFalse(m["contains_number"])

            for q in after[index]:
                num_questions += 1
                target = q["event_id"]
                self.assertNotIn(target, resolved)
                if q["kind"] == "truth":
                    self.assertIn(target, closed)
                    self.assertNotIn(target, truth_targets)
                    truth_targets.add(target)
                    self.assertNotIn("key", q)
                else:
                    pair = target, q["source_id"]
                    latest = history[pair][-1]
                    self.assertEqual(q["key"], standing[pair])
                    self.assertEqual(q["deciding_statement_id"], latest["statement_id"])
                    self.assertNotIn(q["deciding_statement_id"], used_statements)
                    used_statements.add(q["deciding_statement_id"])
                    self.assertEqual(q["depends_on_withdrawal"], restored[pair])
                    flagged += restored[pair]
                    relative_only += latest["kind"] == "relative_revision" and not restored[pair]
        self.assertEqual((flagged, relative_only), (cfg.withdrawal_questions, cfg.relative_questions))
        self.assertEqual(num_questions, 2 * cfg.events)
        self.assertEqual(set(events), truth_targets)
        self.assertEqual(set(events), resolved)
        self.assertFalse(open_events)
        summary = counts(ep)
        self.assertEqual(summary["tracking_depends_on_withdrawal"], flagged)
        self.assertGreaterEqual(summary["multi_source_events"], cfg.min_multi)
        self.assertGreaterEqual(summary["message_kinds"].get("withdrawal", 0), cfg.min_withdrawals)
        self.assertGreaterEqual(summary["message_kinds"].get("relative_revision", 0), cfg.min_relative)

    def test_records_across_levels_and_seeds(self):
        for level in LEVELS:
            for seed in (2, 9, 14):
                for mode in (None, "padded", "altered", "altered_early"):
                    with self.subTest(level=level, seed=seed, mode=mode):
                        self.check_episode(generate(level, seed, mode))

    def test_counterparts_align_by_id(self):
        base = generate("L3", 7)
        self.assertEqual(generate("L3", 7), base)
        self.assertNotEqual(generate("L3", 8), base)
        for mode in ("reworded", "padded", "altered", "altered_early"):
            alt = generate("L3", 7, mode)
            self.assertEqual(alt, generate("L3", 7, mode))
            self.assertEqual(alt["counterpart"]["base_episode_id"], base["episode_id"])
            self.assertNotEqual(alt["episode_id"], base["episode_id"])
            self.assertEqual(base["sources"], alt["sources"])
            base_ms = base["messages"]
            common = [m for m in alt["messages"] if not m["message_id"].startswith("p")]
            self.assertEqual([m["message_id"] for m in common], [m["message_id"] for m in base_ms])
            self.assertEqual(len(alt["questions"]), len(base["questions"]))
            for q, r in zip(base["questions"], alt["questions"]):
                self.assertEqual(q["question_id"], r["question_id"])
                anchor = alt["messages"][r["after_message_index"]-1]
                self.assertEqual(base_ms[q["after_message_index"]-1]["message_id"], anchor["message_id"])
            if mode in ("padded", "reworded"):
                self.assertEqual(base["events"], alt["events"])
                for a,b in zip(base_ms, common):
                    self.assertEqual(a, {**b, "index":a["index"]})
            else:
                target = alt["counterpart"]["changed_statement_id"]
                a,b = next((a,b) for a,b in zip(base_ms, common) if a.get("statement_id") == target)
                self.assertEqual(alt["counterpart"]["changed"], a["value"] != b["value"])
                affected = a["event_id"], a["source_id"]
                for e,f in zip(base["events"], alt["events"]):
                    self.assertEqual(e, {**f, "closing_reports":e["closing_reports"]})
                    for sid,report in e["closing_reports"].items():
                        if mode == "altered_early" or (e["event_id"],sid) != affected:
                            self.assertEqual(report, f["closing_reports"][sid])

    def test_operation_records_are_independent(self):
        base = generate("L3", 9)
        original = json.dumps(base)
        relative = next(m for m in base["messages"] if m["kind"] == "relative_revision")
        relative["operation"]["op"] = "edited"
        self.assertEqual(json.dumps(generate("L3", 9)), original)

    def test_new_world_preserves_structure(self):
        from forecast_stream.generator import seed_for
        def change_world(level, seed, domain):
            return seed_for(level, seed + (domain == "world"), domain)
        base = generate("L3", 7)
        with patch("forecast_stream.generator.seed_for", side_effect=change_world):
            other = generate("L3", 7)
        def structural_fields(rows, hidden):
            return [{k:v for k,v in row.items() if k not in hidden} for row in rows]
        self.assertEqual(structural_fields(base["messages"], {"value","operation","outcome"}),
                         structural_fields(other["messages"], {"value","operation","outcome"}))
        self.assertEqual(structural_fields(base["questions"], {"key"}),
                         structural_fields(other["questions"], {"key"}))
        self.assertNotEqual(base["events"], other["events"])
