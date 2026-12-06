# Local trends along the scroll with block-permutation confidence (v004)

Run `position_free_local_trend_v004_20261009T075113Z`; inputs: v002 unit scores (position-free PC1–PC3 of the 10- and 5-line unit residual means) and the frozen sheet maps (17 sheets per source); hashes in `evidence/input_manifest.csv`; plan frozen before execution, no deviations. 9,999 permutations per null, 999 bootstrap draws; 8.8 min single process; no warnings. The axis (most position-correlated of PC1–PC3) was re-selected inside every permutation, so the p-values pay for that choice. Everything is conditional on the fixed representation; serial dependence beyond the block structure is not modelled, so the column-block p-values are anti-conservative for shape features (stage-3 v003) and the sheet-block values are the conservative reading. Tables: `tables/local_trend_tests.csv`, `profiles.csv`, `transition_fits.csv`; figure `figures/local_trends.png`.

## 1. Is there a trend at all? (S1, |Spearman| of unit score with column; 10-line units)

| | axis | observed | p column-block | p sheet-block |
|---|---|---|---|---|
| Wikimedia raw | PC1 | 0.51 | 0.0001 | **0.016** |
| Wikimedia stroke-norm | PC2 | 0.29 | 0.024 | 0.19 |
| Zenodo raw | PC2 | 0.53 | 0.0001 | **0.0025** |
| Zenodo stroke-norm | PC2 | 0.53 | 0.0001 | **0.0022** |

5-line units give the same picture (sheet-block p 0.028, 0.16, 0.0015, 0.0015). A monotone association between the position-free axis and position is supported under both nulls in three of the four cases; for Wikimedia stroke-normalised shape it holds only under the less conservative column null. The sheet-block null's 95th percentile of |Spearman| is 0.36–0.44 (17 exchangeable blocks give a wide null), which is why a correlation of 0.29 is not distinguishable from sheet-level noise.

## 2. Is any part of it local? (S2 window contrast, S3 local slope; family-wise 0.05 bands)

- **Window contrast (3 or 5 columns after minus before):** the largest local contrast is *not* unusual under either null in any case — p = 0.62–0.97 (k = 3) and 0.27–0.92 (k = 5, sheet-block); only Wikimedia raw at k = 5 reaches 0.036 under the column null. The observed profiles stay well inside the simultaneous bands (figure, left column). The high p-values (0.8–0.97) say the series is *smoother* than random column arrangements: adjacent columns are more alike than the null expects, which is what a gradual trend plus serial dependence produces, and the opposite of what an abrupt change would produce.
- **Local slope:** no segment of the ramp (columns ≈ 20–33) has a slope outside the simultaneous band in any case (the ramp slopes are 0.005–0.009 per column against bands of 0.010–0.014). The only exceedance anywhere is the **end-of-scroll decline in Wikimedia raw shape (columns 48–54)**, significant under the column null (p = 0.005) but not under the sheet null (0.13).

So the trend is detectable as a whole (section 1) but no part of it is detectable as a local event: with ~3 units per column and column-to-column scatter of ±0.5 SD, a change spread over a dozen columns does not produce a local statistic that beats the max over 45–50 positions.

## 3. Step or ramp? (S4, descriptive; bootstrap within columns)

| | step cut | ramp (start–end, width) | width 95 % bootstrap | RSS ramp / step | RSS step / constant |
|---|---|---|---|---|---|
| Wikimedia raw | after 20 | 1.5–30.0 (28.5) | **8.5–32** | 0.930 | 0.64 |
| Wikimedia stroke-norm | after 19 | 19.5–20.5 (1.0) | 1–14 | 0.989 | 0.75 |
| Zenodo raw | after 26 | 26.0–28.0 (2.0) | 1–13.5 | 0.996 | 0.62 |
| Zenodo stroke-norm | after 26 | 12.5–30.5 (18.0) | 1–22.5 | 0.976 | 0.60 |

Both a single step and a flat–ramp–flat fit reduce the residual variance by 25–40 % relative to a constant mean, and the ramp improves on the step by only 0.4–7 % with two extra parameters. The bootstrap width intervals include a one-column ramp (a step) in three of four cases; only Wikimedia raw shape excludes it (width ≥ 8.5 columns, i.e. a rise spread over the first half of the scroll). The step/ramp location is consistent across the two Zenodo families (26–28) and across the two Wikimedia families (19–20); it differs between sources by about six columns.

## 4. Reading
1. **A trend exists**: the position-free shape axis changes monotonically along the scroll in both photographs (sheet-block p ≤ 0.016 for raw shape in both, ≤ 0.0022 for Zenodo stroke-normalised; not established for Wikimedia stroke-normalised).
2. **No local change is detectable**: no 3- or 5-column neighbourhood differs from its predecessor more than random arrangements of the columns would produce, and no local slope is significant except the end-of-scroll decline in one case. The ramp seen in the LOWESS curves is not individually significant anywhere along its length.
3. **Step versus ramp remains unresolved** by these data: the two fits are nearly equivalent, and the bootstrap cannot rule out a one-column transition in three of four cases — nor a transition over 13–22 columns. Only Wikimedia raw shape favours a gradual rise, and that is the feature family most exposed to ink and stroke differences along the photograph.
4. None of this bears on the number of hands; it describes the position dependence of a shape axis found without position, conditional on the fitted dictionary and PCA, with 52 columns and 17 sheets as the effective sample.
