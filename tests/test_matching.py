import unittest

from src.lhdiff import similarity as matching


class MatchingTests(unittest.TestCase):
    def test_content_similarity_normalizes_edit_distance(self):
        # One of five characters differs, so the normalized similarity is 0.8.
        self.assertAlmostEqual(matching.content_similarity("hello", "hallo"), 0.8)

    def test_content_similarity_of_two_empty_strings_is_one(self):
        # The function treats identical empty strings as completely similar.
        self.assertEqual(matching.content_similarity("", ""), 1.0)

    def test_meets_threshold_includes_the_threshold(self):
        # Scores equal to the default threshold qualify; lower scores do not.
        self.assertTrue(matching.meets_threshold(matching.DEFAULT_THRESHOLD))
        self.assertFalse(matching.meets_threshold(matching.DEFAULT_THRESHOLD - 0.01))

    def test_content_similarity_supports_all_rapidfuzz_scorers(self):
        for name in matching.SCORERS:
            score = matching.content_similarity("return x + y", "return y + x", scorer=name)
            self.assertGreaterEqual(score, 0.0)
            self.assertLessEqual(score, 1.0)
            self.assertEqual(matching.content_similarity("", "", scorer=name), 1.0)

    def test_content_similarity_rejects_unknown_scorer(self):
        with self.assertRaises(ValueError):
            matching.content_similarity("a", "b", scorer="does_not_exist")


if __name__ == "__main__":
    unittest.main()
