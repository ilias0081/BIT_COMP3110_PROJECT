import unittest

from src.lhdiff import similarity


class SimilarityTests(unittest.TestCase):
    def test_extract_context_returns_up_to_four_lines_each_side(self):
        # Index 5 has four preceding and four following lines within the limit.
        lines = [str(index) for index in range(10)]
        preceding, following = similarity.extract_context(lines, 5)
        self.assertEqual(preceding, ["1", "2", "3", "4"])
        self.assertEqual(following, ["6", "7", "8", "9"])

    def test_create_vector_counts_lowercase_words(self):
        # The text is lowercased, then each vocabulary word is counted in order.
        vector = similarity.create_vector(
            ["Alpha beta alpha"], ["alpha", "beta", "missing"]
        )
        self.assertEqual(vector, [2, 1, 0])

    def test_cosine_similarity_of_identical_vectors_is_one(self):
        # Matching non-zero vectors point in the same direction.
        self.assertAlmostEqual(
            similarity.cosine_similarity([1, 2], [1, 2]), 1.0
        )

    def test_cosine_similarity_of_orthogonal_vectors_is_zero(self):
        # These vectors have no shared component, so their dot product is zero.
        self.assertEqual(similarity.cosine_similarity([1, 0], [0, 1]), 0.0)

    def test_cosine_similarity_with_zero_vector_is_zero(self):
        # A zero-length vector cannot define a direction, so the helper returns 0.
        self.assertEqual(similarity.cosine_similarity([0, 0], [1, 2]), 0.0)

    def test_create_vocabulary_combines_unique_words(self):
        # Vocabulary contains words from both contexts, with duplicates removed.
        vocabulary = similarity.create_vocabulary(
            ["Alpha beta"], ["beta gamma"]
        )
        self.assertEqual(set(vocabulary), {"alpha", "beta", "gamma"})

    def test_contextual_similarity_matches_identical_surrounding_lines(self):
        # Identical surrounding lines produce identical word-count vectors.
        lines = ["before alpha", "target", "after beta"]
        self.assertAlmostEqual(
            similarity.contextual_similarity(lines, 1, lines, 1), 1.0
        )

    def test_contextual_similarity_is_zero_for_disjoint_words(self):
        # Entirely distinct surrounding words yield orthogonal word-count vectors.
        lines1 = ["prior alpha", "target", "next beta"]
        lines2 = ["earlier gamma", "target", "later delta"]
        self.assertAlmostEqual(
            similarity.contextual_similarity(lines1, 1, lines2, 1), 0.0
        )

    def test_combined_similarity_uses_content_and_context_weights(self):
        # The score is 60% content and 40% context: 0.6*0.5 + 0.4*1.0.
        self.assertAlmostEqual(similarity.combined_similarity(0.5, 1.0), 0.7)


if __name__ == "__main__":
    unittest.main()
