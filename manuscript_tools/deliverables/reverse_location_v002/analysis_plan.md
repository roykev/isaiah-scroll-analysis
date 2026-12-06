# Reverse location analysis v002

User-directed extension: compare nonlinear additive splines and a shallow random forest with OLS. RMSE in physical-column units is the primary measure. All evaluation is in-sample, on existing full-data PCA exports. No manuscript edits.

Fit separately by source, raw/normalized shape, nominal unit size 1/5/10, and PC count 3/10: 72 fits. Equal unit weights. Predictors are only the first k PC scores; physical column is the target. No clipping, hyperparameter search, validation-based selection or p-values.

Models fixed before fitting:
- OLS with intercept.
- Additive cubic splines: 3 quantile knots per PC, no interactions, linear extrapolation, omit redundant bias basis; standardize the spline basis and fit Ridge with alpha = 0.01 × number of units. This gives a fixed penalty relative to mean squared loss across sample sizes. This is penalized additive regression, not a library GAM implementation.
- Random forest: 300 trees, maximum depth 4, minimum leaf size max(5, ceil(0.05 × number of units)), bootstrap enabled, all predictors available at each split, seed 0, two workers. Fixed constraints limit flexibility but do not make in-sample evaluation a generalization test.

Primary baseline is the constant mean-column predictor. Report RMSE, baseline RMSE, RMSE reduction 100(1 − RMSE/model baseline), R² and per-column RMSE. Retain MAE as a secondary exported diagnostic only. RMSE reduction is distinct from squared-error reduction (R² here).

Plot fitted column-mean profiles for all models and unit sizes; ten-line unit-level actual-versus-fitted plots; regional RMSE relative to its local constant-baseline RMSE. All are descriptive. A model's ability to fit these observed units is not evidence that it can locate unseen fragments. Compare OLS with v001 to ensure unchanged baseline calculations. Freeze code, inputs, settings, seeds, runtime, environment and outputs.
