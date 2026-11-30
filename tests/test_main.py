import unittest

from src.lhdiff import main


class MainTests(unittest.TestCase):
    def test_similarity_score_combines_content_and_context(self):
        # "cat"/"bat" scores 2/3; identical surrounding lines score 1.
        # The coordinator combines them as 60% content and 40% context.
        lines = ["before", "target", "after"]
        score = main.similarity_score("cat", "bat", lines, 1, lines, 1)
        self.assertAlmostEqual(score, 0.8)


if __name__ == "__main__":
    unittest.main()
