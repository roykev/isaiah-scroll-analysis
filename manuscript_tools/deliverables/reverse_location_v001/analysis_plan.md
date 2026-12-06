# Reverse location analysis v001

Exploratory, entirely in-sample analysis of frozen, full-data PCA exports. No manuscript edits. No new dictionary or PCA fitting. No held-out validation or statistical significance claim.

Fit ordinary least squares with intercept: physical column number from PC1–PC3 (primary display) and PC1–PC10 (sensitivity). Fit separately for each source, shape family and nominal unit size 1/5/10: 24 fits. Use equal unit weights, no tuning, interactions, polynomial terms or clipping. Column position is the regression target only; component counts, line indices and other metadata are excluded from predictors.

Report MAE in column units, RMSE, R², fractions within 1/3/5 physical columns, and per-column signed/absolute errors. Compare MAE with the in-sample constant median-column predictor; compare squared error with the mean-column predictor via R². Report every fit and all unit predictions. Preserve gaps at missing physical columns 16 and 46. Units are dependent; do not supply confidence intervals or p-values. More PCs can improve training fit without improving generalization.

Plots: actual versus fitted column; per-column mean fitted position; per-column MAE. Primary interpretation concerns in-sample positional association, not fragment localization performance or calibrated regional confidence. Central predictions can arise from regression toward the overall mean. Raw and normalized representations are fitted separately and are not on shared PC axes.

Freeze code, configuration, input SHA-256, runtime, environment and all outputs. Preserve original inputs. Package code, report, figures, metrics, predictions and metadata.
