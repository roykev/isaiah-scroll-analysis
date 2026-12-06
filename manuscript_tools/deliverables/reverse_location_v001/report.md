# Predicting position from shape features: exploratory in-sample analysis

## Main result

Shape features contain positional information, more visible after aggregation over several lines, but these fits do not provide precise column localization. With the primary three-PC representation, ten-line units have mean absolute errors of approximately 9.2–11.7 columns against a constant-median baseline of approximately 13.4. Ten PCs reduce those in-sample errors to approximately 7.2–8.9 columns. Neither result measures performance on unseen material.

## What was fitted

Ordinary least-squares regression with an intercept predicts physical column number from either the first 3 PCs or the first 10 PCs. Fits are separate for two sources, two shape families and nominal unit sizes of 1, 5 and 10 lines: 24 fits. Units have equal weight; no outcome-driven parameter tuning, clipping or additional model families were used. Missing Columns 16 and 46 retain their physical gaps. Units were previously formed within columns; this is not a test on detached fragments.

The frozen export contains full-data PCA scores, not the original feature arrays. Dictionaries, PCA and regression all use the evaluated material in this analysis. Feature extraction is unsupervised; regression uses column number as its target and is supervised positional prediction. The shape families were fitted separately. No stroke-width predictor was included.

## Primary results: first three PCs

MAE is measured in physical-column units; lower is better. The constant predictor is the median column for the same fitted sample. Its MAE varies from 13.17 to 13.35 across unit sizes and sources.

| Source and shape | 1-line MAE | 5-line MAE | 10-line MAE | 10-line MAE reduction | 10-line R² |
|---|---:|---:|---:|---:|---:|
| Wikimedia · raw shape | 11.78 | 9.90 | 9.24 | 30.8% | 0.474 |
| Wikimedia · normalized shape | 12.83 | 11.94 | 11.70 | 12.4% | 0.142 |
| Zenodo · raw shape | 11.23 | 9.98 | 9.60 | 28.1% | 0.434 |
| Zenodo · normalized shape | 12.89 | 10.27 | 9.79 | 26.7% | 0.427 |

## Ten-PC sensitivity

| Source and shape | 10-line MAE | MAE reduction | R² | Within ±5 columns |
|---|---:|---:|---:|---:|
| Wikimedia · raw shape | 7.19 | 46.1% | 0.657 | 45.5% |
| Wikimedia · normalized shape | 8.92 | 33.2% | 0.483 | 36.5% |
| Zenodo · raw shape | 8.42 | 37.0% | 0.550 | 34.2% |
| Zenodo · normalized shape | 8.57 | 35.8% | 0.536 | 31.6% |

The ten-PC models improve in-sample fit, but their extra fitted coefficients can also fit sample-specific variation. With only approximately 155–156 ten-line units per source, those gains require held-out evaluation before a localization claim. Even the best ten-PC ten-line configuration places fewer than half the units within five columns of their actual positions.

## Spatial interpretation

The fitted profiles recover some broad early-to-later variation. Single-line estimates are strongly compressed toward the center. Aggregation produces a larger range of fitted positions, but the end of the scroll remains systematically underestimated in the column-mean profiles. Thus, a feature direction associated with broad spatial organization is not a unique coordinate along the manuscript.

Low local fitting error is not a confidence estimate. Central positions can have small errors even under a constant predictor. `per_column_errors.csv` therefore includes the constant-baseline MAE beside each fitted-model MAE. The plots and metrics describe fitted associations, not independent evidence of regional reliability. Unconstrained linear predictions can also fall outside the manuscript's 1–54 range; these values are retained, not clipped or hidden.

## Figures

![](figures/actual_vs_fitted.png)

**Fig R1. Actual versus fitted position.** Each point is an evaluated unit. Rows show nominal unit sizes; columns show source and shape family. The dashed diagonal is exact localization. The two fitted models use 3 PCs and 10 PCs. All fits and evaluations are in-sample, and the common vertical scale includes predictions outside the manuscript range.

![](figures/column_mean_profiles.png)

**Fig R2. Column-mean fitted position.** Curves average predictions within each physical column. Missing columns remain gaps. The dashed diagonal is exact localization. This plot shows systematic regional bias; averaging plotted predictions does not change the unit-level errors reported above.

![](figures/per_column_error.png)

**Fig R3. In-sample absolute error along the scroll.** Each cell is mean absolute error for the units in a physical column, in column units. Lower is better. Gray denotes unavailable columns. This is an error map, not a calibrated confidence map; central-column error should be considered alongside the constant baseline in the exported table.

## Complete metrics

| Source | Shape | Lines | PCs | N units | MAE | Constant MAE | MAE reduction | RMSE | R² | Within ±5 |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Wikimedia | Raw | 1 | 3 | 1548 | 11.783 | 13.170 | 10.5% | 14.328 | 0.126 | 26.8% |
| Wikimedia | Raw | 1 | 10 | 1548 | 10.895 | 13.170 | 17.3% | 13.336 | 0.243 | 27.2% |
| Wikimedia | Raw | 5 | 3 | 312 | 9.900 | 13.250 | 25.3% | 12.156 | 0.377 | 29.2% |
| Wikimedia | Raw | 5 | 10 | 312 | 8.239 | 13.250 | 37.8% | 10.313 | 0.552 | 37.2% |
| Wikimedia | Raw | 10 | 3 | 156 | 9.244 | 13.353 | 30.8% | 11.223 | 0.474 | 33.3% |
| Wikimedia | Raw | 10 | 10 | 156 | 7.194 | 13.353 | 46.1% | 9.067 | 0.657 | 45.5% |
| Wikimedia | Normalized | 1 | 3 | 1548 | 12.826 | 13.170 | 2.6% | 15.131 | 0.025 | 22.4% |
| Wikimedia | Normalized | 1 | 10 | 1548 | 12.384 | 13.170 | 6.0% | 14.764 | 0.072 | 23.9% |
| Wikimedia | Normalized | 5 | 3 | 312 | 11.944 | 13.250 | 9.9% | 14.623 | 0.099 | 26.9% |
| Wikimedia | Normalized | 5 | 10 | 312 | 10.457 | 13.250 | 21.1% | 12.785 | 0.311 | 27.9% |
| Wikimedia | Normalized | 10 | 3 | 156 | 11.699 | 13.353 | 12.4% | 14.339 | 0.142 | 28.8% |
| Wikimedia | Normalized | 10 | 10 | 156 | 8.925 | 13.353 | 33.2% | 11.132 | 0.483 | 36.5% |
| Zenodo | Raw | 1 | 3 | 1502 | 11.226 | 13.171 | 14.8% | 13.755 | 0.193 | 28.6% |
| Zenodo | Raw | 1 | 10 | 1502 | 10.983 | 13.171 | 16.6% | 13.367 | 0.238 | 27.0% |
| Zenodo | Raw | 5 | 3 | 302 | 9.982 | 13.285 | 24.9% | 12.111 | 0.384 | 27.5% |
| Zenodo | Raw | 5 | 10 | 302 | 9.212 | 13.285 | 30.7% | 11.197 | 0.474 | 30.5% |
| Zenodo | Raw | 10 | 3 | 155 | 9.605 | 13.355 | 28.1% | 11.662 | 0.434 | 27.1% |
| Zenodo | Raw | 10 | 10 | 155 | 8.419 | 13.355 | 37.0% | 10.389 | 0.550 | 34.2% |
| Zenodo | Normalized | 1 | 3 | 1502 | 12.892 | 13.171 | 2.1% | 15.175 | 0.018 | 22.6% |
| Zenodo | Normalized | 1 | 10 | 1502 | 11.571 | 13.171 | 12.1% | 14.128 | 0.149 | 27.9% |
| Zenodo | Normalized | 5 | 3 | 302 | 10.265 | 13.285 | 22.7% | 12.466 | 0.348 | 28.1% |
| Zenodo | Normalized | 5 | 10 | 302 | 9.716 | 13.285 | 26.9% | 11.996 | 0.396 | 30.5% |
| Zenodo | Normalized | 10 | 3 | 155 | 9.795 | 13.355 | 26.7% | 11.731 | 0.427 | 29.7% |
| Zenodo | Normalized | 10 | 10 | 155 | 8.573 | 13.355 | 35.8% | 10.555 | 0.536 | 31.6% |

## Assessment for the paper

This exploratory result is consistent with the paper's broad-profiling interpretation. It demonstrates an in-sample relationship between shape features and spatial position, but does not establish accurate localization, identify writers or distinguish manuscript properties from imaging effects. It is suitable as a supplementary exploratory analysis if retained. A claim about new fragments or withheld regions requires spatial holdouts with all representations refitted within training material. No manuscript files were changed.

## Reproducibility

Run version: v001. Computation and figure-generation wall time: 4.84 seconds. CPU: AMD EPYC 9V74 80-Core Processor. Python 3.12.14; scikit-learn 1.8.0. Runtime excludes report writing and upload. The input CSV and code are included, with SHA-256 identities and environment details in run_metadata.json.

Run `python code/analyze.py` from this extracted package in an environment with NumPy, pandas, scikit-learn and Matplotlib. It writes metrics, unit-level predictions, per-column errors, fitted coefficients and figures. No random seed is needed for this deterministic OLS analysis.
