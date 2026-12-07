import unittest
from pathlib import Path

from src.lhdiff.stages.s02_unchanged import unix_diff


class UnixDiffTests(unittest.TestCase):
    def test_matches_and_unmatched_lines(self):
        fixture = Path(__file__).resolve().parent / "unix_diff_tests" / "test1"
        old_lines = (fixture / "old.txt").read_text(encoding="utf-8").splitlines()
        new_lines = (fixture / "new.txt").read_text(encoding="utf-8").splitlines()

        self.assertEqual(
            unix_diff(old_lines, new_lines),
            {
                "matches": [(1, 1), (2, 2), (3, 4), (6, 7)],
                "unmatched_old": [4, 5],
                "unmatched_new": [3, 5, 6],
            },
        )
