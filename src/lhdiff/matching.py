"""Content similarity and candidate conflict resolution using RapidFuzz."""

from rapidfuzz import fuzz
from rapidfuzz.distance import (
    DamerauLevenshtein,
    Indel,
    Jaro,
    JaroWinkler,
    LCSseq,
    Levenshtein,
    OSA,
)

SCORERS = {
    "levenshtein": Levenshtein.normalized_similarity,
    "damerau_levenshtein": DamerauLevenshtein.normalized_similarity,
    "osa": OSA.normalized_similarity,
    "indel": Indel.normalized_similarity,
    "lcs_seq": LCSseq.normalized_similarity,
    "jaro": Jaro.normalized_similarity,
    "jaro_winkler": JaroWinkler.normalized_similarity,
    "token_sort": lambda s1, s2: fuzz.token_sort_ratio(s1, s2) / 100.0,
    "token_set": lambda s1, s2: fuzz.token_set_ratio(s1, s2) / 100.0,
    "partial_ratio": lambda s1, s2: fuzz.partial_ratio(s1, s2) / 100.0,
    "partial_token_sort": lambda s1, s2: fuzz.partial_token_sort_ratio(s1, s2) / 100.0,
    "qratio": lambda s1, s2: fuzz.QRatio(s1, s2) / 100.0,
    "wratio": lambda s1, s2: fuzz.WRatio(s1, s2) / 100.0,
}


def levenshtein_distance(s1: str, s2: str) -> int:
    """Return the Levenshtein edit distance between two strings."""
    return Levenshtein.distance(s1, s2)


def content_similarity(s1: str, s2: str, *, scorer: str = "levenshtein") -> float:
    """Return a normalized [0.0, 1.0] similarity score using RapidFuzz."""
    if scorer not in SCORERS:
        valid = ", ".join(sorted(SCORERS))
        raise ValueError(f"Unknown scorer {scorer!r}; choose from: {valid}")
    if not s1 and not s2:
        return 1.0
    return float(SCORERS[scorer](s1, s2))


def meets_threshold(score: float, threshold: float = 0.75) -> bool:
    """Return True if score meets or exceeds threshold."""
    return score >= threshold


def select_best_match(matches, threshold: float = 0.75):
    """Return the highest-scoring (candidate, score) pair meeting threshold."""
    best_matches = [
        match for match in matches
        if meets_threshold(match[1], threshold)
    ]
    if not best_matches:
        return None
    return max(best_matches, key=lambda match: match[1])
