# Plan: local trends along the scroll with block-permutation confidence (v004, frozen before execution, 2026-10-09 07:51 UTC)

Inputs (hashes in `evidence/input_manifest.csv`): v002 `tables/unit_scores.csv` (position-free unit PC scores; units of 10 lines primary, 5 lines as a check; both sources, both families) and the frozen sheet maps of the two source runs (17 sheets each). No refitting of any representation. No manuscript edits. No target outcome.

## 1. Series
For each source, family and window: units u with PC1–PC3 scores (v002 signs), physical column c_u and position x_u = c_u + (first_line − 1)/lines_in_column. Column means m_c over present columns (52, in physical order; gaps at 16/46 kept in the position axis, ignored in neighbour counts).
Axis: the PC among PC1–PC3 with the largest |Spearman| between score and column number. This selection is **repeated inside every permutation** (the statistics below are maxima over the three candidate axes after selection), so the post-hoc choice is accounted for. Signs are irrelevant (absolute statistics).

## 2. Statistics (all computed on the selected axis)
- S1 global trend: |Spearman(score, column)|.
- S2 sliding-window contrast, k = 3 and 5 present columns: at each boundary between consecutive present columns, mean of the next k column means minus mean of the previous k; only boundaries with full windows. Statistic: max |contrast|; the full profile is kept for the simultaneous band.
- S3 local slope: local-linear LOWESS slope (tricube weights over the ceil(0.3·n) nearest units, 2 bisquare robustifying iterations, as in v003) evaluated at the 52 column centres. Statistic: max |slope|; profile kept.
- S4 transition form (descriptive, no test): least-squares fits of constant, linear, single step (cut searched over boundaries between present columns), and flat–ramp–flat (two breakpoints a < b searched on a 0.5-column grid, linear between). Reported: RSS of each, breakpoints, ramp width b − a. Breakpoint uncertainty by a bootstrap that resamples units within each column with replacement (positions unchanged), 999 draws, percentile intervals for a, b and b − a; labelled conditional on the fixed representation.

## 3. Nulls
- N1 column-block permutation: the 52 present columns are randomly reassigned to the 52 column positions (each column's units move together); 9,999 permutations.
- N2 sheet-block permutation: the 17 sheets are randomly reordered (columns keep their order within a sheet); 9,999 permutations.
For each null: p-value of S1, S2 (k = 3, 5) and S3 as (1 + #{null ≥ observed}) / (n + 1); simultaneous 95 % bands for the S2 and S3 profiles as the 95th percentile of the null maximum (a profile value outside the band is significant at the family-wise 0.05 level under that null). Seeds: SeedSequence(20261009) spawned per (source, family, window, null). Serial dependence beyond the block structure is not modelled; v003 of stage 3 showed the column-block null to be anti-conservative for shape features under the estimated serial dependence, so N2 is the conservative reading and both are reported.

## 4. Outputs
`tables/local_trend_tests.csv` (observed statistics and p-values per null), `tables/profiles.csv` (contrast and slope profiles with bands), `tables/transition_fits.csv` (S4 with bootstrap intervals), `figures/local_trends.png`, `run_metadata.json`, `manifest.sha256`, review ZIP + SHA-256. Deviations appended below.

## Deviations
(none at freeze)
