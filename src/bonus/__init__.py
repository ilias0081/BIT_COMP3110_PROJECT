"""Bonus task: identify potential bug-introducing changes from Git history."""

from .bug_finder import (
    analyze_fix_commit,
    find_bug_fix_commits,
    identify_fixed_lines,
    is_bug_fix_commit,
    trace_line_origin,
)

__all__ = [
    "analyze_fix_commit",
    "find_bug_fix_commits",
    "identify_fixed_lines",
    "is_bug_fix_commit",
    "trace_line_origin",
]
