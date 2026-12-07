# Task 3 Experiment Notes: RapidFuzz Scorers & Threshold Tuning

## Overview

We evaluated **44 configurations** (recorded in `results/experiments.csv`) across two datasets:
- **Instructor dataset (`datasets/existing/eclipseTest`)**: 27 Java file comparisons, 286 ground-truth mappings.
- **Contributed dataset (`dataset/`)**: 20 multi-language file pairs (C, TypeScript, Python, C++, Ruby, TSX), 1,907 ground-truth mappings.

## How Scoring Currently Works

At present, the pipeline applies **one RapidFuzz content scorer at a time** (not a blend of multiple string scorers) in Stage 4, combined with **cosine context similarity** over a ±4-line window:

```text
Combined Score = 0.6 × Content Similarity (RapidFuzz) + 0.4 × Context Similarity (Cosine)
```

Available RapidFuzz scorers in `src/lhdiff/matching.py`:
- Character/edit distance: `levenshtein`, `damerau_levenshtein`, `osa`, `indel`, `lcs_seq`
- Prefix/character similarity: `jaro`, `jaro_winkler`
- Fuzzy/token matching: `token_sort`, `token_set`, `partial_ratio`, `partial_token_sort`, `qratio`, `wratio`

## Key Findings

### 1. Threshold matters more than swapping algorithms at `0.75`
At the initial `0.75` threshold:
- `levenshtein` scored **70.63%** on `eclipseTest` and **97.64%** on `dataset/` (**94.12%** combined).
- `jaro_winkler` (**79.37%**) and `partial_ratio` / `wratio` / `token_set` (**78.32%**) outperformed `levenshtein` at `0.75` because they are more forgiving of variable renames and partial line edits.

### 2. Sweet Spot: `levenshtein` at `threshold = 0.52`–`0.55`
Lowering the Stage 4 acceptance threshold dramatically improved recall on refactored Java lines in `eclipseTest`:

| Rank | Scorer | Threshold | `eclipseTest` | `dataset` | Combined |
|---:|---|---:|---:|---:|---:|
| 1 | `levenshtein` | `0.52` | **90.21%** | 97.85% | **96.85%** |
| 2 | `levenshtein` | `0.55` | 89.51% | **97.95%** | **96.85%** |
| 3 | `partial_ratio` | `0.65` | 89.16% | 97.95% | 96.81% |
| 4 | `levenshtein` | `0.50` | 89.51% | 97.85% | 96.76% |
| 5 | `indel` | `0.60` | 89.16% | 97.85% | 96.72% |

- **Why accuracy peaks at `0.52`–`0.55`**:
  - Above `0.55`, valid renamed/modified lines (e.g. `FontData`, `ASTResolving`, `JavaPerspectiveFactory`) fall just below threshold and are misclassified as `-1` (deleted).
  - Below `0.52` (`0.50` → `89.51%`, `0.45` → `88.46%`, `0.40` → `87.06%`), unrelated lines begin matching above threshold, introducing false positives.
- **Trade-off with Stage 5 (Line Splits)**: A lower Stage 4 threshold (`0.55`) can occasionally allow Stage 4 to greedily match half of a split line 1-to-1 before Stage 5 (`detect_line_splits`) runs. Keeping `tracker.py` at `0.75` by default preserves strict split detection, while `evaluate.py` defaults to `0.55` for best overall benchmark accuracy.

### 3. Next Ideas (Future Work)
- **Hybrid content scorer**: Blending `levenshtein` with `partial_ratio` or `token_sort` (e.g., `0.5 × levenshtein + 0.5 × partial_ratio`) could capture both exact edit distance and substring/argument-reordered lines.
- **Stage-specific thresholds**: Using a slightly higher threshold in Stage 4 (`0.65`–`0.70`) and a lower threshold in Stage 5 (`0.55`) may protect line-split recall without losing renamed-line matches.
