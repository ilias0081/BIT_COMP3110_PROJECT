import subprocess
import tempfile
import unittest
from pathlib import Path

from src.bonus.bug_finder import (
    analyze_fix_commit,
    find_bug_fix_commits,
    is_bug_fix_commit,
)


def _git(repo: Path, *args: str) -> str:
    return subprocess.check_output(
        ["git", *args],
        cwd=repo,
        text=True,
        stderr=subprocess.DEVNULL,
    ).strip()


def _init_repo(repo: Path) -> None:
    _git(repo, "init")
    _git(repo, "config", "user.name", "Test User")
    _git(repo, "config", "user.email", "test@example.com")


def _commit_file(repo: Path, rel_path: str, content: str, message: str) -> str:
    target = repo / rel_path
    target.write_text(content, encoding="utf-8")
    _git(repo, "add", rel_path)
    _git(repo, "commit", "-m", message)
    return _git(repo, "rev-parse", "HEAD")


class BugFinderTests(unittest.TestCase):
    def test_is_bug_fix_commit_matches_common_keywords(self):
        self.assertTrue(is_bug_fix_commit("Fix off-by-one loop condition"))
        self.assertTrue(is_bug_fix_commit("Resolve crash on empty input"))
        self.assertFalse(is_bug_fix_commit("Add helper for formatting"))

    def test_detects_bug_introducing_commit_across_line_movement(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            _init_repo(repo)

            c1 = _commit_file(
                repo,
                "calc.py",
                "def total(items):\n"
                "    acc = 0\n"
                "    for x in items:\n"
                "        acc += x\n"
                "    return acc\n",
                "Initial implementation",
            )
            c2_bug = _commit_file(
                repo,
                "calc.py",
                "def total(items):\n"
                "    acc = 0\n"
                "    for x in items:\n"
                "        acc += x\n"
                "    bonus = 10\n"
                "    return acc - bonus\n",
                "Add discount logic",
            )
            _commit_file(
                repo,
                "calc.py",
                "def total(items):\n"
                "    bonus = 10\n"
                "    acc = 0\n"
                "    for x in items:\n"
                "        acc += x\n"
                "    return acc - bonus\n",
                "Reorder bonus declaration to top",
            )
            c4_fix = _commit_file(
                repo,
                "calc.py",
                "def total(items):\n"
                "    bonus = 10\n"
                "    acc = 0\n"
                "    for x in items:\n"
                "        acc += x\n"
                "    return acc + bonus\n",
                "Fix wrong sign in bonus calculation",
            )

            fixes = find_bug_fix_commits(repo)
            self.assertEqual([f["commit"] for f in fixes], [c4_fix])

            result = analyze_fix_commit(repo, c4_fix)
            self.assertIn(c2_bug, result["suspect_commits"])
            self.assertNotIn(c1, result["suspect_commits"])

    def test_detects_bug_introduced_by_modifying_existing_line(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            _init_repo(repo)

            _commit_file(
                repo,
                "bounds.py",
                "def in_range(i, n):\n    return 0 <= i < n\n",
                "Initial bounds check",
            )
            c2_bug = _commit_file(
                repo,
                "bounds.py",
                "def in_range(i, n):\n    return 0 <= i <= n\n",
                "Allow upper bound during refactor",
            )
            c3_fix = _commit_file(
                repo,
                "bounds.py",
                "def in_range(i, n):\n    return 0 <= i < n\n",
                "Fix out-of-bounds index bug",
            )

            result = analyze_fix_commit(repo, c3_fix)
            self.assertEqual(result["suspect_commits"], [c2_bug])

    def test_pure_addition_fix_reports_no_suspect_lines(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            _init_repo(repo)

            _commit_file(
                repo,
                "avg.py",
                "def mean(nums):\n    return sum(nums) / len(nums)\n",
                "Initial mean function",
            )
            c2_fix = _commit_file(
                repo,
                "avg.py",
                "def mean(nums):\n    if not nums:\n        return 0\n    return sum(nums) / len(nums)\n",
                "Fix division by zero crash on empty list",
            )

            result = analyze_fix_commit(repo, c2_fix)
            self.assertEqual(result["findings"], [])
            self.assertEqual(result["suspect_commits"], [])


if __name__ == "__main__":
    unittest.main()
