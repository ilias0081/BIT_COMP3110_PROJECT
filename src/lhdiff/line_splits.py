"""Stage 5: detect old lines that map to consecutive new lines."""

from .matching import content_similarity, meets_threshold


def detect_line_splits(
    old_lines: list[str],
    new_lines: list[str],
    unmatched_old: list[int],
    unmatched_new: list[int],
    *,
    threshold: float = 0.75,
) -> dict[int, list[int]]:
    """Return split mappings using 1-based line numbers from earlier stages.

    Pass normalized file contents and the line numbers still unmatched. Grow
    each consecutive span while its content similarity strictly improves. If
    accepted spans overlap, prefer the higher score, then the earlier old and
    new line numbers.
    """
    if not 0 <= threshold <= 1:
        raise ValueError("threshold must be between 0 and 1")
    if any(not 1 <= number <= len(old_lines) for number in unmatched_old):
        raise ValueError("unmatched old line number is outside the file")
    if any(not 1 <= number <= len(new_lines) for number in unmatched_new):
        raise ValueError("unmatched new line number is outside the file")

    parts = {
        number: " ".join(new_lines[number - 1].split())
        for number in unmatched_new
    }
    candidates = []
    for old_number in sorted(set(unmatched_old)):
        original = " ".join(old_lines[old_number - 1].split())
        if not original:
            continue

        for start, text in parts.items():
            if not text or not parts.get(start + 1):
                continue
            previous_score = content_similarity(original, text)
            end = start + 1

            while part := parts.get(end):
                text += " " + part
                score = content_similarity(original, text)
                if score <= previous_score:
                    break
                if meets_threshold(score, threshold):
                    candidates.append((-score, old_number, start, end))
                previous_score = score
                end += 1

    splits = {}
    used_new = set()
    for _, old_number, start, end in sorted(candidates):
        span = range(start, end + 1)
        if old_number not in splits and used_new.isdisjoint(span):
            splits[old_number] = list(span)
            used_new.update(span)

    return splits
