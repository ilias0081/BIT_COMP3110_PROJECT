"""Stage 3: shortlist candidate line matches using SimHash."""

from heapq import nsmallest

from .similarity import content_fingerprint, context_fingerprint, extract_context


def hamming_distance(first: int, second: int) -> int:
    """Count differing bits in two unsigned fingerprints of the same width."""
    if first < 0 or second < 0:
        raise ValueError("fingerprints must be unsigned")
    return (first ^ second).bit_count()


def _line_fingerprints(lines: list[str], number: int) -> tuple[int, int]:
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
    """Return up to k unmatched new line numbers per unmatched old line.

    Pass normalized files and the 1-based unmatched numbers from unix_diff.
    Rank by ascending 60% content and 40% context Hamming distance, breaking
    ties by ascending new line number. Context comes from the full file.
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

    from .unix_diff import unix_diff

    parser = argparse.ArgumentParser(
        description="Rank unmatched lines using SimHash and Hamming distance."
    )
    parser.add_argument("old_file", type=Path, nargs="?")
    parser.add_argument("new_file", type=Path, nargs="?")
    parser.add_argument("-k", type=int, default=15)
    args = parser.parse_args()
    if (args.old_file is None) != (args.new_file is None):
        parser.error("provide both files, or omit both to run the fixture tests")

    def rank_files(old_file, new_file, k):
        old_lines = old_file.read_text(encoding="utf-8").splitlines()
        new_lines = new_file.read_text(encoding="utf-8").splitlines()
        diff = unix_diff(old_lines, new_lines)
        return generate_candidates(
            old_lines, new_lines, diff["unmatched_old"], diff["unmatched_new"], k=k
        ), diff["unmatched_new"]

    try:
        if args.old_file is not None:
            candidates, _ = rank_files(args.old_file, args.new_file, args.k)
            for old_number, new_numbers in candidates.items():
                print(f"{old_number}: {new_numbers}")
        else:
            fixture_root = Path(__file__).resolve().parents[2] / "tests" / "hamming_distance"
            # Each tuple gives an old line, its expected new line, and the maximum rank.
            expectations = {
                "test1": [(2, 2, 1)],
                "test2": [(4, 2, 1), (5, 5, 1)],
                "test3": [(6, 6, 1), (15, 15, 1)],
                "test4": [(2, 2, 5), (4, 20, 1)],
            }
            first = 0b10001001101101010000000000001011
            second = 0b11100000101001010110000011001011
            if hamming_distance(first, second) != 9:
                raise ValueError("the slide example should have Hamming distance 9")

            for name, expected in expectations.items():
                folder = fixture_root / name
                ranked, unmatched_new = rank_files(folder / "old.txt", folder / "new.txt", 15)
                eligible = set(unmatched_new)
                for shortlist in ranked.values():
                    if (
                        len(shortlist) != min(15, len(eligible))
                        or len(set(shortlist)) != len(shortlist)
                        or not set(shortlist) <= eligible
                    ):
                        raise ValueError(f"{name}: invalid candidate shortlist")
                for old_number, new_number, max_rank in expected:
                    shortlist = ranked.get(old_number, [])
                    if new_number not in shortlist[:max_rank]:
                        raise ValueError(
                            f"{name}: expected {old_number}-{new_number} in top {max_rank}"
                        )
                    rank = shortlist.index(new_number) + 1
                    print(f"{name}: {old_number}-{new_number} ranked {rank}")
            print(f"Passed all {len(expectations)} fixture tests")
    except (OSError, ValueError) as error:
        parser.exit(1, f"Error: {error}\n")
