import unittest
from pathlib import Path

from src.lhdiff.stages.s03_candidates import generate_candidates, hamming_distance
from src.lhdiff.stages.s02_unchanged import unix_diff


FIXTURES = Path(__file__).resolve().parent / "hamming_distance"


class CandidateTests(unittest.TestCase):
    def test_hamming_distance_slide_example(self):
        first = 0b10001001101101010000000000001011
        second = 0b11100000101001010110000011001011
        self.assertEqual(hamming_distance(first, second), 9)

    def test_fixture_rankings(self):
        # Each tuple gives an old line, its expected new line, and the maximum rank.
        expectations = {
            "test1": [(2, 2, 1)],
            "test2": [(4, 2, 1), (5, 5, 1)],
            "test3": [(6, 6, 1), (15, 15, 1)],
            "test4": [(2, 2, 5), (4, 20, 1)],
        }
        for name, expected in expectations.items():
            with self.subTest(fixture=name):
                folder = FIXTURES / name
                old = (folder / "old.txt").read_text(encoding="utf-8").splitlines()
                new = (folder / "new.txt").read_text(encoding="utf-8").splitlines()
                diff = unix_diff(old, new)
                ranked = generate_candidates(
                    old, new, diff["unmatched_old"], diff["unmatched_new"]
                )
                eligible = set(diff["unmatched_new"])
                self.assertEqual(set(ranked), set(diff["unmatched_old"]))
                for shortlist in ranked.values():
                    self.assertEqual(len(shortlist), min(15, len(eligible)))
                    self.assertEqual(len(shortlist), len(set(shortlist)))
                    self.assertLessEqual(set(shortlist), eligible)
                for old_number, new_number, max_rank in expected:
                    with self.subTest(old_line=old_number, new_line=new_number):
                        self.assertIn(new_number, ranked[old_number][:max_rank])
