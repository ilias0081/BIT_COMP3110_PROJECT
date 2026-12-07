# COMP 3110: Source Code Line Tracking

Language-independent source code line tracker implementing the 5-stage LHDiff approach.
It maps every line of an old file version to its line in the new version (or `-1` if deleted),
handling additions, deletions, modifications, moves, and one-to-many line splits.

## Results

Using `levenshtein` at the default threshold `0.55`:

| Dataset | Ground-truth mappings | Correct | Accuracy |
|---|---:|---:|---:|
| Instructor (`datasets/existing/eclipseTest`) | 286 | 256 | 89.51% |
| Contributed (`dataset/`, 20 pairs, 6 languages) | 1,907 | 1,868 | 97.95% |
| Combined | 2,193 | 2,124 | 96.85% |

All 44 scorer/threshold experiments are logged in `results/experiments.csv` and discussed in
`docs/project-report.md`.

## Folder structure

```text
BIT_COMP3110_PROJECT/
|-- dataset/                         # Task 2: contributed file pairs (old.*, new.*, mappings.xml)
|-- datasets/existing/eclipseTest/   # Instructor-provided Eclipse Java benchmark
|-- src/
|   |-- lhdiff/                      # Task 1: core line-tracking package
|   |   |-- __init__.py              # Exports track_lines, track_files
|   |   |-- __main__.py              # CLI: python -m src.lhdiff
|   |   |-- tracker.py               # Runs stages 1 -> 5
|   |   |-- similarity.py            # Shared math: SimHash, RapidFuzz scorers, cosine context
|   |   `-- stages/                  # The 5 LHDiff stages, in execution order
|   |       |-- __init__.py
|   |       |-- s01_preprocessing.py # Stage 1: normalize lines
|   |       |-- s02_unchanged.py     # Stage 2: detect unchanged lines (difflib)
|   |       |-- s03_candidates.py    # Stage 3: SimHash + Hamming-distance candidates (k = 15)
|   |       |-- s04_resolve.py       # Stage 4: 0.6 content + 0.4 context scoring, conflict resolution
|   |       `-- s05_line_splits.py   # Stage 5: detect one-to-many line splits
|   |-- evaluation/                  # Task 3: dataset evaluation and CSV logging
|   |   |-- __init__.py              # Exports evaluate_dataset, evaluate_pair, format_report, log_experiments
|   |   |-- __main__.py              # CLI: python -m src.evaluation
|   |   `-- evaluate.py
|   `-- bonus/                       # Bonus task: SZZ-style bug-introducing change finder
|       |-- __init__.py              # Exports analyze_fix_commit, find_bug_fix_commits, ...
|       |-- __main__.py              # CLI: python -m src.bonus
|       `-- bug_finder.py
|-- tests/                           # 55 unit tests and fixtures
|-- results/experiments.csv          # Logged evaluation runs
`-- docs/project-report.md           # Project report (IEEE template source)
```

## Setup

Requires Python 3.10+. Create a virtual environment and install RapidFuzz:

```bash
python3 -m venv .venv
.venv/bin/pip install rapidfuzz
```

## Running the Line Tracker

### From the CLI

Display the old-to-new mapping table (1-based line numbers, `-1` for deleted old lines):

```bash
.venv/bin/python -m src.lhdiff dataset/count_eligible_scores/old.cpp dataset/count_eligible_scores/new.cpp --table
```

```text
Old file line    New file line
1                1
2                2
3               -1
...
```

Without `--table`, it prints one compact `old-new` pair per line (for example `3--1`).

Optional flags:
- `--scorer <name>` (default: `levenshtein`): any of the 13 RapidFuzz scorers in `SCORERS` (`levenshtein`, `damerau_levenshtein`, `osa`, `indel`, `lcs_seq`, `jaro`, `jaro_winkler`, `token_sort`, `token_set`, `partial_ratio`, `partial_token_sort`, `qratio`, `wratio`)
- `--threshold <float>` (default: `0.55`, the tuned `levenshtein` operating point)

### From Python

```python
from src.lhdiff import track_files, track_lines

track_files("dataset/count_eligible_scores/old.cpp", "dataset/count_eligible_scores/new.cpp")  # prints the table
mappings = track_lines(old_lines, new_lines)  # [(old_line, new_line), ...], -1 for deleted lines
```

## Running Evaluation

Evaluate the instructor and contributed datasets separately (plus a combined row) and append the summary to the experiment log:

```bash
.venv/bin/python -m src.evaluation --log results/experiments.csv
```

The instructor data is in `datasets/existing/eclipseTest/`. Version 1 is
compared with each later checked version. The contributed data is in
`dataset/`, where versions 1 and 2 correspond to `old.*` and `new.*`.
Each XML annotation counts once, and a prediction can match its primary
target or an `ALT` target. Unmatched lines are scored as `-1`.

Other options:
- Pass one or more dataset directories to evaluate only those.
- `--output <path>` also saves the printed report to a file.
- `--scorer` and `--threshold` work as in the tracker.

## Bonus: Bug-Introducing Change Detection

Trace a bug-fixing commit's changed lines backward through Git history to the commit that introduced them:

```bash
.venv/bin/python -m src.bonus . --commit <fix_commit_hash>
```

Without `--commit`, it scans the last `--max-commits` commits (default `20`) for bug-fix keywords
(`fix`, `bug`, `defect`, `issue`, `patch`, `error`, `crash`, `resolve`) and analyzes each match.
It accepts the same `--scorer` and `--threshold` flags (same defaults) as the tracker.

## Running Unit Tests

```bash
.venv/bin/python -m unittest discover -s tests
```

## Acknowledgements

- **LHDiff**: M. Asaduzzaman, C. K. Roy, K. A. Schneider, and M. Di Penta, *"LHDiff: A Language-Independent Hybrid Approach for Tracking Source Code Lines"*, ICSM 2013. We follow its 5-stage architecture (preprocessing, Unix diff, SimHash candidate generation, combined content/context conflict resolution, and line-split detection).
- **SZZ**: J. Śliwerski, T. Zimmermann, and A. Zeller, *"When Do Changes Induce Fixes?"*, MSR 2005. The basis of the bonus bug-introducing change finder.
- **RapidFuzz** (`rapidfuzz`): used in `src/lhdiff/similarity.py` for normalized Levenshtein and the other string similarity scorers.
- **Python Standard Library**: `difflib`, `hashlib` (`shake_256`), `xml.etree.ElementTree`, `unittest`.
