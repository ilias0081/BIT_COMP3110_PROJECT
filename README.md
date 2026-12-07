# COMP 3110: Source Code Line Tracking

Language-independent source code line tracker implementing the 5-stage LHDiff approach.

## Folder structure

```text
BIT_COMP3110_PROJECT/
|-- dataset/                 # File pairs (old.*, new.*) and XML ground-truth mappings
|-- src/
|   |-- lhdiff/
|   |   |-- __init__.py
|   |   |-- similarity.py             # Shared SimHash fingerprints & context similarity
|   |   |-- stage_01_preprocessing.py # Stage 1: Normalize lines
|   |   |-- stage_02_unix_diff.py     # Stage 2: Detect unchanged lines using difflib
|   |   |-- stage_03_candidates.py    # Stage 3: Hamming-distance candidate shortlisting
|   |   |-- stage_04_matching.py      # Stage 4: Content similarity (RapidFuzz) & threshold
|   |   |-- stage_04_resolve.py       # Stage 4: Combined scoring and conflict resolution
|   |   |-- stage_05_line_splits.py   # Stage 5: Detect one-to-many line splits
|   |   |-- tracker.py                # Pipeline coordinator + track_files() / CLI
|   |   `-- evaluate.py               # Task 3 evaluation against XML ground-truth datasets
|   `-- bonus/
|       |-- __init__.py
|       `-- bug_finder.py             # Bonus: identify bug-introducing commits via Git history
|-- tests/                   # Unit tests and fixtures
|-- results/                 # Generated evaluation outputs
`-- docs/                    # Design notes and project report
```

## Setup

Create a virtual environment and install RapidFuzz:

```bash
python3 -m venv .venv
.venv/bin/pip install rapidfuzz
```

## Running the Line Tracker

### From the CLI

Display a formatted old-to-new mapping table (1-based line numbers, `-1` for unmatched/deleted old lines):

```bash
.venv/bin/python -m src.lhdiff.tracker dataset/count_eligible_scores/old.cpp dataset/count_eligible_scores/new.cpp --table
```

Optional flags:
- `--scorer {levenshtein,indel,jaro_winkler,token_sort,token_set,wratio}` (default: `levenshtein`)
- `--threshold <float>` (default: `0.75`)

### From Python

```python
from src.lhdiff.tracker import track_files

mappings = track_files("dataset/count_eligible_scores/old.cpp", "dataset/count_eligible_scores/new.cpp")
```

## Running Evaluation

Evaluate the instructor and contributed datasets separately and save the report:

```bash
.venv/bin/python -m src.lhdiff.evaluate --output docs/task3-evaluation.txt
```

The instructor data is in `datasets/existing/eclipseTest/`. Version 1 is
compared with each later checked version. The contributed data is in
`dataset/`, where versions 1 and 2 correspond to `old.*` and `new.*`.
Each XML annotation counts once, and a prediction can match its primary
target or an `ALT` target. Unmatched lines are scored as `-1`.

Pass a dataset directory to evaluate it alone, and use `--scorer` or
`--threshold` to override the tracker's defaults.

## Running Unit Tests

```bash
.venv/bin/python -m unittest discover -s tests
```

## Bonus: Bug-Introducing Change Detection

Trace bug-fixing commits backward through Git history using LHDiff:

```bash
.venv/bin/python -m src.bonus.bug_finder . --commit <fix_commit_hash>
```

## Acknowledgements

- **LHDiff**: Asaduzzaman et al., *"LHDiff: A Language-Independent Hybrid Approach for Tracking Source Code Lines"* — 5-stage architecture (preprocessing, Unix diff, SimHash candidate generation, combined content/context conflict resolution, and line-split detection).
- **RapidFuzz** (`rapidfuzz`): Used in `src/lhdiff/matching.py` for normalized Levenshtein and fuzzy string similarity scoring.
- **Python Standard Library**: `difflib`, `hashlib` (`shake_256`), `xml.etree.ElementTree`, `unittest`.
