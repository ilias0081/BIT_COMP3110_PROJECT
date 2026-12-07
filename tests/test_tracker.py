import subprocess
import sys
import unittest
from io import StringIO
from contextlib import redirect_stdout
from pathlib import Path

from src.lhdiff.tracker import track_files, track_lines


class TrackerTests(unittest.TestCase):
    def test_combines_normalized_matches_edits_and_splits(self):
        old = ["BEGIN", "total = subtotal + tax", "alpha beta gamma delta", "end"]
        new = [" begin ", "total = subtotal - tax", "alpha beta", "gamma delta", "end"]
        # Pinned to 0.75: at the tuned 0.55 default, Stage 4 can claim half of a
        # split line 1-to-1 before Stage 5 runs (docs/project-report.md, Section 8).
        self.assertEqual(
            track_lines(old, new, threshold=0.75),
            [(1, 1), (2, 2), (3, 3), (3, 4), (4, 5)],
        )

    def test_command_outputs_moved_and_edited_line_mappings(self):
        tests = Path(__file__).resolve().parent
        fixture = tests / "hamming_distance" / "test2"
        output = subprocess.check_output(
            [
                sys.executable,
                "-m",
                "src.lhdiff",
                str(fixture / "old.txt"),
                str(fixture / "new.txt"),
            ],
            cwd=tests.parent,
            text=True,
        )
        self.assertEqual(output.splitlines(), ["1-1", "2-3", "3-4", "4-2", "5-5", "6-6"])

    def test_unmatched_old_lines_map_to_minus_one(self):
        old = ["alpha", "removed line that has no match", "omega"]
        new = ["alpha", "omega"]
        self.assertEqual(
            track_lines(old, new),
            [(1, 1), (2, -1), (3, 2)],
        )

    def test_track_files_displays_table_and_returns_mappings(self):
        tests = Path(__file__).resolve().parent
        fixture = tests / "hamming_distance" / "test1"
        buf = StringIO()
        with redirect_stdout(buf):
            mappings = track_files(fixture / "old.txt", fixture / "new.txt")
        lines = buf.getvalue().splitlines()
        self.assertEqual(lines[0], "Old file line    New file line")
        self.assertEqual(len(lines) - 1, len(mappings))
