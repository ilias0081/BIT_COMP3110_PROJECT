"""Coordinate content and contextual similarity calculations."""

from . import matching, similarity


def similarity_score(s1, s2, lines1, index1, lines2, index2):
    content_score = matching.content_similarity(s1, s2)
    context_score = similarity.contextual_similarity(
        lines1, index1, lines2, index2
    )

    return similarity.combined_similarity(content_score, context_score)
