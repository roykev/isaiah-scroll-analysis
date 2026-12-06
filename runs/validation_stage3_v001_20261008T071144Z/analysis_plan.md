# Analysis plan, validation stage 3 (v001; written before execution, 8 October 2026)

Objective unchanged: how much spatial structure accessible images and label-free classical methods recover, with explicit statistical assessment. No result is a target. All analyses are exploratory follow-ups.

## Versions
analysis/specification: stage3 v001. Code: snapshot in `code/` (project is not a git repository; SHA-256 of every file recorded). Configuration: `config.json`. Output schema: 1. Parent runs: wikimedia_matched_20261005T150210Z, zenodo_isaiah_20261005T142538Z, isaiah_run_20261005T112916Z (cache), required_validation_b4_20261006T210729Z, followup_validation_20261008T062105Z, layout_features_20261008T063718Z.

## Section 3: shape prediction, both sources, training-only representations
Folds, buffers, loss, weighting, models and targets exactly as in `reconciliation.md`. New: Zenodo representation refitted within each outer fold from re-extracted raw HOG (identity-verified against the frozen component table). Reported per fold: held-out lines and components, absolute loss, ratio to constant; pooled ratio and mean fold ratio; invalid evaluations. No dimensionality is selected from outer folds. Seeds: 0.

## Section 4A: spacing as a column-level target
Target: column median of adjacent-line separation over robust component height (layout run, non-sparse lines), 52 columns per source. Models: constant, linear, step (training-chosen, candidate cuts between consecutive training columns, at least 3 training columns on each side), natural spline 4 df; same six folds and buffers; loss = squared error per column, unweighted (unit = column). Raw spacing and denominator trajectories shown.

## Section 4B: does spacing add information?
Targets per held-out column (unit = column): width (component-weighted column mean of relative stroke width); raw-shape and stroke-normalized scores = component-weighted column mean of held-out line projections on the training-derived between-part axis (from Section 3's folds; values depend on the fold). Models: constant; spacing alone; linear; linear + spacing; smooth (NCS 4 df); smooth + spacing. Spacing predictor = the held-out column's own measured spacing (an image measurement available for that column), standardised with training mean/sd. Linear least squares, no regularisation (≤ 5 parameters for 40–45 training columns). Reported: per-fold losses and paired ratios (with-spacing / without-spacing on the same basis), pooled and mean ratios.

## Section 5: dependence-aware calibration (conditional on the fixed matched-Wikimedia representation)
Diagnostics: column-offset variance, lag-1 column correlation, within-column lag-1 line correlation, estimated on raw line means and after linear and spline (4 df) detrending; reported as a range.
Scenarios (frozen): dependence D0 independent; D1 column offsets at the detrended estimate; D2 offsets at twice the estimate with column lag-1 correlation 0.5 and within-column line correlation 0.3. Mean patterns: constant; linear drift (0.5, 1 SD); half-sine drift (0.5, 1 SD); step after column 12, 27, 42 (0.5, 1 SD); linear drift 0.5 + step 0.5 after 27. Amplitude unit: residual SD along a seeded random direction. 36 scenarios × 3 features. Replicates: 500; permutations: 199 (p resolution 1/200; levels 0.05 and 0.01 reported, 0.01 at low resolution). Pilot: 3 replicates per scenario first. Seed 0. Each replicate repeats the full eligible cut search. Question A: rejection rate of the archived column-block test. Question B: descriptive distribution of a step-vs-spline training-fit ratio (global least squares, step location searched over admissible cuts) under drift and step scenarios; not a calibrated test.
Calibration incorporating representation learning: not run (cost about 50× the conditional run); stated as an omission.

## Section 6: combined representation
Not implemented in this run (secondary); individual-family results retained.

## Exclusions and rules
No held-out component enters any learned stage. Column-level values are never duplicated across lines. Missing columns are gaps. Warnings are not suppressed. Frozen runs are not edited.
