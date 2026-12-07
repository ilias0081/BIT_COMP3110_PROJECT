"""Run the LHDiff pipeline and report old-to-new line mappings."""

from collections.abc import Iterable
from pathlib import Path

from .similarity import DEFAULT_THRESHOLD, SCORERS
from .stages.s01_preprocessing import normalize_lines
from .stages.s02_unchanged import unix_diff
from .stages.s03_candidates import generate_candidates
from .stages.s04_resolve import resolve_candidates
from .stages.s05_line_splits import detect_line_splits


def track_lines(
    old_lines: Iterable[str],
    new_lines: Iterable[str],
    *,
    scorer: str = "levenshtein",
    threshold: float = DEFAULT_THRESHOLD,
) -> list[tuple[int, int]]:
    """Run the 5-stage LHDiff pipeline and return sorted 1-based mappings.

    Contract: (Iterable[str], Iterable[str], scorer=str, threshold=float) -> list[tuple[int, int]]
    Requires: scorer in SCORERS; 0 <= threshold <= 1
    """
    old = normalize_lines(old_lines)
    new = normalize_lines(new_lines)

    diff = unix_diff(old, new)
    candidates = generate_candidates(
        old, new, diff["unmatched_old"], diff["unmatched_new"]
    )
    resolved = resolve_candidates(
        old, new, candidates, diff["unmatched_new"],
        threshold=threshold, scorer=scorer,
    )
    splits = detect_line_splits(
        old, new, resolved["unmatched_old"], resolved["unmatched_new"],
        threshold=threshold,
    )

    pairs = list(diff["matches"]) + list(resolved["matches"])
    pairs.extend(
        (old_number, new_number)
        for old_number, new_numbers in splits.items()
        for new_number in new_numbers
    )
    for old_number in resolved["unmatched_old"]:
        if old_number not in splits:
            pairs.append((old_number, -1))
    return sorted(pairs)


def track_files(
    old_path: str | Path,
    new_path: str | Path,
    *,
    scorer: str = "levenshtein",
    threshold: float = DEFAULT_THRESHOLD,
) -> list[tuple[int, int]]:
    """Track lines between two file paths and display the mapping table.

    Contract: (str | Path, str | Path, scorer=str, threshold=float) -> list[tuple[int, int]]
    Requires: old_path and new_path refer to readable UTF-8 files
    Effects: Reads files from disk and prints the 1-based mapping table to stdout
    """
    old_lines = Path(old_path).read_text(encoding="utf-8").splitlines()
    new_lines = Path(new_path).read_text(encoding="utf-8").splitlines()
    mappings = track_lines(old_lines, new_lines, scorer=scorer, threshold=threshold)

    print("Old file line    New file line")
    for old_number, new_number in mappings:
        print(f"{old_number:<16}{new_number:>2}")
    return mappings


def main(argv: list[str] | None = None) -> int:
    """Parse CLI arguments and display line mappings between two files.

    Contract: (list[str] | None) -> int
    Effects: Reads both files and prints mappings to stdout; exits with status 1 on read errors
    """
    import argparse

    parser = argparse.ArgumentParser(description="Map source lines across two files.")
    parser.add_argument("old_file", type=Path)
    parser.add_argument("new_file", type=Path)
    parser.add_argument("--table", action="store_true", help="Display formatted table.")
    parser.add_argument("--scorer", choices=sorted(SCORERS), default="levenshtein")
    parser.add_argument("--threshold", type=float, default=DEFAULT_THRESHOLD)
    args = parser.parse_args(argv)

    try:
        if args.table:
            track_files(
                args.old_file,
                args.new_file,
                scorer=args.scorer,
                threshold=args.threshold,
            )
        else:
            old_lines = args.old_file.read_text(encoding="utf-8").splitlines()
            new_lines = args.new_file.read_text(encoding="utf-8").splitlines()
            for old_number, new_number in track_lines(
                old_lines,
                new_lines,
                scorer=args.scorer,
                threshold=args.threshold,
            ):
                print(f"{old_number}-{new_number}")
    except (OSError, UnicodeError, ValueError) as error:
        parser.exit(1, f"Error: {error}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
