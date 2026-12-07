"""Shared SimHash, RapidFuzz content similarity, and cosine context metrics."""

import math
import re
from collections import Counter
from collections.abc import Iterable
from hashlib import shake_256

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

DEFAULT_SIMHASH_WIDTH = 32
DEFAULT_THRESHOLD = 0.55  # tuned levenshtein operating point (see docs/project-report.md §8)
_TOKEN_PATTERN = re.compile(r"\w+|[^\w\s]")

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


def content_fingerprint(line: str, *, width: int = DEFAULT_SIMHASH_WIDTH) -> int:
    """Return the unsigned SimHash fingerprint of one normalized source line.

    Contract: (str, width=int) -> int
    Requires: width > 0
    """
    return _simhash((line,), width)


def context_fingerprint(
    context_lines: Iterable[str], *, width: int = DEFAULT_SIMHASH_WIDTH
) -> int:
    """Return the unsigned SimHash fingerprint of surrounding neighbor lines.

    Contract: (Iterable[str], width=int) -> int
    Requires: width > 0
    """
    if isinstance(context_lines, str):
        context_lines = (context_lines,)
    return _simhash(context_lines, width)


def levenshtein_distance(s1: str, s2: str) -> int:
    """Return the Levenshtein edit distance between s1 and s2.

    Contract: (str, str) -> int
    """
    return Levenshtein.distance(s1, s2)


def content_similarity(s1: str, s2: str, *, scorer: str = "levenshtein") -> float:
    """Return a normalized similarity score between s1 and s2 using RapidFuzz.

    Contract: (str, str, scorer=str) -> float
    Requires: scorer in SCORERS; returns value in [0.0, 1.0]
    """
    if scorer not in SCORERS:
        valid = ", ".join(sorted(SCORERS))
        raise ValueError(f"Unknown scorer {scorer!r}; choose from: {valid}")
    if not s1 and not s2:
        return 1.0
    return float(SCORERS[scorer](s1, s2))


def extract_context(lines: list[str], line_index: int, *, window: int = 4):
    """Return up to `window` preceding and following neighbor lines around line_index.

    Contract: (list[str], int, window=int) -> tuple[list[str], list[str]]
    Requires: isinstance(window, int) and window >= 0
    """
    if isinstance(window, bool) or not isinstance(window, int):
        raise TypeError("window must be an integer")
    if window < 0:
        raise ValueError("window must be non-negative")

    preceding_lines = lines[max(0, line_index - window):line_index]
    following_lines = lines[
        line_index + 1:min(line_index + window + 1, len(lines))
    ]
    return preceding_lines, following_lines


def create_vocabulary(context1: list[str], context2: list[str]) -> list[str]:
    """Build a shared lowercase word vocabulary across two context slices.

    Contract: (list[str], list[str]) -> list[str]
    """
    unique_words = set()
    for line in context1 + context2:
        unique_words.update(line.lower().split())
    return list(unique_words)


def create_vector(context: list[str], vocabulary: list[str]) -> list[int]:
    """Count word occurrences of each vocabulary term in context.

    Contract: (list[str], list[str]) -> list[int]
    """
    words = " ".join(context).lower().split()
    return [words.count(word) for word in vocabulary]


def cosine_similarity(vector1: list[int], vector2: list[int]) -> float:
    """Return cosine similarity between two equal-length numeric vectors.

    Contract: (list[int], list[int]) -> float
    Requires: len(vector1) == len(vector2)
    """
    dot_product = sum(a * b for a, b in zip(vector1, vector2))
    norm1 = math.sqrt(sum(x ** 2 for x in vector1))
    norm2 = math.sqrt(sum(x ** 2 for x in vector2))
    if norm1 == 0 or norm2 == 0:
        return 0.0
    return dot_product / (norm1 * norm2)


def contextual_similarity(
    lines1: list[str],
    index1: int,
    lines2: list[str],
    index2: int,
    *,
    window: int = 4,
) -> float:
    """Compute cosine similarity between the surrounding contexts of two lines.

    Contract: (list[str], int, list[str], int, window=int) -> float
    Requires: window >= 0
    """
    preceding1, following1 = extract_context(lines1, index1, window=window)
    preceding2, following2 = extract_context(lines2, index2, window=window)

    context1 = preceding1 + following1
    context2 = preceding2 + following2
    vocabulary = create_vocabulary(context1, context2)

    vector1 = create_vector(context1, vocabulary)
    vector2 = create_vector(context2, vocabulary)
    return cosine_similarity(vector1, vector2)


def combined_similarity(content_score: float, context_score: float) -> float:
    """Combine content (0.6) and context (0.4) similarity scores.

    Contract: (float, float) -> float
    """
    return 0.6 * content_score + 0.4 * context_score


def meets_threshold(score: float, threshold: float = DEFAULT_THRESHOLD) -> bool:
    """Return True if score meets or exceeds threshold.

    Contract: (float, float) -> bool
    Requires: 0.0 <= threshold <= 1.0
    """
    return score >= threshold


def select_best_match(matches, threshold: float = DEFAULT_THRESHOLD):
    """Return the highest-scoring (candidate, score) pair meeting threshold, or None.

    Contract: (Iterable[tuple[Any, float]], float) -> tuple[Any, float] | None
    Requires: 0.0 <= threshold <= 1.0
    """
    best_matches = [
        match for match in matches
        if meets_threshold(match[1], threshold)
    ]
    if not best_matches:
        return None
    return max(best_matches, key=lambda match: match[1])


def _simhash(lines: Iterable[str], width: int) -> int:
    """Return the width-bit SimHash of all tokens in lines (0 if there are none).

    Contract: (Iterable[str], int) -> int
    Requires: width is a positive int (raises TypeError / ValueError otherwise)
    """
    if isinstance(width, bool) or not isinstance(width, int):
        raise TypeError("width must be an integer")
    if width <= 0:
        raise ValueError("width must be positive")

    token_counts = Counter(
        match.group() for line in lines for match in _TOKEN_PATTERN.finditer(line)
    )
    if not token_counts:
        return 0

    byte_width = (width + 7) // 8
    votes = [0] * width
    for token, count in token_counts.items():
        digest = shake_256(token.encode("utf-8")).digest(byte_width)
        for bit in range(width):
            byte_index, offset = divmod(bit, 8)
            if digest[byte_index] & (1 << offset):
                votes[bit] += count
            else:
                votes[bit] -= count

    fingerprint = bytearray(byte_width)
    for bit, vote in enumerate(votes):
        if vote > 0:
            byte_index, offset = divmod(bit, 8)
            fingerprint[byte_index] |= 1 << offset
    return int.from_bytes(fingerprint, "little")
