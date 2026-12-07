"""Stage 2: find unchanged lines and collect unmatched line numbers."""

from difflib import SequenceMatcher


def unix_diff(old_lines: list[str], new_lines: list[str]) -> dict:
    """Match identical lines in order and collect unmatched 1-based line numbers.

    Contract: (list[str], list[str]) -> dict[str, list]
    """
    result = {"matches": [], "unmatched_old": [], "unmatched_new": []}
    matcher = SequenceMatcher(None, old_lines, new_lines, autojunk=False)

    for tag, i, j, a, b in matcher.get_opcodes():
        if tag == "equal":
            result["matches"].extend(zip(range(i + 1, j + 1), range(a + 1, b + 1)))
        else:
            result["unmatched_old"].extend(range(i + 1, j + 1))
            result["unmatched_new"].extend(range(a + 1, b + 1))

    return result
