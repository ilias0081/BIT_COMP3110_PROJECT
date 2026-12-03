import subprocess
import sys
import unittest
from pathlib import Path

from src.lhdiff.tracker import track_lines


class TrackerTests(unittest.TestCase):
    def test_combines_normalized_matches_edits_and_splits(self):
        old = ["BEGIN", "total = subtotal + tax", "alpha beta gamma delta", "end"]
        new = [" begin ", "total = subtotal - tax", "alpha beta", "gamma delta", "end"]
        self.assertEqual(
            track_lines(old, new),
            [(1, 1), (2, 2), (3, 3), (3, 4), (4, 5)],
        )

    def test_command_outputs_moved_and_edited_line_mappings(self):
        tests = Path(__file__).resolve().parent
        fixture = tests / "hamming_distance" / "test2"
        output = subprocess.check_output(
            [
                sys.executable,
                "-m",
                "src.lhdiff.tracker",
                str(fixture / "old.txt"),
                str(fixture / "new.txt"),
            ],
            cwd=tests.parent,
            text=True,
        )
        self.assertEqual(output.splitlines(), ["1-1", "2-3", "3-4", "4-2", "5-5", "6-6"])
