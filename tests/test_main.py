import unittest
from unittest.mock import patch

from src.lhdiff.stages import s04_resolve as main


class MainTests(unittest.TestCase):
    def test_similarity_score_combines_content_and_context(self):
        # "cat"/"bat" scores 2/3; identical surrounding lines score 1.
        # The coordinator combines them as 60% content and 40% context.
        lines = ["before", "target", "after"]
        score = main.similarity_score("cat", "bat", lines, 1, lines, 1)
        self.assertAlmostEqual(score, 0.8)

    def test_similarity_score_passes_custom_context_window(self):
        # Window one sees matching neighbors; window two also sees differing edges.
        old_lines = ["old", "shared", "target", "shared", "old"]
        new_lines = ["new", "shared", "target", "shared", "new"]
        narrow_score = main.similarity_score(
            "target", "target", old_lines, 2, new_lines, 2, window=1
        )
        wide_score = main.similarity_score(
            "target", "target", old_lines, 2, new_lines, 2, window=2
        )
        self.assertAlmostEqual(narrow_score, 1.0)
        self.assertLess(wide_score, narrow_score)


class ResolveCandidatesTests(unittest.TestCase):
    def test_rescores_shortlist_using_content_and_context(self):
        old = ["before", "total", "after"]
        new = ["before", "totals", "after", "unrelated"]
        self.assertEqual(
            main.resolve_candidates(old, new, {2: [4, 2]}, [2, 4]),
            {"matches": [(2, 2)], "unmatched_old": [], "unmatched_new": [4]},
        )

    def test_higher_score_wins_and_other_old_line_can_use_fallback(self):
        scores = {("a", "x"): 0.9, ("a", "y"): 0.8, ("b", "x"): 0.95}
        with patch.object(
            main, "similarity_score", side_effect=lambda old, new, *_, **__: scores[old, new]
        ):
            result = main.resolve_candidates(
                ["a", "b"], ["x", "y"], {1: [1, 2], 2: [1]}, [1, 2]
            )
        self.assertEqual(
            result,
            {"matches": [(1, 2), (2, 1)], "unmatched_old": [], "unmatched_new": []},
        )

    def test_ties_use_earlier_line_numbers(self):
        lines = ["same", "same"]
        self.assertEqual(
            main.resolve_candidates(lines, lines, {2: [2, 1], 1: [2, 1]}, [2, 1]),
            {"matches": [(1, 1), (2, 2)], "unmatched_old": [], "unmatched_new": []},
        )

    def test_keeps_rejected_and_unshortlisted_lines_for_stage_five(self):
        self.assertEqual(
            main.resolve_candidates(
                ["cat", "dog"], ["xyz", "extra", "cat"], {1: [1, 3], 2: []}, [1, 2]
            ),
            {"matches": [], "unmatched_old": [1, 2], "unmatched_new": [1, 2]},
        )


if __name__ == "__main__":
    unittest.main()
