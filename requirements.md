# COMP-3110 Project Requirements

## 1. Functional Requirements

- **FR-01**: Provide a method that takes the paths to two versions of a file (old and new) as input and displays the line-mapping information on screen.
- **FR-02**: Identify which one-based line in the old file (left file) corresponds to which one-based line in the new file (right file).
- **FR-03**: Represent unmatched/deleted old lines using `-1` (every old line has a mapping):

  ```text
  Old file line    New file line
  1                1
  2                3
  3               -1
  4                5
  5                6
  ```

- **FR-04**: Handle line additions, deletions, modifications, and movements/reordering.
- **FR-05**: Detect when one original line has been split into multiple lines.
- **FR-06**: Be language-independent (work with source code written in different programming languages).
- **FR-07**: Clearly acknowledge any existing techniques, algorithms (LHDiff), libraries, or external resources used.

## 2. Algorithm Requirements

Implement the five stages of the LHDiff algorithm:

### Stage 1: Preprocessing

- Normalize each line.
- Remove unnecessary whitespace differences.
- Normalize capitalization.

### Stage 2: Detect Unchanged Lines

- Apply a Unix-diff-style algorithm.
- Identify unchanged lines.
- Collect unmatched old and new lines.

### Stage 3: Generate Candidate List

- Generate SimHash values for line content and context.
- Calculate Hamming distances.
- Select potential matching lines.
- The presentation suggests k = 15 candidates.

### Stage 4: Resolve Conflicts

- Calculate content similarity using normalized Levenshtein distance.
- Calculate contextual similarity using cosine similarity.
- Context consists of up to four preceding and four following lines.
- Calculate combined similarity:
  `Score = 0.6 × Content Similarity + 0.4 × Context Similarity`
- Select the best matches exceeding a similarity threshold.

### Stage 5: Detect Line Splits

- Identify unmatched lines.
- Concatenate consecutive lines in the new file.
- Compare them against original lines.
- Detect when one old line corresponds to multiple new lines.

## 3. Task 2: Contributed Dataset Requirements (Current Priority)

- **DS-01**: Create a folder named `dataset/` in the repository root to store all selected file pairs and their corresponding line-mapping files.
- **DS-02**: Include **at least 5 pairs of files** (each pair representing two different versions of the same file). *(6 pairs currently exist in `old_files/` and `new_files/` and need to be organized into `dataset/`.)*
- **DS-03**: Include **at least 50 ground-truth line mappings** across all selected file pairs, manually verified by the group (not tool-generated).
- **DS-04**: Store the expected line-mapping information in **XML files** alongside the file pairs in `dataset/`.
- **DS-05**: Cover different types of changes — **additions, deletions (`-1`), modifications, and movements** — whenever possible.

## 4. Task 3: Evaluation Requirements

- **EV-01**: Evaluate the tool against the **instructor-provided dataset** (when added) and the **new contributed dataset** separately, plus optional combined results.
- **EV-02**: Compare predicted mappings against XML ground-truth mappings (a predicted `-1` is correct if ground truth is also `-1`).
- **EV-03**: Report:
  - Total ground-truth line mappings evaluated
  - Correctly identified mappings
  - Incorrectly identified mappings (including missing predictions)
  - Accuracy: `(Correct / Total) × 100%`

## 5. Bonus Task: Bug-Introducing Change Detection

**Status:** Optional bonus — worth up to **3 additional marks** (20% of the regular project mark).

If attempted:

- Extend the line-tracking tool to identify potential bug-introducing changes from bug-fixing changes (e.g., tracing modified lines backward through Git history).
- Demonstrate with examples, evaluate effectiveness, and discuss limitations.

## 6. Current Status & Missing Items

### Completed
- Core 5-stage LHDiff pipeline implemented in `src/lhdiff/` (`preprocessing.py`, `unix_diff.py`, `candidates.py`, `similarity.py`, `matching.py`, `main.py`, `line_splits.py`, `tracker.py`) with 48 passing unit tests.
- 6 multi-language file pairs created in `old_files/` and `new_files/`.

### Still Missing (Code & Dataset)
1. **Task 2 — `dataset/` folder & XML ground-truth files (Main Priority)**:
   - Create `dataset/` with the selected file pairs (≥ 5 pairs).
   - Manually verify and write XML ground-truth mapping files totaling **≥ 50 line mappings** (covering additions, deletions as `-1`, modifications, and movements).
2. **Task 1 — Tool output & interface gaps**:
   - Update `src/lhdiff/tracker.py` so unmatched/deleted old lines are explicitly mapped to `-1` instead of omitted.
   - Expose a callable method taking two file paths (e.g., `track_files(old_path, new_path)`) that displays the one-based old-to-new mapping table (including `-1`).
   - Update `README.md` with execution instructions and acknowledgements of LHDiff / libraries used.
3. **Task 3 — Evaluation tooling**:
   - Add the instructor-provided dataset (if applicable).
   - Build an evaluation script to parse XML ground truth, run the tracker, and compute Total / Correct / Incorrect / Accuracy (%) per dataset and combined.
4. **Submission extras (later)**:
   - Project report (deferred).
   - 1-slide group member introduction PowerPoint (names + photos).
