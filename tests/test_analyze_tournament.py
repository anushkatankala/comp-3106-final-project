import csv
import hashlib
import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from experiments.analyze_tournament import analyze
from experiments.positions import OPENINGS
from experiments.tournament import Agent, run_tournament


class AnalysisTests(unittest.TestCase):

    def test_opening_hash_accepts_checkout_line_endings_but_rejects_changes(self):
        # run one opening in both seats and make two versions of the saved file
        agents = [Agent("minimax", 1), Agent("alpha-beta", 1)]
        with TemporaryDirectory() as directory:
            output = Path(directory) / "run"
            run_tournament(OPENINGS, agents, 3106, output, limit=1)
            path = output / "openings.json"
            original = path.read_bytes()
            lf = original.replace(b"\r\n", b"\n")
            crlf = lf.replace(b"\n", b"\r\n")
            manifest_path = output / "run.json"
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            # try both line endings in the manifest and on disk
            for recorded in (lf, crlf):
                manifest["opening_sha256"] = hashlib.sha256(recorded).hexdigest()
                manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
                for data in (lf, crlf):
                    path.write_bytes(data)
                    self.assertEqual(len(analyze(output)), 2)

            # changing the opening id is a real change, so the hash should fail
            path.write_bytes(lf.replace(b'"open-001"', b'"open-999"', 1))
            with self.assertRaisesRegex(ValueError, "Opening file does not match"):
                analyze(output)

    # check if analyzer can read and summarize a valid run and find duplicate error
    def test_two_identical_searches_split_a_pair_and_corruption_is_detected(self):
        agents = [Agent("minimax", 1), Agent("alpha-beta", 1)]
        with TemporaryDirectory() as directory:
            output = Path(directory) / "run"
            self.assertEqual(run_tournament(OPENINGS, agents, 3106, output, limit=1), 2)
            # the identical searches play both seats, so each should score half
            rows = analyze(output)
            self.assertEqual([row["score_rate"] for row in rows], [0.5, 0.5])

            # replace one game row with a duplicate and check the analyzer catches it
            path = output / "games.csv"
            with path.open(newline="", encoding="utf-8") as handle:
                games = list(csv.DictReader(handle))
            with path.open("w", newline="", encoding="utf-8") as handle:
                writer = csv.DictWriter(handle, fieldnames=list(games[0]))
                writer.writeheader()
                writer.writerows([games[0], games[0]])
            with self.assertRaisesRegex(ValueError, "Duplicate"):
                analyze(output)
