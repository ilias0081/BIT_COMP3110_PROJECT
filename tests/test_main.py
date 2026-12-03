import unittest

from src.lhdiff import main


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


if __name__ == "__main__":
    unittest.main()
