"""Score and resolve Stage 3 candidates using textual similarity."""

from . import matching, similarity


def similarity_score(
    s1,
    s2,
    lines1,
    index1,
    lines2,
    index2,
    *,
    window: int = 4,
    scorer: str = "levenshtein",
):
    content_score = matching.content_similarity(s1, s2, scorer=scorer)
    context_score = similarity.contextual_similarity(
        lines1, index1, lines2, index2, window=window
    )

    return similarity.combined_similarity(content_score, context_score)


def resolve_candidates(
    old_lines: list[str],
    new_lines: list[str],
    candidates: dict[int, list[int]],
    unmatched_new: list[int],
    *,
    threshold: float = 0.75,
    scorer: str = "levenshtein",
) -> dict:
    """Return one-to-one matches and the remaining 1-based unmatched numbers.

    Pass the Stage 3 candidate mapping, including old lines with empty
    shortlists, and the full list of unmatched new lines from Stage 2.
    Higher-scoring pairs claim lines first. Ties favor earlier old lines,
    then earlier new lines.
    """
    if not 0 <= threshold <= 1:
        raise ValueError("threshold must be between 0 and 1")

    available_old = set(candidates)
    available_new = set(unmatched_new)
    scored_pairs = []
    for old_number, shortlist in candidates.items():
        old_index = old_number - 1
        for new_number in set(shortlist) & available_new:
            new_index = new_number - 1
            score_kwargs = {} if scorer == "levenshtein" else {"scorer": scorer}
            score = similarity_score(
                old_lines[old_index], new_lines[new_index],
                old_lines, old_index, new_lines, new_index,
                **score_kwargs,
            )
            if matching.meets_threshold(score, threshold):
                scored_pairs.append((-score, old_number, new_number))

    matches = []
    for _, old_number, new_number in sorted(scored_pairs):
        if old_number in available_old and new_number in available_new:
            matches.append((old_number, new_number))
            available_old.remove(old_number)
            available_new.remove(new_number)

    return {
        "matches": sorted(matches),
        "unmatched_old": sorted(available_old),
        "unmatched_new": sorted(available_new),
    }
