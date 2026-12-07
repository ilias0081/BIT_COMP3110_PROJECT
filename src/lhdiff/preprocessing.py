"""Stage 1: normalize input lines before comparing file versions."""

from collections.abc import Iterable


def normalize_line(line: str) -> str:
    """Return line lowercased, trimmed, with internal whitespace collapsed.

    Contract: (str) -> str
    """
    return " ".join(line.lower().split())


def normalize_lines(lines: Iterable[str]) -> list[str]:
    """Normalize each source line while preserving order and blank lines.

    Contract: (Iterable[str]) -> list[str]
    """
    return [normalize_line(line) for line in lines]
