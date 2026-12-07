"""Score and resolve Stage 3 candidates using textual similarity."""

from . import stage_04_matching as matching, stage_03_similarity as similarity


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
    """Return weighted combined content (0.6) and context (0.4) similarity.

    Contract: (str, str, list[str], int, list[str], int, window=int, scorer=str) -> float
    Requires: 0 <= index1 < len(lines1); 0 <= index2 < len(lines2); window >= 0
    """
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
    """Resolve Stage 3 candidates into 1-to-1 matches and remaining unmatched lines.

    Contract: (list[str], list[str], dict[int, list[int]], list[int], threshold=float, scorer=str) -> dict
    Requires: 0 <= threshold <= 1; 1-based line numbers in candidates and unmatched_new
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
