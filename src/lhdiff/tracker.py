"""Run the LHDiff pipeline and report old-to-new line mappings."""

from collections.abc import Iterable

from .candidates import generate_candidates
from .line_splits import detect_line_splits
from .main import resolve_candidates
from .preprocessing import normalize_lines
from .unix_diff import unix_diff


def track_lines(
    old_lines: Iterable[str], new_lines: Iterable[str]
) -> list[tuple[int, int]]:
    """Return sorted 1-based mappings, with one pair per target of a split."""
    old = normalize_lines(old_lines)
    new = normalize_lines(new_lines)

    diff = unix_diff(old, new)
    candidates = generate_candidates(
        old, new, diff["unmatched_old"], diff["unmatched_new"]
    )
    resolved = resolve_candidates(old, new, candidates, diff["unmatched_new"])
    splits = detect_line_splits(
        old, new, resolved["unmatched_old"], resolved["unmatched_new"]
    )

    pairs = diff["matches"] + resolved["matches"]
    pairs.extend(
        (old_number, new_number)
        for old_number, new_numbers in splits.items()
        for new_number in new_numbers
    )
    return sorted(pairs)


if __name__ == "__main__":
    import argparse
    from pathlib import Path

    parser = argparse.ArgumentParser(description="Map source lines across two files.")
    parser.add_argument("old_file", type=Path)
    parser.add_argument("new_file", type=Path)
    args = parser.parse_args()

    try:
        old_lines = args.old_file.read_text(encoding="utf-8").splitlines()
        new_lines = args.new_file.read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeError) as error:
        parser.exit(1, f"Error: {error}\n")

    for old_number, new_number in track_lines(old_lines, new_lines):
        print(f"{old_number}-{new_number}")
