"""Similarity helpers for LHDiff candidate generation."""

import re
from collections import Counter
from collections.abc import Iterable
from hashlib import shake_256

DEFAULT_SIMHASH_WIDTH = 32
_TOKEN_PATTERN = re.compile(r"\w+|[^\w\s]")


def content_fingerprint(line: str, *, width: int = DEFAULT_SIMHASH_WIDTH) -> int:
    """Return the unsigned SimHash fingerprint of one normalized source line.

    Use the same positive bit width when comparing fingerprints from two files.
    The integer represents a width-bit value with implicit leading zeroes.
    Empty or whitespace-only content returns zero.
    """
    return _simhash((line,), width)


def context_fingerprint(
    context_lines: Iterable[str], *, width: int = DEFAULT_SIMHASH_WIDTH
) -> int:
    """Return the unsigned SimHash fingerprint of the supplied normalized neighbors.

    Pass only surrounding lines, excluding the line whose context is being
    fingerprinted. A string is treated as one block of context. Tokens are
    counted across neighbors, independent of their order. The width and
    empty-input behavior match ``content_fingerprint``.
    """
    if isinstance(context_lines, str):
        context_lines = (context_lines,)
    return _simhash(context_lines, width)


def _simhash(lines: Iterable[str], width: int) -> int:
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
