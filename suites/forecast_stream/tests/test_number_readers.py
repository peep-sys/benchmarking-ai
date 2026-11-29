import io
import tempfile
import unittest
from fractions import Fraction
from pathlib import Path

from forecast_stream.generator import generate
from forecast_stream.number_readers import last_value, run
from forecast_stream.run_reference import run_reference
from forecast_stream.scoring import question_rows, reference_key, report


class ReferenceReader(unittest.TestCase):
    def test_number_and_speaker_selection(self):
        self.assertEqual(last_value("odds of four to one against X"), Fraction(1, 5))
        self.assertEqual(last_value("eleven chances in twenty for X"), Fraction(11, 20))
        self.assertEqual(last_value("I lower my estimate by ten percentage points."), Fraction(1, 10))
        text = ("[0001] Ravi reported a 60% chance.\n[0002] Dita recalls 25%.\n"
                "QUESTION q-0001: What probability does Ravi currently give for ‘X’?\n"
                "QUESTION q-0002: How likely is the event ‘X’ to happen?\n")
        for reader, first in [("last-number", .25), ("last-number-by-speaker", .6)]:
            out = io.StringIO()
            run(reader, io.StringIO(text), out)
            self.assertEqual([float(s.split()[1]) for s in out.getvalue().splitlines()], [first, .5])

    def test_five_completed_transcripts(self):
        episode = generate("L1", 9)
        key = reference_key(episode)
        agents = ["last-number", "last-number-by-speaker", "key-reader", "full-oracle", "closed-event-learner"]
        with tempfile.TemporaryDirectory() as folder:
            for reader in agents:
                file = Path(folder)/reader
                answers = run_reference(episode, None, None, file, reader, key)
                score = report(question_rows(episode, answers, key))
                self.assertEqual(score["tracking"]["coverage"], 1)
                self.assertEqual(score["truth"]["coverage"], 1)
                if reader == "key-reader":
                    self.assertEqual(score["tracking"]["score"], 100)
                if reader == "full-oracle":
                    self.assertEqual(float(score["truth"]["skill"]), 100)
                with self.assertRaises(FileExistsError):
                    run_reference(episode, None, None, file, reader, key)
