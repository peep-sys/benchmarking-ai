import unittest
from copy import deepcopy
from fractions import Fraction

from forecast_stream.generator import generate
from forecast_stream.renderer import FORMATS, WORDS, estimate, render


class Renderer(unittest.TestCase):
    def test_all_grid_values_and_formats(self):
        for n in range(1, 20):
            p = Fraction(n, 20)
            for fmt in FORMATS:
                sentence = estimate(p, fmt, "X")
                words = sentence.split()
                if fmt in ("percent", "complement"):
                    value = Fraction(int(words[1].strip("%")), 100)
                    if fmt == "complement":
                        value = 1 - value
                elif fmt == "fraction":
                    value = Fraction(WORDS.index(words[0]), WORDS.index(words[3]))
                else:
                    a, b = WORDS.index(words[2]), WORDS.index(words[4])
                    value = Fraction(b if fmt == "odds_against" else a, a+b)
                self.assertEqual(p, value)

    def test_counterparts_references_and_hidden_fields(self):
        for level in ("L1", "L2", "L3"):
            base = generate(level, 9)
            before = list(render(base))
            padded = {m["message_id"]: m for m in render(generate(level, 9, "padded"))}
            other = list(render(generate(level, 9, "reworded")))
            prev, names = {}, set()
            for m, r, alt in zip(base["messages"], before, other, strict=True):
                self.assertEqual(r["text"], padded[r["message_id"]]["text"])
                self.assertNotEqual(r["frame"], alt["frame"])
                if r["number_format"]:
                    self.assertNotEqual(r["number_format"], alt["number_format"])
                if m.get("source_id"):
                    eid, sid = m["event_id"], m["source_id"]
                    if r["speaker_reference"] == "pronoun":
                        self.assertEqual(prev[eid], sid)
                    if r["speaker_reference"] != "name":
                        self.assertIn(sid, names)
                        self.assertEqual(level, "L3")
                    names.add(sid)
                    prev[eid] = sid
            if level == "L3":
                self.assertEqual({r["speaker_reference"] for r in before}, {None, "name", "role", "pronoun"})
            edited = deepcopy(base)
            for s in edited["sources"]:
                del s["type"]
            for e in edited["events"]:
                for key in ("state", "outcome", "participants", "closing_reports"):
                    del e[key]
            for m in edited["messages"]:
                if m["kind"] in ("relative_revision", "withdrawal"):
                    del m["value"]
            del edited["questions"]
            self.assertEqual(before, list(render(edited)))
