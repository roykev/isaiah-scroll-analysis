# Data dictionary (tables in the review package)
- `shape_prediction/s3_fold_losses.csv`: one row per source, feature, fold, target, model. `weighted_held_out_loss` = component-weighted mean over held-out lines of the squared error summed over target dimensions; `held_out_lines`, `held_out_components` are the fold denominators; `target_dimension`; `representation` = training_only.
- `shape_prediction/s3_summary.csv`: per source/feature/target/model: `mean_fold_ratio` (mean over folds of loss/constant loss), `pooled_ratio` (component-weighted sums over folds), min/max fold ratio, folds better/worse, `fold_ratios`.
- `shape_prediction/s3_zenodo_global_vs_training_only.csv`: Zenodo mean fold ratios under the earlier global representation and the training-only one.
- `shape_prediction/s3_checks.json`: reproduction of the follow-up Wikimedia results; Zenodo re-extraction identity check.
- `spacing/s4a_fold_losses.csv`, `s4a_summary.csv`: spacing (column median of separation/height) as target; unit = column; `loss` = mean squared error over held-out columns.
- `spacing/s4b_fold_losses.csv`, `s4b_summary.csv`: column-level targets (width; training-axis scores) with/without the held-out column's measured spacing; `paired_*` ratios compare with-spacing to the corresponding positional model.
- `spacing/s4_column_targets_per_fold.csv`: per fold and role (training/held_out) the column-level targets used in 4B.
- `calibration/s5_scenarios.csv`: scenario grid. `calibration/s5_nuisance_estimates.json`, `s5_dependence_diagnostics.csv`: estimated dependence (raw, linear-detrended, spline-detrended). `s5_observed_scale_context.json`: observed separations in residual-SD units (context only).
- `calibration/s5_calibration_summary.csv`: per feature and scenario: rejection rates at 0.05 and 0.01 with Clopper-Pearson 95% intervals, cut-location quantiles, share within one column of a planted step, step-vs-spline RSS ratio quantiles, claim evaluated.
- `calibration/s5_step_vs_spline_separation.csv`: descriptive separation of the step/spline statistic between drift and step scenarios.
- `calibration/s5_replicates.csv` (full archive only; 54,000 rows): replicate-level results.
All ratios are unrounded in the CSVs.
