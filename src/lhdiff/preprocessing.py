"""Stage 1: normalize input lines before comparing file versions."""

from collections.abc import Iterable


def normalize_line(line: str) -> str:
    """Lowercase a line, trim its edges, and collapse whitespace to single spaces."""
    return " ".join(line.lower().split())


def normalize_lines(lines: Iterable[str]) -> list[str]:
    """Normalize each source line and preserve its position, including blank lines."""
    return [normalize_line(line) for line in lines]
