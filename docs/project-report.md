# Language-Independent Source Code Line Tracking Across File Versions Using Hybrid SimHash and RapidFuzz Matching

> **Note for Word/IEEE Template:** Paste the title and author block into the header of the IEEE two-column conference template (`https://www.ieee.org/conferences/publishing/templates`), then the Abstract, Index Terms, and numbered sections below. The template renders section numbers as Roman numerals (I, II, ...). Fill in the group member details in the author table.

| Full Name | Student ID | Email Address |
|---|---|---|
| `[Member 1 Full Name]` | `[Student ID]` | `[Email]` |
| `[Member 2 Full Name]` | `[Student ID]` | `[Email]` |
| `[Member 3 Full Name]` | `[Student ID]` | `[Email]` |
| `[Member 4 Full Name]` | `[Student ID]` | `[Email]` |

---

## Abstract

Tracking individual source code lines across file revisions is essential for understanding software evolution, code review, and bug-history analysis, yet standard diff utilities fail when lines are modified, reordered, or split across multiple lines. In this project, we design and implement a language-independent, five-stage line-tracking tool in Python inspired by the LHDiff hybrid approach: (1) line normalization, (2) unchanged-line detection via `difflib`, (3) SimHash content/context fingerprinting with Hamming-distance candidate shortlisting, (4) conflict resolution combining RapidFuzz string similarity with cosine context similarity, and (5) one-to-many line-split detection. To evaluate our technique, we also contribute a manually verified multi-language dataset of 20 file pairs (1,907 ground-truth line mappings across C, TypeScript, Python, C++, Ruby, and TSX) stored in XML format, alongside the instructor-provided Eclipse Java benchmark (27 file comparisons, 286 mappings). Across 44 experimental runs varying RapidFuzz scorers and acceptance thresholds, we found that normalized Levenshtein similarity at a tuned threshold of `0.55` improves accuracy on the Eclipse benchmark from `70.63%` (at `0.75`) to **`89.51%`** (`256/286`) while achieving **`97.95%`** (`1,868/1,907`) on our contributed dataset and **`96.85%`** (`2,124/2,193`) combined.

---

## Index Terms

Source code evolution, line tracking, LHDiff, SimHash, Levenshtein distance, RapidFuzz, cosine similarity, software maintenance.

---

## 1. Introduction

### 1.1 Problem and Motivation
Understanding how source code changes over time requires knowing which lines in an older version of a file correspond to which lines in a newer version. Traditional line-based diff tools (such as Unix `diff`) only detect exact matches and treat modified, moved, or split lines as unrelated deletions and additions. This limits downstream software engineering tasks such as tracking code ownership, refactoring analysis, and tracing bug-introducing commits.

### 1.2 Proposed Approach
We implemented a five-stage hybrid line-tracking pipeline in Python (`src/lhdiff/`) modeled on the LHDiff architecture:
1. **Preprocessing**: Normalizes whitespace and case so formatting changes do not obscure line identity.
2. **Unchanged-Line Detection**: Uses Python's `difflib` to lock in exact unchanged line anchors first.
3. **Candidate Generation**: Computes 32-bit SimHash fingerprints (via `SHAKE-256`) of both line content and surrounding context (±4 lines) and shortlists the top $k = 15$ candidates by Hamming distance.
4. **Conflict Resolution**: Scores shortlisted pairs using a weighted combination of RapidFuzz content similarity (`0.6`) and cosine context-vector similarity (`0.4`), accepting greedy best matches above a configurable threshold.
5. **Line-Split Detection**: Concatenates consecutive unmatched new lines to detect when one original line has been split into multiple lines, while mapping remaining unmatched old lines to `-1`.

### 1.3 Main Contributions
- A modular, language-independent Python implementation of the five-stage LHDiff pipeline (`src/lhdiff/`) with `track_files()` and CLI support outputting 1-based mappings (including `-1` for deletions), backed by 55 passing unit tests.
- A newly contributed, group-verified XML dataset (`dataset/`) containing **20 file pairs** and **1,907 ground-truth mappings** across 6 programming languages.
- A systematic evaluation (`src/evaluation/evaluate.py`, `results/experiments.csv`) of **44 configurations** across 13 RapidFuzz scorers and multiple acceptance thresholds on both the contributed dataset and the instructor-provided Eclipse Java benchmark.

### 1.4 Key Findings
At the initial `0.75` threshold, `levenshtein` achieved `97.64%` on our contributed dataset and `70.63%` on `eclipseTest`. Sweeping RapidFuzz scorers and thresholds revealed that **`levenshtein` at `0.52`–`0.55`** is the optimal operating point, reaching **`89.51%`–`90.21%`** on `eclipseTest`, **`97.85%`–`97.95%`** on `dataset/`, and **`96.85%`** combined.

---

## 2. Data Collection

### 2.1 File Pair Selection
To test language independence and diverse change patterns, we collected **20 file pairs** in `dataset/` spanning **6 programming languages**:
- **C** (10 pairs): `dorphan`, `echo`, `exectime`, `forktest`, `forphan`, `grep`, `printf`, `sh`, `wc`, `zombie`
- **TypeScript** (4 pairs): `auth_service`, `dashboard_services`, `health_service`, `workflow_execution_service`
- **Python** (2 pairs): `carousel_pickup_cost`, `drone_grid_displacement`
- **C++** (2 pairs): `count_eligible_scores`, `mixed_sampler_price`
- **Ruby** (1 pair): `last_relay_before_repeat`
- **TSX / React** (1 pair): `hours`

Each pair resides in its own `snake_case` subfolder (`dataset/<pair_name>/`) containing `old.<ext>`, `new.<ext>`, and `mappings.xml`.

### 2.2 Ground-Truth Verification
Expected line mappings were manually inspected and verified line-by-line by group members rather than generated automatically by a diff tool. Each `mappings.xml` file follows the `<TEST><VERSION NUMBER="2" CHECKED="TRUE"><LOCATION ORIG="..." NEW="..." /></VERSION></TEST>` XML schema, using 1-based line numbers and `NEW="-1"` for deleted/unmatched old lines, and repeating `ORIG` across multiple `<LOCATION>` entries for one-to-many line splits.

### 2.3 Dataset Statistics and Change Coverage
Across all **20 file pairs**, the dataset contains **1,907 verified ground-truth mappings** (exceeding the minimum 5 pairs and 50 mappings), covering all required change types:
- **Deletions (`-1`)**: 25
- **Additions** (unmapped new lines): 24
- **Modifications**: 57
- **Movements / Reordering**: 20
- **Line Splits**: 8

---

## 3. Technique Description

Our tool is organized into three separated packages under `src/` (`src/lhdiff/` for the core tracker, `src/evaluation/` for Task 3 benchmarking, and `src/bonus/` for bug-introducing commit tracing). Within `src/lhdiff/`, `tracker.py` (and `__main__.py`) acts as the top-level pipeline coordinator/CLI entrypoint (`track_lines`, `track_files`), `similarity.py` consolidates the shared fingerprinting, RapidFuzz content similarity, and cosine context-similarity metrics, and `stages/` isolates each of the five stages into its own numbered module. Table 1 summarizes the pipeline; each stage is described below.

**Table 1. The five LHDiff stages as implemented.**

| Stage | Module | Input | Method | Output |
|---|---|---|---|---|
| 1. Preprocessing | `s01_preprocessing.py` | Raw old/new lines | Lowercase, trim, collapse whitespace | Normalized lines |
| 2. Unchanged lines | `s02_unchanged.py` | Normalized lines | `difflib.SequenceMatcher` (Unix-diff style) | Exact matches + unmatched old/new lines |
| 3. Candidates | `s03_candidates.py`, `similarity.py` | Unmatched lines | 32-bit SimHash of content and ±4-line context; Hamming distance | Top $k = 15$ new-line candidates per old line |
| 4. Resolve conflicts | `s04_resolve.py`, `similarity.py` | Candidates | $0.6 \times$ Levenshtein content + $0.4 \times$ cosine context; threshold `0.55` | 1-to-1 matches + remaining unmatched lines |
| 5. Line splits | `s05_line_splits.py`, `tracker.py` | Remaining unmatched lines | Concatenate consecutive new lines while similarity improves | 1-to-many splits; leftover old lines mapped to `-1` |

1. **Stage 1 — Preprocessing (`stages/s01_preprocessing.py`)**: `normalize_lines()` strips leading/trailing whitespace, collapses internal whitespace runs, and normalizes casing so cosmetic formatting edits do not hide matching lines.
2. **Stage 2 — Unchanged-Line Detection (`stages/s02_unchanged.py`)**: `unix_diff()` uses `difflib.SequenceMatcher` to match identical normalized lines in order and collects the remaining `unmatched_old` and `unmatched_new` line numbers.
3. **Stage 3 — SimHash Candidate Generation (`similarity.py`, `stages/s03_candidates.py`)**: For every unmatched line, `content_fingerprint()` and `context_fingerprint()` build 32-bit SimHash signatures using `hashlib.shake_256` over word/punctuation tokens (with a ±4-line context window). `generate_candidates()` ranks unmatched new lines by XOR Hamming distance and selects the top $k = 15$ candidates per old line.
4. **Stage 4 — Conflict Resolution (`stages/s04_resolve.py`, `similarity.py`)**: For each `(old_line, candidate_new_line)` pair, `similarity_score()` computes:
   $$\text{Score} = 0.6 \times \text{ContentSimilarity}(s_1, s_2) + 0.4 \times \text{ContextualSimilarity}(c_1, c_2)$$
   where `ContentSimilarity` uses RapidFuzz (`Levenshtein.normalized_similarity` by default, with 13 selectable scorers in `SCORERS`) and `ContextualSimilarity` computes cosine similarity over shared vocabulary word-count vectors (±4 neighbors). `resolve_candidates()` greedily assigns the highest-scoring pairs meeting the acceptance threshold (`threshold`, default `0.55` via the shared `DEFAULT_THRESHOLD` constant used by the tracker, evaluation, and bonus CLIs; see Section 4.3), breaking ties by earlier line numbers.
5. **Stage 5 — Line-Split Detection & Unmatched Output (`stages/s05_line_splits.py`, `tracker.py`)**: `detect_line_splits()` concatenates consecutive unmatched new lines while normalized content similarity strictly improves and exceeds the threshold, capturing one-to-many splits. Any remaining unmatched old lines are explicitly mapped to `-1`. `tracker.py` coordinates all five stages and exposes `track_files(old_path, new_path)` to display the 1-based `Old file line    New file line` table on screen.

---

## 4. Evaluation

### 4.1 Experimental Setup
We evaluated our tool using `src/evaluation/evaluate.py` against two datasets separately and combined:
1. **Instructor-provided dataset (`datasets/existing/eclipseTest`)**: 27 Eclipse Java file comparisons (286 ground-truth mappings).
2. **Contributed dataset (`dataset/`)**: 20 multi-language file pairs (1,907 ground-truth mappings).

Accuracy is computed as:
$$\text{Accuracy (\%)} = \frac{\text{Correct}}{\text{Total}} \times 100$$
where a predicted `-1` is counted as correct if and only if the ground truth specifies `-1` for that old line.

### 4.2 Main Results (`levenshtein`, `threshold = 0.55`)

| Dataset | Comparisons | Total | Correct | Incorrect | Accuracy |
|---|---:|---:|---:|---:|---:|
| Instructor (`eclipseTest`) | 27 | 286 | 256 | 30 | **89.51%** |
| Contributed (`dataset/`) | 20 | 1,907 | 1,868 | 39 | **97.95%** |
| **Combined** | **47** | **2,193** | **2,124** | **69** | **96.85%** |

### 4.3 Scorer and Threshold Comparison (44 Runs)
We logged 44 experiments in `results/experiments.csv` across 13 RapidFuzz scorers (`levenshtein`, `damerau_levenshtein`, `osa`, `indel`, `lcs_seq`, `jaro`, `jaro_winkler`, `token_sort`, `token_set`, `partial_ratio`, `partial_token_sort`, `qratio`, `wratio`) and thresholds from `0.40` to `0.80`:

| Scorer | Threshold | `eclipseTest` | `dataset/` | Combined |
|---|---:|---:|---:|---:|
| `levenshtein` | 0.75 (initial) | 70.63% | 97.64% | 94.12% |
| `jaro_winkler` | 0.75 | 79.37% | 97.64% | 95.26% |
| `partial_ratio` | 0.75 | 78.32% | 97.69% | 95.17% |
| `indel` | 0.60 | 89.16% | 97.85% | 96.72% |
| `partial_ratio` | 0.65 | 89.16% | 97.95% | 96.81% |
| `levenshtein` | **0.52** | **90.21%** | 97.85% | **96.85%** |
| `levenshtein` | **0.55** | 89.51% | **97.95%** | **96.85%** |
| `levenshtein` | 0.45 | 88.46% | 97.85% | 96.63% |

### 4.4 Discussion: Strengths, Failures, and Limitations
- **Where the technique performs well**: Achieves `100.00%` on clean/moderate edits (`BaseTypes`, `DialogCustomize`, `DirectoryDialog`, `GC2`, `JavaCodeScanner`, `JavaModelManager`, `JavaPerspectiveFactory`, `RefreshLocal`, `ResourceInfo`, `auth_service`, `count_eligible_scores` at `0.75`, `sh`, `printf`, `wc`, `grep`), and handles block movements (`hours`, `drone_grid_displacement`) and deletions (`-1`) accurately.
- **Where it struggles**:
  - **Heavy structural rewrites & repeated code**: On `TabFolder` (`41.67%` at `0.55`) and `PluginSearchScope` (`62.50%`), large blocks were rewritten or duplicated, causing cosine context vectors to look similar across non-matching lines.
  - **Threshold sensitivity vs. line splits**: Lowering Stage 4's threshold to `0.52`–`0.55` recovers heavily renamed lines in `eclipseTest` (+19 percentage points over `0.75`), but below `0.52` false positives increase, and a lower Stage 4 threshold can occasionally claim half of a split line 1-to-1 before Stage 5 (`detect_line_splits`) runs.
  - **Single content scorer**: Currently, Stage 4 applies one RapidFuzz scorer at a time rather than a blended multi-scorer ensemble.

---

## 5. Identification of Bug-Introducing Changes (Optional - Bonus Task)

### 5.1 Approach and Integration with LHDiff
We extended our line-tracking tool in `src/bonus/bug_finder.py` with an SZZ-inspired bug-introducing change detector (`find_bug_fix_commits`, `identify_fixed_lines`, `trace_line_origin`, `analyze_fix_commit`) that works in three steps:
1. **Bug-Fix Commit Detection**: Scans Git commit subjects for bug-fix keywords (`fix`, `bug`, `defect`, `issue`, `patch`, `error`, `crash`, `resolve`).
2. **Fixed-Line Identification via LHDiff**: Compares `parent_commit:file` and `fix_commit:file` using `track_lines()`. Any old line mapped to `-1` (deleted) or mapped to a line with different normalized content (`normalize_line`) is marked as a fixed line.
3. **Backward History Tracing**: Walks backward through each `(prev_commit, curr_commit)` pair in `git rev-list <parent_commit> -- <file>`, running `track_lines(prev_lines, curr_lines)` at each step. Unchanged or whitespace-reformatted lines that were simply moved/reordered are traced further back; the most recent commit that introduced or modified the buggy line is reported as the candidate bug-introducing commit.

### 5.2 Example Walkthrough
In a 4-commit repository (`tests/test_bug_finder.py`), commit `C2` introduces `return acc - bonus` at line 6, commit `C3` reorders `bonus = 10` above `acc = 0` without fixing the sign, and commit `C4` fixes the sign to `return acc + bonus`. Because `track_lines()` tracks lines across reorderings and whitespace changes, `analyze_fix_commit(repo, C4)` traces the modified line through `C3` back to `C2` rather than stopping at `C3`.

### 5.3 Evaluation Results and Limitations
We evaluated `analyze_fix_commit()` on 5 controlled multi-commit Git history scenarios:

| Scenario | Ground Truth Detectable | Predicted | Result |
|---|---:|---:|---|
| Direct modification fix | Yes | Yes | Correct |
| Bug moved/reordered before fix | Yes | Yes | Correct |
| Deletion-only fix | Yes | Yes | Correct |
| Whitespace-only intermediate reformat | Yes | Yes | Correct |
| Pure-addition fix (missing guard) | No | No | Missed (SZZ limitation) |

Overall, the detector correctly identified **4/5 (80.0%)** scenarios (**100%** of all 4 scenarios involving modified or deleted lines, with **0 false positives**).

**Limitations**:
- **Pure-addition fixes**: Fixes that only insert new lines (e.g., adding a missing `if b == 0: return 0` guard) leave no deleted or modified old lines to trace backward.
- **Keyword-based commit filtering**: Commit messages without explicit fix keywords are missed unless a commit hash is passed via `--commit`.
- **File renames**: Tracing across file renames requires `--follow` support in history traversal.

### 5.4 Additional Reference
- J. Śliwerski, T. Zimmermann, and A. Zeller, "When Do Changes Induce Fixes?," *ACM SIGSOFT Software Engineering Notes (MSR)*, 2005.

---

## 6. Conclusion

We built a language-independent line tracker in Python that implements all five LHDiff stages, using SimHash fingerprints to shortlist candidates and a combined Levenshtein (content) and cosine (context) score to resolve them. On the instructor-provided Eclipse benchmark and our 20-pair, six-language contributed dataset, the tool maps **96.85%** of 2,193 ground-truth lines correctly. Our scorer and threshold sweep showed that the threshold matters more than the choice of RapidFuzz scorer: lowering it from `0.75` to `0.55` raised Eclipse accuracy from `70.63%` to `89.51%` with no loss on our dataset. The same tracker supports an SZZ-style bonus extension that traced bug-introducing commits correctly in all four scenarios involving modified or deleted lines. The main remaining weaknesses are heavily rewritten or duplicated code, where context vectors become ambiguous, and the interaction between a lower Stage 4 threshold and line-split detection. Future work could combine several content scorers, tune the threshold per language, and follow file renames when tracing Git history.

---

## References

1. M. Asaduzzaman, C. K. Roy, K. A. Schneider, and M. Di Penta, "LHDiff: A Language-Independent Hybrid Approach for Tracking Source Code Lines," *IEEE International Conference on Software Maintenance (ICSM)*, 2013.
2. S. P. Reiss, "Tracking Source Locations," *ACM/IEEE International Conference on Software Engineering (ICSE)*, 2008.
3. M. Bachmann, *RapidFuzz: Rapid fuzzy string matching in Python and C++*, `https://github.com/rapidfuzz/RapidFuzz`.
4. Python Software Foundation, *Python 3 Standard Library (`difflib`, `hashlib`, `xml.etree.ElementTree`, `unittest`)*, `https://docs.python.org/3/`.
