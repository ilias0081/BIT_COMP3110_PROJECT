"""Identify potential bug-introducing commits by tracing bug fixes with LHDiff."""

from collections.abc import Callable
import re
import subprocess
from pathlib import Path

from src.lhdiff.similarity import DEFAULT_THRESHOLD, SCORERS
from src.lhdiff.stages.s01_preprocessing import normalize_line
from src.lhdiff.tracker import track_lines

LineTracker = Callable[..., list[tuple[int, int]]]

_BUG_FIX_PATTERN = re.compile(
    r"\b(fix(?:e[ds]|ing)?|bugs?|defects?|issues?|patch(?:ed|es)?|"
    r"errors?|crash(?:es|ed)?|resolv(?:e[ds]?|ing))\b",
    re.IGNORECASE,
)


# --- Git helpers ---


def _run_git(repo_path: Path, args: list[str]) -> str:
    """Run a git command in repo_path and return its stdout.

    Contract: (Path, list[str]) -> str
    Effects: Runs a git subprocess; raises CalledProcessError on failure
    """
    return subprocess.check_output(
        ["git", *args],
        cwd=repo_path,
        text=True,
        stderr=subprocess.DEVNULL,
    )


def _read_file_at_commit(repo_path: Path, commit: str, file_path: str) -> list[str] | None:
    """Return file_path's lines at commit, or None if it does not exist there.

    Contract: (Path, str, str) -> list[str] | None
    Effects: Runs git show in repo_path
    """
    try:
        content = _run_git(repo_path, ["show", f"{commit}:{file_path}"])
        return content.splitlines()
    except subprocess.CalledProcessError:
        return None


def _commit_subject(repo_path: Path, commit: str) -> str:
    """Return the one-line subject of commit.

    Contract: (Path, str) -> str
    Effects: Runs git log in repo_path
    """
    return _run_git(repo_path, ["log", "-1", "--format=%s", commit]).strip()


# --- Step 1: find bug-fix commits ---


def is_bug_fix_commit(message: str) -> bool:
    """Return True if a commit message indicates a bug fix.

    Contract: (str) -> bool
    """
    return bool(_BUG_FIX_PATTERN.search(message))


def find_bug_fix_commits(repo_path: Path, *, max_commits: int = 50) -> list[dict]:
    """Return recent commits whose subject matches bug-fix keywords.

    Contract: (Path, max_commits=int) -> list[dict[str, str]]
    Requires: repo_path is a valid Git repository; max_commits > 0
    Effects: Runs git log subprocess in repo_path
    """
    output = _run_git(
        repo_path, ["log", f"-n{max_commits}", "--format=%H%x00%s"]
    )
    fixes = []
    for line in output.splitlines():
        if "\x00" not in line:
            continue
        commit_hash, subject = line.split("\x00", 1)
        if is_bug_fix_commit(subject):
            fixes.append({"commit": commit_hash, "subject": subject})
    return fixes


# --- Step 2: identify fixed lines with LHDiff ---


def identify_fixed_lines(
    old_lines: list[str],
    new_lines: list[str],
    *,
    scorer: str = "levenshtein",
    threshold: float = DEFAULT_THRESHOLD,
    line_tracker: LineTracker = track_lines,
) -> list[int]:
    """Return 1-based old line numbers deleted or modified in a bug-fix diff.

    Contract: (list[str], list[str],
               scorer=str, threshold=float, line_tracker=LineTracker) -> list[int]
    Requires: scorer in SCORERS; 0 <= threshold <= 1
    """
    mappings = line_tracker(old_lines, new_lines, scorer=scorer, threshold=threshold)
    fixed = set()
    for old_num, new_num in mappings:
        if new_num == -1:
            fixed.add(old_num)
        elif normalize_line(old_lines[old_num - 1]) != normalize_line(new_lines[new_num - 1]):
            fixed.add(old_num)
    return sorted(fixed)


# --- Step 3: trace fixed lines back through history ---


def _trace_single_line(
    history: list[str],
    start_line: int,
    read_cached: Callable[[str], list[str] | None],
    *,
    scorer: str,
    threshold: float,
    line_tracker: LineTracker,
) -> tuple[str, int]:
    """Follow one line back through history while its normalized text stays unchanged.

    Contract: (list[str], int, Callable,
               scorer=str, threshold=float, line_tracker=LineTracker) -> tuple[str, int]
    Requires: history is newest-first and non-empty; start_line is 1-based
    """
    curr_line = start_line
    origin_commit = history[-1]
    origin_line = curr_line

    for idx in range(len(history) - 1):
        curr_commit = history[idx]
        prev_commit = history[idx + 1]
        curr_lines = read_cached(curr_commit)
        prev_lines = read_cached(prev_commit)
        if curr_lines is None or prev_lines is None:
            return curr_commit, curr_line

        mappings = line_tracker(
            prev_lines, curr_lines, scorer=scorer, threshold=threshold
        )
        reverse_map = [
            old_num for old_num, new_num in mappings if new_num == curr_line
        ]
        if not reverse_map:
            return curr_commit, curr_line

        prev_line = reverse_map[0]
        if normalize_line(prev_lines[prev_line - 1]) != normalize_line(
            curr_lines[curr_line - 1]
        ):
            return curr_commit, curr_line

        curr_line = prev_line
        origin_commit = prev_commit
        origin_line = prev_line

    return origin_commit, origin_line


def trace_line_origin(
    repo_path: Path,
    file_path: str,
    start_commit: str,
    target_lines: list[int],
    *,
    scorer: str = "levenshtein",
    threshold: float = DEFAULT_THRESHOLD,
    line_tracker: LineTracker = track_lines,
) -> list[dict]:
    """Trace each 1-based target line backward from start_commit using LHDiff.

    Contract: (Path, str, str, list[int],
               scorer=str, threshold=float, line_tracker=LineTracker) -> list[dict]
    Requires: start_commit exists in repo_path; 1-based line numbers in target_lines
    Effects: Runs git rev-list, git show, and git log subprocesses in repo_path
    """
    history = _run_git(
        repo_path, ["rev-list", start_commit, "--", file_path]
    ).splitlines()
    if not history:
        return []

    file_cache: dict[str, list[str] | None] = {}

    def read_cached(commit: str) -> list[str] | None:
        """Return file_path's lines at commit, reading each commit from git at most once.

        Contract: (str) -> list[str] | None
        Effects: Fills file_cache; runs git show on a cache miss
        """
        if commit not in file_cache:
            file_cache[commit] = _read_file_at_commit(repo_path, commit, file_path)
        return file_cache[commit]

    results = []
    for start_line in target_lines:
        origin_commit, origin_line = _trace_single_line(
            history,
            start_line,
            read_cached,
            scorer=scorer,
            threshold=threshold,
            line_tracker=line_tracker,
        )
        origin_lines = read_cached(origin_commit) or []
        snippet = (
            origin_lines[origin_line - 1].strip()
            if 1 <= origin_line <= len(origin_lines)
            else ""
        )
        results.append({
            "fixed_line": start_line,
            "introducing_commit": origin_commit,
            "introducing_subject": _commit_subject(repo_path, origin_commit),
            "introducing_line": origin_line,
            "code": snippet,
        })
    return results


# --- Pipeline: analyze one bug-fix commit ---


def analyze_fix_commit(
    repo_path: Path,
    fix_commit: str,
    *,
    scorer: str = "levenshtein",
    threshold: float = DEFAULT_THRESHOLD,
    line_tracker: LineTracker = track_lines,
) -> dict:
    """Analyze a bug-fix commit and return candidate bug-introducing changes.

    Contract: (Path, str, scorer=str, threshold=float, line_tracker=LineTracker) -> dict
    Requires: repo_path is a valid Git repository; fix_commit exists
    Effects: Runs git subprocesses in repo_path
    """
    repo_path = Path(repo_path)
    try:
        parent_commit = _run_git(repo_path, ["rev-parse", f"{fix_commit}^"]).strip()
    except subprocess.CalledProcessError:
        return {
            "fix_commit": fix_commit,
            "subject": _commit_subject(repo_path, fix_commit),
            "findings": [],
            "suspect_commits": [],
        }

    changed_files = _run_git(
        repo_path, ["diff-tree", "--no-commit-id", "--name-only", "-r", fix_commit]
    ).splitlines()

    findings = []
    suspect_commits = set()
    for file_path in changed_files:
        old_lines = _read_file_at_commit(repo_path, parent_commit, file_path)
        new_lines = _read_file_at_commit(repo_path, fix_commit, file_path)
        if old_lines is None or new_lines is None:
            continue

        fixed_lines = identify_fixed_lines(
            old_lines, new_lines,
            scorer=scorer, threshold=threshold, line_tracker=line_tracker,
        )
        if not fixed_lines:
            continue

        origins = trace_line_origin(
            repo_path, file_path, parent_commit, fixed_lines,
            scorer=scorer, threshold=threshold, line_tracker=line_tracker,
        )
        for origin in origins:
            origin["file"] = file_path
            findings.append(origin)
            suspect_commits.add(origin["introducing_commit"])

    return {
        "fix_commit": fix_commit,
        "subject": _commit_subject(repo_path, fix_commit),
        "findings": findings,
        "suspect_commits": sorted(suspect_commits),
    }


# --- CLI ---


def main(argv: list[str] | None = None) -> int:
    """Parse CLI arguments and report candidate bug-introducing commits.

    Contract: (list[str] | None) -> int
    Effects: Runs git subprocesses in the target repo and prints results to stdout
    """
    import argparse

    parser = argparse.ArgumentParser(
        description="Identify potential bug-introducing commits from bug fixes."
    )
    parser.add_argument("repo", type=Path, nargs="?", default=Path("."))
    parser.add_argument("--commit", help="Specific bug-fix commit hash to analyze.")
    parser.add_argument("--max-commits", type=int, default=20)
    parser.add_argument("--scorer", choices=sorted(SCORERS), default="levenshtein")
    parser.add_argument("--threshold", type=float, default=DEFAULT_THRESHOLD)
    args = parser.parse_args(argv)

    if args.commit:
        targets = [{"commit": args.commit, "subject": _commit_subject(args.repo, args.commit)}]
    else:
        targets = find_bug_fix_commits(args.repo, max_commits=args.max_commits)

    if not targets:
        print("No bug-fix commits found.")
        return 0

    for target in targets:
        report = analyze_fix_commit(
            args.repo, target["commit"], scorer=args.scorer, threshold=args.threshold
        )
        print(f"\nFix Commit: {report['fix_commit'][:7]} - {report['subject']}")
        if not report["findings"]:
            print("  No deleted/modified lines to trace (pure addition or non-text diff).")
            continue
        for item in report["findings"]:
            print(
                f"  {item['file']}:{item['fixed_line']} -> introduced in "
                f"{item['introducing_commit'][:7]} ({item['introducing_subject']}) "
                f"at line {item['introducing_line']}: {item['code']}"
            )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
