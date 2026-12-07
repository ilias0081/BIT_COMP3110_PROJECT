# COMP 3110: Source Code Line Tracking

Python project for implementing the LHDiff approach described in the project
introduction slides.

## Folder structure

```text
BIT_COMP3110_PROJECT/
|-- old_files/               # Original versions of files to compare
|-- new_files/               # Updated versions of the same files
|-- src/
|   `-- lhdiff/              # Python implementation
|       |-- __init__.py
|       |-- main.py          # Coordinate matching and similarity functions
|       |-- preprocessing.py # Normalize lines
|       |-- unchanged.py     # Detect unchanged lines using diff
|       |-- similarity.py    # SimHash fingerprints and context similarity
|       |-- candidates.py    # Generate candidate line matches
|       |-- matching.py      # Content similarity and conflict resolution
|       |-- line_splits.py   # Detect one-to-many line mappings
|       `-- tracker.py       # Coordinate the line-tracking pipeline
|-- datasets/
|   |-- existing/            # Existing evaluation datasets and expected mappings
|   `-- contributed/         # New evaluation dataset and expected mappings
|-- results/                # Generated line mappings and evaluation reports
|-- tests/                  # Unit tests and fixtures
`-- docs/                   # Design notes and project report
```

## File pairs

Use matching relative paths in `old_files/` and `new_files/`, for example
`old_files/example.java` and `new_files/example.java`. These folders hold input
files; the implementation itself is Python and should remain language independent.

## Planned implementation

1. Normalize lines and detect unchanged lines.
2. Generate candidates using SimHash of line content and surrounding context.
3. Resolve matches using content and context similarity.
4. Detect line splits and output old-to-new line mappings.
5. Evaluate against existing datasets and a contributed dataset covering at
   least 25 file pairs with known line mappings.

The slides also propose extending the tool to identify bug-introducing changes
from bug-fix changes. That extension can be added after the core tracker works.

Keep expected mappings alongside each evaluation dataset. Store generated
predictions and evaluation summaries in `results/`.

## Task 3 evaluation

From the repository root, install RapidFuzz and run both evaluations.

```powershell
python -m pip install rapidfuzz==3.14.7
python -m src.lhdiff.evaluate --output docs/task3-evaluation.txt
```

The instructor data is in `datasets/existing/eclipseTest/`. The evaluator
compares version 1 with each later version marked `CHECKED="TRUE"`. The
contributed data is in `dataset/`. Its XML uses the same annotation format,
with version 1 corresponding to `old.*` and version 2 to `new.*`.

Each annotated row counts once. A predicted target listed in the row or in
one of its `ALT` elements earns a correct result. An old line omitted by the
tracker counts as `-1`. A split annotated across multiple rows is scored
one row at a time.

## SimHash fingerprints

`content_fingerprint(line, *, width=32)` hashes one normalized line.
`context_fingerprint(context_lines, *, width=32)` hashes an iterable of
normalized neighboring lines or a string containing those lines. For LHDiff,
pass up to four lines before and four lines after the target line. Both
functions are in `src/lhdiff/similarity.py`.

Both functions ignore whitespace, group consecutive Unicode word characters
into tokens, and keep each punctuation or other non-whitespace character as a
separate token. Case comes from the supplied normalized text. Context combines
the token counts for all its lines, so changing neighbor order leaves the
fingerprint unchanged.

Each distinct token is encoded as UTF-8 and hashed with SHAKE-256. Digest bits
are read from the least significant bit of each byte, starting with the first
byte. A set bit adds the token's frequency to that bit's vote, and a clear bit
subtracts it. Positive votes set output bits. Ties and empty inputs produce
zero bits.

The result is an unsigned integer with implicit leading zeroes at the chosen
width. Use a shared width across file versions and count the set bits in the
XOR of two fingerprints to get their Hamming distance. Candidates shortlisted
by Hamming distance can then be scored using Levenshtein distance and cosine
similarity.

For `L` input lines, `C` characters, `U` distinct tokens, and width `W`,
tokenization and voting take `O(L + C + U × W)` time. Auxiliary space is
`O(S + W)`, where `S` is the total number of characters in the distinct tokens.

Run the unit tests from the repository root with `python3 -m unittest discover -s tests`.
