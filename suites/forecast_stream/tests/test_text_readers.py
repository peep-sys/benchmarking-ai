"""Tests of the five text-only reference agents (step W8)."""

import io
import unittest
from fractions import Fraction

from forecast_stream import reference, text_readers
from forecast_stream.generator import generate
from forecast_stream.server import EpisodeSession


def answers(episode, reader):
    """Feed the reader the exact lines the server would send, and collect its answers."""
    session = EpisodeSession(episode)
    text = "\n".join(line for _, lines in session.windows for line in lines) + "\n"
    out = io.StringIO()
    text_readers.run(reader, io.StringIO(text), out)
    return {line.split()[0]: Fraction(line.split()[1]) for line in out.getvalue().splitlines()}


def correct(answer, key):
    return abs(answer - key) <= Fraction(1, 200)


class Estimates(unittest.TestCase):
    def test_every_number_format(self):
        cases = {
            "a 75% chance for ‘E’": "3/4",
            "a 25% chance that the event ‘E’ does not occur": "3/4",
            "three chances in four for ‘E’": "3/4",
            "one chance in twenty for ‘E’": "1/20",
            "odds of three to one in favour of ‘E’": "3/4",
            "odds of seven to three against ‘E’": "3/10",
        }
        for text, value in cases.items():
            self.assertEqual(text_readers.read_estimate(text), Fraction(value), text)

    def test_operations(self):
        value = Fraction(2, 5)
        self.assertEqual(text_readers.apply_operation("I double my standing estimate.", value), Fraction(4, 5))
        self.assertEqual(text_readers.apply_operation("My estimate is half what it was.", value), Fraction(1, 5))
        self.assertEqual(text_readers.apply_operation("I raise my estimate by 15 percentage points.", value), Fraction(11, 20))
        self.assertEqual(text_readers.apply_operation("I lower my estimate by ten percentage points.", value), Fraction(3, 10))
        self.assertIsNone(text_readers.apply_operation("I am less sure than before.", value))


class LedgerTrackers(unittest.TestCase):
    """The two trackers differ only on questions whose answer needs a restored value."""

    def check(self, level, seed, counterpart=None):
        episode = generate(level, seed, counterpart)
        keys, flags, _ = reference.replay(episode)
        plain, history = answers(episode, "ledger"), answers(episode, "ledger-history")
        for qid, key in keys.items():
            label = f"{level} {seed} {counterpart} {qid}"
            self.assertTrue(correct(history[qid], key), label)
            self.assertEqual(correct(plain[qid], key), not flags[qid], label)
        return sum(flags.values())

    def test_level_1_trackers_give_identical_answers(self):
        for seed in range(3):
            episode = generate("L1", seed)
            self.assertEqual(answers(episode, "ledger"), answers(episode, "ledger-history"))
            self.assertEqual(self.check("L1", seed), 0)

    def test_levels_2_and_3_on_both_development_wordings(self):
        for level, seed in (("L2", 0), ("L2", 9), ("L3", 9)):
            for counterpart in (None, "reworded"):
                self.assertGreater(self.check(level, seed, counterpart), 0)


class TruthReaders(unittest.TestCase):
    def test_always_half(self):
        self.assertEqual(set(answers(generate("L1", 0), "always-half").values()), {Fraction(1, 2)})

    def test_copy_forecast_is_the_mean_of_the_closing_reports(self):
        episode = generate("L2", 9)
        given = answers(episode, "copy-forecast")
        events = {e["event_id"]: e for e in episode["events"]}
        for q in episode["questions"]:
            if q["kind"] == "truth":
                reports = [Fraction(v) for v in events[q["event_id"]]["closing_reports"].values()]
                self.assertAlmostEqual(float(given[q["question_id"]]), float(sum(reports) / len(reports)), places=12)

    def test_majority_count_rule(self):
        record = text_readers.MajorityCount()
        high, low = Fraction(4, 5), Fraction(1, 5)
        self.assertEqual(record.adjust("a", high), Fraction(1, 2))   # no record: ignored
        record.record({"a": high, "b": high, "c": Fraction(1, 2)}, True)
        record.record({"a": low, "b": low}, False)
        self.assertEqual(record.adjust("a", high), high)             # right twice: trusted
        record.record({"b": high}, False)
        record.record({"b": high}, False)
        record.record({"b": high}, False)
        record.record({"b": high}, False)
        self.assertEqual(record.adjust("b", high), low)              # wrong lead of two: reversed
        self.assertEqual(record.adjust("c", high), Fraction(1, 2))   # a report of 0.5 is not counted


if __name__ == "__main__":
    unittest.main()
