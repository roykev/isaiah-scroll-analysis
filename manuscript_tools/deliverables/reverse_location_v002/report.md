# Reverse position prediction: nonlinear comparison, v002

## Result

Both nonlinear alternatives have lower in-sample RMSE than OLS in all 24 matched source/feature/unit-size/PC-count comparisons. Averaging several lines gives substantially better fits than single-line units. With ten-line units and ten PCs, the shallow random forest has RMSE of 7.2–9.1 physical columns, compared with approximately 15.5 for a constant mean-column predictor. Single-line forest errors remain approximately 13.1–14.9 columns across the tested PC counts and features.

An RMSE of 7–9 columns, even on the fitted data, does not support precise column-level localization. Improvement over the constant baseline is a relative fitting result, not evidence of practically adequate absolute accuracy. This analysis is retained as a supplementary exploratory result; it does not justify adding a localization capability to the main manuscript. No manuscript edits were made.

## Exact models and evaluation

All models predict physical column number from the first 3 or 10 PCs, separately for each image source, shape family and nominal unit size (1, 5 or 10 lines). Equal unit weights are used. There are 72 fits.

- **Linear:** ordinary least squares with intercept.
- **Additive spline:** cubic splines with three quantile knots per predictor and no interactions, standardized spline basis, and Ridge penalty alpha = 0.01 × sample size. This is penalized additive regression, not a specialized GAM package. The penalty is fixed relative to mean squared loss.
- **Shallow random forest:** 300 trees, maximum depth 4, minimum leaf size max(5, ceil(5% of the fitted units)), bootstrap enabled, all predictors available at a split, random seed 0. No hyperparameter tuning.

Only PC scores enter the predictors. Column is the regression target; no column identifiers, line indices or component counts enter as predictors. Component dictionaries and PCA were already fitted on the full dataset. Unit construction uses consecutive lines within known columns, so this is not a test on detached fragments. Raw and normalized shape have separate PCA coordinate systems. There is no stroke-width predictor in this experiment.

The primary measures are

$$\mathrm{RMSE}=\sqrt{\frac{1}{N}\sum_i(\widehat c_i-c_i)^2},\qquad \mathrm{RMSE}_0=\sqrt{\frac{1}{N}\sum_i(\bar c-c_i)^2}.$$

$$\text{RMSE reduction}=100\left(1-\frac{\mathrm{RMSE}}{\mathrm{RMSE}_0}\right).$$

Lower RMSE is better. Reduction in RMSE differs from reduction in squared error. Here R² = 1 − RMSE²/RMSE₀². MAE is retained only as a secondary CSV diagnostic. Predictions are not clipped to Columns 1–54. No held-out evaluation, confidence intervals or p-values are reported.

## Ten-line units: first 3 PCs

| Source and feature | Constant RMSE | Linear RMSE | Spline RMSE | Forest RMSE |
|---|---:|---:|---:|---:|
| Wikimedia · raw | 15.48 | 11.22 | 11.09 | 8.60 |
| Wikimedia · normalized | 15.48 | 14.34 | 13.73 | 12.46 |
| Zenodo · raw | 15.49 | 11.66 | 11.12 | 9.50 |
| Zenodo · normalized | 15.49 | 11.73 | 10.47 | 9.00 |

## Ten-line units: first 10 PCs

| Source and feature | Constant RMSE | Linear RMSE | Spline RMSE | Forest RMSE |
|---|---:|---:|---:|---:|
| Wikimedia · raw | 15.48 | 9.07 | 8.12 | 7.24 |
| Wikimedia · normalized | 15.48 | 11.13 | 9.75 | 9.07 |
| Zenodo · raw | 15.49 | 10.39 | 9.21 | 8.40 |
| Zenodo · normalized | 15.49 | 10.55 | 9.25 | 8.13 |

For ten-line, ten-PC forest fits, RMSE reductions are 41–53%. This is a descriptive training-fit comparison, not a validated performance ranking. Nonlinearity and greater model flexibility both contribute possible explanations for the gains. The additive spline excludes interactions; the forest permits them. This experiment does not isolate the benefit of interactions from the other model differences.

## What this adds

The reverse analysis asks whether the feature representation can be used to recover a spatial coordinate. This differs from predicting visual measurements given position. Its in-sample results indicate that the linear fit alone understated how closely a constrained nonlinear model can fit the observed feature–position relation. They do not make the feature representation a unique or accurate spatial identifier.

The next evidential step, if localization is to become a paper claim, is a frozen comparison using spatial holdouts with all representations refitted within training data. Fixed depth and leaf size limit forest flexibility but do not remove the optimism of training-set evaluation. Fits with fewer aggregated units also have more model flexibility relative to sample size; improvements with averaging cannot be attributed entirely to denoising.

## Figures

![](figures/rmse_comparison.png)

**Fig R1. In-sample RMSE by model and unit size.** Sources and shape families occupy columns; PC counts occupy rows. The dashed line is the mean-column baseline for each sample. All evaluations use fitted material; lower values mean better fit, not established generalization.

![](figures/profiles_pc3.png)

**Fig R2. Column-mean fitted position, 3 PCs.** Each curve averages fitted positions in a physical column. Rows correspond to 1-, 5- and 10-line units. Missing columns remain gaps, and the diagonal denotes exact position. Profile averaging does not change the reported unit-level RMSE.

![](figures/profiles_pc10.png)

**Fig R3. Column-mean fitted position, 10 PCs.** Same display and interpretation as R2, using the larger predictor set. All three models are evaluated on identical units within each panel.

![](figures/ten_line_scatter.png)

**Fig R4. Ten-line unit predictions.** Points are actual versus fitted columns, using 3 PCs and 10 PCs. The common vertical scale retains all fitted values, including any outside the scroll's range.

![](figures/regional_rmse.png)

**Fig R5. Regional fitting error versus local baseline error.** Curves show within-column RMSE for ten-line units. The dashed reference evaluates the single global mean-column prediction locally. A low error near the center alone is not evidence of greater reliability because the constant baseline can also have low central error. This display is descriptive and is not a calibrated confidence map.

## All model results

| Source | Shape | Lines | PCs | Model | N | RMSE | Baseline RMSE | RMSE reduction | R² |
|---|---|---:|---:|---|---:|---:|---:|---:|---:|
| Wikimedia | Raw | 1 | 3 | linear | 1548 | 14.328 | 15.327 | 6.5% | 0.126 |
| Wikimedia | Raw | 1 | 3 | spline | 1548 | 14.171 | 15.327 | 7.5% | 0.145 |
| Wikimedia | Raw | 1 | 3 | forest | 1548 | 13.868 | 15.327 | 9.5% | 0.181 |
| Wikimedia | Raw | 1 | 10 | linear | 1548 | 13.336 | 15.327 | 13.0% | 0.243 |
| Wikimedia | Raw | 1 | 10 | spline | 1548 | 13.155 | 15.327 | 14.2% | 0.263 |
| Wikimedia | Raw | 1 | 10 | forest | 1548 | 13.310 | 15.327 | 13.2% | 0.246 |
| Wikimedia | Raw | 5 | 3 | linear | 312 | 12.156 | 15.405 | 21.1% | 0.377 |
| Wikimedia | Raw | 5 | 3 | spline | 312 | 12.125 | 15.405 | 21.3% | 0.381 |
| Wikimedia | Raw | 5 | 3 | forest | 312 | 10.814 | 15.405 | 29.8% | 0.507 |
| Wikimedia | Raw | 5 | 10 | linear | 312 | 10.313 | 15.405 | 33.1% | 0.552 |
| Wikimedia | Raw | 5 | 10 | spline | 312 | 10.004 | 15.405 | 35.1% | 0.578 |
| Wikimedia | Raw | 5 | 10 | forest | 312 | 9.357 | 15.405 | 39.3% | 0.631 |
| Wikimedia | Raw | 10 | 3 | linear | 156 | 11.223 | 15.481 | 27.5% | 0.474 |
| Wikimedia | Raw | 10 | 3 | spline | 156 | 11.090 | 15.481 | 28.4% | 0.487 |
| Wikimedia | Raw | 10 | 3 | forest | 156 | 8.603 | 15.481 | 44.4% | 0.691 |
| Wikimedia | Raw | 10 | 10 | linear | 156 | 9.067 | 15.481 | 41.4% | 0.657 |
| Wikimedia | Raw | 10 | 10 | spline | 156 | 8.121 | 15.481 | 47.5% | 0.725 |
| Wikimedia | Raw | 10 | 10 | forest | 156 | 7.242 | 15.481 | 53.2% | 0.781 |
| Wikimedia | Normalized | 1 | 3 | linear | 1548 | 15.131 | 15.327 | 1.3% | 0.025 |
| Wikimedia | Normalized | 1 | 3 | spline | 1548 | 14.973 | 15.327 | 2.3% | 0.046 |
| Wikimedia | Normalized | 1 | 3 | forest | 1548 | 14.825 | 15.327 | 3.3% | 0.064 |
| Wikimedia | Normalized | 1 | 10 | linear | 1548 | 14.764 | 15.327 | 3.7% | 0.072 |
| Wikimedia | Normalized | 1 | 10 | spline | 1548 | 14.501 | 15.327 | 5.4% | 0.105 |
| Wikimedia | Normalized | 1 | 10 | forest | 1548 | 14.450 | 15.327 | 5.7% | 0.111 |
| Wikimedia | Normalized | 5 | 3 | linear | 312 | 14.623 | 15.405 | 5.1% | 0.099 |
| Wikimedia | Normalized | 5 | 3 | spline | 312 | 14.144 | 15.405 | 8.2% | 0.157 |
| Wikimedia | Normalized | 5 | 3 | forest | 312 | 13.554 | 15.405 | 12.0% | 0.226 |
| Wikimedia | Normalized | 5 | 10 | linear | 312 | 12.785 | 15.405 | 17.0% | 0.311 |
| Wikimedia | Normalized | 5 | 10 | spline | 312 | 11.900 | 15.405 | 22.8% | 0.403 |
| Wikimedia | Normalized | 5 | 10 | forest | 312 | 11.610 | 15.405 | 24.6% | 0.432 |
| Wikimedia | Normalized | 10 | 3 | linear | 156 | 14.339 | 15.481 | 7.4% | 0.142 |
| Wikimedia | Normalized | 10 | 3 | spline | 156 | 13.725 | 15.481 | 11.3% | 0.214 |
| Wikimedia | Normalized | 10 | 3 | forest | 156 | 12.459 | 15.481 | 19.5% | 0.352 |
| Wikimedia | Normalized | 10 | 10 | linear | 156 | 11.132 | 15.481 | 28.1% | 0.483 |
| Wikimedia | Normalized | 10 | 10 | spline | 156 | 9.747 | 15.481 | 37.0% | 0.604 |
| Wikimedia | Normalized | 10 | 10 | forest | 156 | 9.074 | 15.481 | 41.4% | 0.656 |
| Zenodo | Raw | 1 | 3 | linear | 1502 | 13.755 | 15.313 | 10.2% | 0.193 |
| Zenodo | Raw | 1 | 3 | spline | 1502 | 13.671 | 15.313 | 10.7% | 0.203 |
| Zenodo | Raw | 1 | 3 | forest | 1502 | 13.466 | 15.313 | 12.1% | 0.227 |
| Zenodo | Raw | 1 | 10 | linear | 1502 | 13.367 | 15.313 | 12.7% | 0.238 |
| Zenodo | Raw | 1 | 10 | spline | 1502 | 13.180 | 15.313 | 13.9% | 0.259 |
| Zenodo | Raw | 1 | 10 | forest | 1502 | 13.135 | 15.313 | 14.2% | 0.264 |
| Zenodo | Raw | 5 | 3 | linear | 302 | 12.111 | 15.436 | 21.5% | 0.384 |
| Zenodo | Raw | 5 | 3 | spline | 302 | 11.820 | 15.436 | 23.4% | 0.414 |
| Zenodo | Raw | 5 | 3 | forest | 302 | 10.955 | 15.436 | 29.0% | 0.496 |
| Zenodo | Raw | 5 | 10 | linear | 302 | 11.197 | 15.436 | 27.5% | 0.474 |
| Zenodo | Raw | 5 | 10 | spline | 302 | 10.563 | 15.436 | 31.6% | 0.532 |
| Zenodo | Raw | 5 | 10 | forest | 302 | 9.969 | 15.436 | 35.4% | 0.583 |
| Zenodo | Raw | 10 | 3 | linear | 155 | 11.662 | 15.494 | 24.7% | 0.434 |
| Zenodo | Raw | 10 | 3 | spline | 155 | 11.121 | 15.494 | 28.2% | 0.485 |
| Zenodo | Raw | 10 | 3 | forest | 155 | 9.503 | 15.494 | 38.7% | 0.624 |
| Zenodo | Raw | 10 | 10 | linear | 155 | 10.389 | 15.494 | 33.0% | 0.550 |
| Zenodo | Raw | 10 | 10 | spline | 155 | 9.214 | 15.494 | 40.5% | 0.646 |
| Zenodo | Raw | 10 | 10 | forest | 155 | 8.396 | 15.494 | 45.8% | 0.706 |
| Zenodo | Normalized | 1 | 3 | linear | 1502 | 15.175 | 15.313 | 0.9% | 0.018 |
| Zenodo | Normalized | 1 | 3 | spline | 1502 | 15.038 | 15.313 | 1.8% | 0.036 |
| Zenodo | Normalized | 1 | 3 | forest | 1502 | 14.874 | 15.313 | 2.9% | 0.056 |
| Zenodo | Normalized | 1 | 10 | linear | 1502 | 14.128 | 15.313 | 7.7% | 0.149 |
| Zenodo | Normalized | 1 | 10 | spline | 1502 | 13.949 | 15.313 | 8.9% | 0.170 |
| Zenodo | Normalized | 1 | 10 | forest | 1502 | 13.990 | 15.313 | 8.6% | 0.165 |
| Zenodo | Normalized | 5 | 3 | linear | 302 | 12.466 | 15.436 | 19.2% | 0.348 |
| Zenodo | Normalized | 5 | 3 | spline | 302 | 11.815 | 15.436 | 23.5% | 0.414 |
| Zenodo | Normalized | 5 | 3 | forest | 302 | 11.322 | 15.436 | 26.7% | 0.462 |
| Zenodo | Normalized | 5 | 10 | linear | 302 | 11.996 | 15.436 | 22.3% | 0.396 |
| Zenodo | Normalized | 5 | 10 | spline | 302 | 11.042 | 15.436 | 28.5% | 0.488 |
| Zenodo | Normalized | 5 | 10 | forest | 302 | 10.808 | 15.436 | 30.0% | 0.510 |
| Zenodo | Normalized | 10 | 3 | linear | 155 | 11.731 | 15.494 | 24.3% | 0.427 |
| Zenodo | Normalized | 10 | 3 | spline | 155 | 10.468 | 15.494 | 32.4% | 0.544 |
| Zenodo | Normalized | 10 | 3 | forest | 155 | 9.000 | 15.494 | 41.9% | 0.663 |
| Zenodo | Normalized | 10 | 10 | linear | 155 | 10.555 | 15.494 | 31.9% | 0.536 |
| Zenodo | Normalized | 10 | 10 | spline | 155 | 9.248 | 15.494 | 40.3% | 0.644 |
| Zenodo | Normalized | 10 | 10 | forest | 155 | 8.130 | 15.494 | 47.5% | 0.725 |

## Reproducibility

Version v002. Analysis and primary figure runtime: 14.68 seconds on AMD EPYC 9V74 80-Core Processor; Python 3.12.14, scikit-learn 1.8.0. Runtime describes this environment, not the author's desktop. Reporting, upload and the additional regional figure are recorded separately. The 24 OLS RMSE values reproduce v001 within numerical precision. Inputs remained unchanged.

Run `python code/analyze.py` to reproduce the numerical outputs and primary figures. `python code/report.py` builds this report and the regional plot; its HTML conversion requires Pandoc. All 72 metrics, 47,700 unit predictions, per-column errors, settings, model details, code hashes and runtime records are included. V001 remains a separate earlier run using MAE as its primary summary; v002 supersedes it for the requested RMSE and nonlinear comparison.
