# Analysis plan, validation stage 3, v002: single-line spacing context (written before execution, 8 October 2026)

Parent: v001 (`validation_stage3_v001_20261008T071144Z`), which it extends without modifying. Inputs: the same frozen runs plus the frozen adjacent-line measurements of `layout_features_20261008T063718Z` (reused, compatible: centre-path separation at 11 shared x positions, median, pair-level component height = median of the two lines' median heights).

## Features (per line, within its column, vertical image order)
- spacing_above(i) = the frozen pair measurement (line i−1, line i); spacing_below(i) = pair (i, i+1). Exactly the same pair value serves as spacing_below(i) and spacing_above(i+1). Centre-to-centre separations; not blank ink-to-ink gaps; no ink-gap measure is introduced.
- Primary: separation / pair-level component height. Secondary: raw pixel separation (denominator sensitivity).
- First line: no spacing_above; last line: no spacing_below. Never across columns. Flags: missing (first/last), no horizontal overlap, non-positive or crossing paths (separation ≤ 0), sparse neighbour (fewer than 5 components in either line). Large valid values retained. Missing stays missing.
- Descriptive only: mean and signed difference (below − above); not in predictor sets.

## Predictor sets (predefined, no winner chosen from outer folds)
A: above only; B: below only; C: above + below. Rows: lines with both spacings available (primary); A and B also reported on the same rows for comparability.

## Targets (line level, from v001 section 3 machinery, training-only)
width (training-standardised relative stroke width, line mean); raw-shape axis score; stroke-normalized axis score (projection on the training-derived between-part axis, training representation). Position as in v001: column + (line − 0.5)/lines in column.

## Models, per target and predictor set
1 constant; 2 spacing alone; 3 linear position; 4 linear + spacing; 5 smooth (NCS 4 df, training knots); 6 smooth + spacing. Least squares, component-count weights, spacing standardised on training lines; no tuning. Six spatial folds (1–9, 10–18, 19–27, 28–36, 37–45, 47–54) with one-column buffer; whole columns stay together.

## Reporting
Per fold: lines, components, absolute loss, ratio to constant, paired ratio to the corresponding positional model; pooled and mean ratios; coverage and exclusions by source and column. Lines are not independent replicates. No cross-dimension loss comparison. Cross-source comparison at column level (Pearson/Spearman, 52 columns, regions 1–24 and 31–54); no line-to-line comparison (no reviewed correspondence used).

## Optional five-line blocks
Not run in this version.
