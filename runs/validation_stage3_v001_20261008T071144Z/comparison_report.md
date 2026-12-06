# Validation stage 3, v001: shape prediction in both sources, spacing, and dependence-aware calibration

Run `validation_stage3_v001_20261008T071144Z`, 8 October 2026. Exploratory follow-up with a plan frozen before execution (`analysis_plan.md`); reconciliation of prior analyses in `reconciliation.md`. Frozen inputs unchanged (`provenance/integrity_*.txt`). Deviations from the plan are listed in section 6.

## 1. Shape prediction with training-only representations in both sources (`shape_prediction/`)
The follow-up p1 Wikimedia results reproduce exactly (390 of 390 rows). The Zenodo cleaned measurements were re-extracted from the archived images with the frozen configuration and verified component by component against the frozen table (42,016 components, 10 fields), so Zenodo letter types, PCA, standardisation, cut and axis could be fitted on training folds only. Ratios below are held-out loss over the constant model (mean of fold ratios; pooled ratio in the table).

| Source, feature, target | Linear | Smooth | Step |
|---|---|---|---|
| Wikimedia raw shape, full vector (71 d) | 1.00 | 1.03 | 1.00 |
| Wikimedia raw shape, projected axis | 1.06 (0.70–2.60) | 0.89 (0.63–1.44) | 0.96 (0.56–1.87) |
| Wikimedia raw shape, PCA-1 | 1.03 | 0.93 | 0.89 (0.52–1.50) |
| Zenodo raw shape, full vector (training-only) | 1.00 | 1.02 | 0.99 (6/6 folds) |
| Zenodo raw shape, projected axis | 0.87 | 0.75 (6/6) | 0.71 (0.59–0.82; 6/6) |
| Zenodo raw shape, PCA-1 / 3 / 5 / 10 | 0.95 / 0.95 / 0.99 / 1.00 | 0.98 / 1.02 / 1.03 / 1.04 | 0.91 / 0.88 / 0.93 / 0.95 |
| Zenodo stroke-normalized, projected axis | 0.88 | 0.84 | 0.78 (6/6) |
| Stroke width (1 d), Wikimedia / Zenodo | 0.79 / 0.78 | 0.81 / 0.70 | 0.78 / 0.68 |

What changed with training-only Zenodo representations: almost nothing. The projected-axis step ratio moved from 0.73 (global representation) to 0.71, PCA-3 step from 0.90 to 0.88; the earlier leakage did not create the Zenodo result. The contrast between sources stands: on the narrow training-derived axis the Zenodo data show a consistent 25–30% gain for step and smooth models in every fold, the Wikimedia data a smaller gain that swings between folds (0.5 to 1.9). No dimensionality was selected; the full-vector targets remain within 3% of the constant in both sources. Losses on different targets are not comparable with each other.

## 2. Spacing (`spacing/`)
**4A, spacing as a column-level target (52 columns, six folds).** Every positional model is worse than the constant on held-out columns in both sources (pooled ratios: linear 1.70 / 1.22, step 1.52 / 1.10, spline 2.20 / 2.06 for Wikimedia / Zenodo), with the end folds driving large errors. The 4–8% between-half rise in spacing seen in the layout run does not translate into held-out predictability at column level.

**4B, does spacing add information conditional on position (column level, paired ratios with / without spacing)?**

| Target | Source | spacing vs constant | linear+spacing vs linear | smooth+spacing vs smooth |
|---|---|---|---|---|
| Width | Wikimedia | 1.03 (4/6 folds improved) | 0.75 (4/6) | 0.55 (5/6) |
| Width | Zenodo | 0.64 (4/6) | 1.03 (4/6) | 1.67 (1/6) |
| Raw-shape axis score | Wikimedia | 1.29 (3/6) | 1.22 (3/6) | 1.07 (4/6) |
| Raw-shape axis score | Zenodo | 0.72 (3/6) | 1.17 (4/6) | 1.60 (2/6) |
| Stroke-normalized axis | Wikimedia | 1.25 (2/6) | 1.48 (1/6) | 2.01 (2/6) |
| Stroke-normalized axis | Zenodo | 0.74 (4/6) | 1.30 (1/6) | 1.83 (1/6) |

(pooled ratios; the spacing predictor is the held-out column's own measured spacing, so this is prediction of one image measurement from another.) Spacing adds information only for Wikimedia width, and inconsistently; for the shape targets and for Zenodo width it adds nothing or hurts once position is in the model. The association between spacing and the broad pattern is not independent evidence for anything beyond that pattern.

## 3. Dependence-aware calibration (`calibration/`, simulated data, conditional on the fixed matched-Wikimedia representation; 500 replicates × 199 permutations per scenario, 36 scenarios × 3 features; pilot of 3 replicates first)
**Diagnostics (`s5_dependence_diagnostics.csv`).** Column-offset variance and lag-1 column correlation depend strongly on detrending: for stroke width the lag-1 correlation is 0.73 on raw column means, 0.09 after linear detrending and −0.13 after spline detrending; for raw shape 0.34 / 0.25 / 0.13. The observed trend is therefore not a stationary-noise estimate; the spline-detrended values were used as "estimated" dependence (D1) and twice them with imposed lag correlations as the stress setting (D2).

**Question A, rejection of the column-block test at nominal 0.05 (95% intervals in the table):**

| Scenario | Width D0 / D1 / D2 | Raw shape D0 / D1 / D2 | Stroke-normalized D0 / D1 / D2 |
|---|---|---|---|
| Constant mean | 0.07 / 0.05 / **0.38** | 0.06 / 0.05 / **1.00** | 0.06 / 0.04 / **0.99** |
| Linear drift 0.5 SD | 0.99 / 0.81 / 0.61 | 0.48 / 0.11 / 1.00 | 0.68 / 0.19 / 1.00 |
| Linear drift 1 SD | 1.00 / 1.00 / 0.87 | 1.00 / 0.50 / 1.00 | 1.00 / 0.75 / 1.00 |
| Step 0.5 SD (3 positions) | 1.00 / 0.95–1.00 / 0.68–0.77 | 0.93–1.00 / 0.14–0.29 / 1.00 | 0.98–1.00 / 0.27–0.59 / 0.99 |
| Step 1 SD | 1.00 / 1.00 / 0.97–1.00 | 1.00 / 0.96–1.00 / 1.00 | 1.00 / 1.00 / 1.00 |

- Under independence and under the estimated dependence the test holds its level (0.04–0.07; intervals include 0.05). Under the stress dependence it fails completely for the shape features (0.99–1.00 false rejections) and substantially for width (0.38): the block null is not robust to correlated column effects stronger than estimated.
- Power at the estimated dependence: a 1-SD step is detected in 96–100% of replicates for all features; a 0.5-SD step in 14–59% for the shape features and 95–100% for width. The observed between-part separations are 0.9 SD (width), 1.8 (raw shape) and 1.0 (stroke-normalized) along the observed axis, in these units.
- Localisation within one column of a planted 1-SD step: 99–100% (D0), 79–97% (D1), 9–56% (D2).
- Smooth drift of 1 SD is rejected in 50–100% of replicates at D1. A rejection there is correct for question A (structure beyond a constant process) and would be wrong for question B (abrupt change). The archived test therefore cannot support a localized-transition claim.

**Question B, step against smooth drift (`s5_step_vs_spline_separation.csv`; descriptive, not a calibrated test).** The ratio of the best step fit's residual sum of squares to the spline fit's was computed in every replicate. Under drift it is 1.00–1.02; under a 1-SD step it is lower for width (0.97) but indistinguishable for the shape features (1.00). Using the 5th percentile under drift as a cutoff, a 1-SD step is recognised in 93–100% of replicates for width at D0–D1 but only 13–74% for raw shape at D0–D1 and 4–5% at D2; a 0.5-SD step is rarely recognised except for width at D0. This statistic separates transition form only for the one-dimensional width feature under mild dependence; for the shape features the data as simulated do not distinguish a step from drift at the observed effect sizes.

Calibration incorporating representation learning was not run (cost about 50× the conditional run; stated omission).

## 4. Combined representation
Not implemented (secondary; individual-family results retained).

## 5. Answers to the closing questions
1. **What changed relative to prior results?** Zenodo shape results are now leakage-free and essentially unchanged. Spacing is shown to have no column-level predictive structure and to add nothing consistent beyond position (except for Wikimedia width). The calibration now covers a dependence grid: the block test's level holds at the estimated dependence but collapses under stronger column correlation, and the step-versus-drift question is shown to be unanswerable for the shape features with the present data and procedure.
2. **Strengthened:** the existence of spatial structure in width and shape in both sources (held-out gains for width in every fold; the Zenodo narrow-axis gain in every fold); the cross-source contrast in how concentrated and stable that structure is.
3. **Weakened or unresolved:** any localized-transition reading of the permutation p-values; the role of spacing as an informative family; the Wikimedia narrow-axis gain (fold-unstable); patch-size sensitivity has a documented exception for the stroke-normalized feature (patch 24, from the follow-up run); appearance covariation and segmentation uncertainty remain as documented earlier.
4. **Manuscript statements requiring correction (proposals; the manuscript is not edited here):** replace "p = 0.0001" statements with "no exceedance in 10,000 column reorderings; this tests exchangeability of columns and is anti-conservative under correlated column effects; it does not distinguish a step from smooth drift"; describe the shape signal as concentrated in a narrow direction and fold-dependent in the photograph, consistent in the binarised images; state that line spacing has no held-out predictive structure and does not add information beyond position; remove any sentence that treats the strongest single split as evidence of a transition's form or of writer count.

## 6. Deviations from the plan
- The section-5 run was interrupted once at 30,800 saved replicates because the result accumulation was quadratic; it was resumed from the saved file with a list accumulator (no replicate was recomputed or changed; seeds are per replicate). Recorded in `provenance/timings.txt`.
- The step-vs-spline statistic's search was replaced by a closed form after the first pilot (identical values, verified); the pilot was rerun.
- The s4 script failed once on a code error before any output; rerun.
- Warnings were not suppressed; none were emitted by the stage scripts (checked in the console logs).
