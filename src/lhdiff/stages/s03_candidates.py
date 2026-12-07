"""Stage 3: shortlist candidate line matches using SimHash."""

from heapq import nsmallest

from ..similarity import content_fingerprint, context_fingerprint, extract_context


def hamming_distance(first: int, second: int) -> int:
    """Count differing bits between two unsigned fingerprints of the same width.

    Contract: (int, int) -> int
    Requires: first >= 0 and second >= 0
    """
    if first < 0 or second < 0:
        raise ValueError("fingerprints must be unsigned")
    return (first ^ second).bit_count()


def _line_fingerprints(lines: list[str], number: int) -> tuple[int, int]:
    """Return the (content, context) SimHash fingerprints of 1-based line number.

    Contract: (list[str], int) -> tuple[int, int]
    Requires: 1 <= number <= len(lines) (raises ValueError otherwise)
    """
    if not 1 <= number <= len(lines):
        raise ValueError(f"line number {number} is outside the file")
    index = number - 1
    before, after = extract_context(lines, index)
    return content_fingerprint(lines[index]), context_fingerprint(before + after)


def generate_candidates(
    old_lines: list[str],
    new_lines: list[str],
    unmatched_old: list[int],
    unmatched_new: list[int],
    *,
    k: int = 15,
) -> dict[int, list[int]]:
    """Shortlist up to k unmatched new line numbers per unmatched old line.

    Contract: (list[str], list[str], list[int], list[int], k=int) -> dict[int, list[int]]
    Requires: k >= 0; 1-based line numbers in unmatched_old/unmatched_new
    """
    if k < 0:
        raise ValueError("k must be non-negative")

    new_fingerprints = {
        number: _line_fingerprints(new_lines, number) for number in unmatched_new
    }
    candidates = {}
    for old_number in unmatched_old:
        old_content, old_context = _line_fingerprints(old_lines, old_number)
        # Use the equivalent integer weights so equal distances tie exactly.
        ranked = nsmallest(
            k,
            (
                (
                    3 * hamming_distance(old_content, new_content)
                    + 2 * hamming_distance(old_context, new_context),
                    new_number,
                )
                for new_number, (new_content, new_context) in new_fingerprints.items()
            ),
        )
        candidates[old_number] = [number for _, number in ranked]

    return candidates


if __name__ == "__main__":
    import argparse
    from pathlib import Path

    from .s02_unchanged import unix_diff

    parser = argparse.ArgumentParser(
        description="Rank unmatched lines using SimHash and Hamming distance."
    )
    parser.add_argument("old_file", type=Path)
    parser.add_argument("new_file", type=Path)
    parser.add_argument("-k", type=int, default=15)
    args = parser.parse_args()

    try:
        old_lines = args.old_file.read_text(encoding="utf-8").splitlines()
        new_lines = args.new_file.read_text(encoding="utf-8").splitlines()
        diff = unix_diff(old_lines, new_lines)
        candidates = generate_candidates(
            old_lines, new_lines, diff["unmatched_old"], diff["unmatched_new"], k=args.k
        )
    except (OSError, ValueError) as error:
        parser.exit(1, f"Error: {error}\n")

    for old_number, new_numbers in candidates.items():
        print(f"{old_number}: {new_numbers}")
