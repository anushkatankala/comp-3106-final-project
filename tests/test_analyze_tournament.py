import csv
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from experiments.analyze_tournament import analyze
from experiments.positions import OPENINGS
from experiments.tournament import Agent, run_tournament


class AnalysisTests(unittest.TestCase):

    # check if analyzer can read and summarize a valid run and find duplicate error
    def test_two_identical_searches_split_a_pair_and_corruption_is_detected(self):
        agents = [Agent("minimax", 1), Agent("alpha-beta", 1)]
        with TemporaryDirectory() as directory:
            output = Path(directory) / "run"
            self.assertEqual(run_tournament(OPENINGS, agents, 3106, output, limit=1), 2)
            rows = analyze(output)
            self.assertEqual([row["score_rate"] for row in rows], [0.5, 0.5])

            path = output / "games.csv"
            with path.open(newline="", encoding="utf-8") as handle:
                games = list(csv.DictReader(handle))
            with path.open("w", newline="", encoding="utf-8") as handle:
                writer = csv.DictWriter(handle, fieldnames=list(games[0]))
                writer.writeheader()
                writer.writerows([games[0], games[0]])
            with self.assertRaisesRegex(ValueError, "Duplicate"):
                analyze(output)
