# Analysis plan (written before any run in this folder; 8 October 2026)

Exploratory follow-up planned after the corrected B4 result was seen. No target for significance, cut location or effect size.

## Inputs (frozen, read only)
Full Wikimedia `isaiah_run_20261005T112916Z`, matched Wikimedia `wikimedia_matched_20261005T150210Z`, Zenodo `zenodo_isaiah_20261005T142538Z` (cleaned only), corrected B4 `required_validation_b4_20261006T210729Z`. Primary universe: the 52 shared physical columns, gaps at 16 and 46 preserved.

## 1. Shape-prediction metric
Reproduce the corrected B4 (same folds 1-9, 10-18, 19-27, 28-36, 37-45, 47-54; one-column buffer; component weights; models constant, linear, natural cubic spline 4 df, step, linear+step; seed 0). Add, per fold and feature:
- **Projected-axis loss.** On training lines only: strongest scan cut (archived statistic and margin rule), between-part mean difference, normalised to a unit axis, frozen; training and held-out line vectors projected on it; all models fitted and scored on the scalar projection (component-weighted squared error).
- **Low-dimensional PCA loss.** A second, unwhitened PCA fitted on the training line-mean vectors of the fold's (training-fitted) representation; k = 1, 3, 5, 10 components (all reported, none selected); the vectors are those *after* the representation's whitening. Loss summed over the k components.
Aggregation: mean over folds of the fold loss, and relative improvement vs constant per fold and as the mean of fold ratios. Scalar and vector losses are never compared directly.
Reference only: the corrected B4 full-vector loss (reproduced here).

## 2. Parameter sensitivity (≤ 15 configurations)
Baseline from code: 30 letter types; component size 5-45 x 8-40 px, min area 25 (reference scale); patch 32 (inner 24); binarisation adaptive C = 12 (Wikimedia only); seed 0.
Grid (one factor at a time): n_types 20, 50, 80; min_area 15, 40; patch 24, 40; threshold C 9, 15 (Wikimedia only); seeds 1, 2 at baseline (seed variance reported separately). Two combinations: (n_types 50, patch 40), (min_area 40, threshold 15 for Wikimedia / min_area 40, n_types 50 for Zenodo). Total 14 per source.
Per configuration and source: components and lines retained; strongest full-data cut and scan curve for the three features; per-column profile (component-weighted mean of the full-data between-part projection; descriptive) and its correlation with the baseline profile; cross-source profile correlation on shared columns; failures. No permutation tests. Zenodo binary images are not re-binarised; threshold variations apply to Wikimedia only. All affected stages are refitted; no cache is reused across configurations.

## 3. Composite strips and photographic features (Wikimedia)
Map the three composite strips to physical columns from the frozen crop geometry. Per column, from the crop with fixed masks (parchment = blurred brightness > 90, eroded; ink = adaptive threshold; background = parchment minus dilated ink): background mean and SD, contrast (background mean minus ink mean), sharpness proxy (variance of the Laplacian on parchment; a proxy only), foreground share, share of letter-sized components rejected (outside lines or border). Compare with width and shape profiles over 52 columns and within each strip and each half. Width prediction from three fixed predictors (background mean, contrast, sharpness) with the six spatial folds, unit = column, against position-only models (linear; step chosen on training). Residuals are not called "writing free of photography".

## 4. Statistical plan only
`next_calibration_plan.md`; no large simulation here.

## Amendment, 2026-10-08T06:37:18Z
The spacing/layout feature family requested on 8 October 2026 is run as a separate workstream in runs/layout_features_20261008T063718Z with its own plan (layout_analysis_plan.md). It does not change anything in this folder.
