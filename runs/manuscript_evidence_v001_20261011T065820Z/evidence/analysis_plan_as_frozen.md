# Analysis plan — manuscript evidence package v001 (POST-REVIEW CONSOLIDATION)

Written and hashed before any code in this package was executed (2026-10-11, UTC). This is a **post-review consolidation of existing outputs**, not a prospective analysis: every source run was inspected before this plan was written, and several results it consolidates were already known to the author. Nothing here is a confirmatory test. No statistical value, boundary or preferred model is a success target.

Scope limits (binding): no manuscript edits; no retuning; no new features, clustering, simulations, permutations or bootstraps; no new predictive fitting. The only recomputation is the deterministic, closed-form least-squares step fit of exploratory v004 S4 under the corrected step-coordinate convention (section 2), from frozen unit scores.

## 1. Inputs (frozen; hashed before and after in `evidence/input_manifest_*.csv`)
| Role | Path (relative to `runs/`) |
|---|---|
| Training-only predictive results (latest verified) | `validation_stage3_v001_20261008T071144Z/shape_prediction/s3_fold_losses.csv`, `s3_summary.csv`; verification statement in `validation_stage3_v003_20261008T090806Z/comparison_report.md` (§1, §9) and `cut_interval/*.csv` |
| Position-free clustering | `position_free_clustering_v001_20261008T185132Z/` (tables, report) |
| Descriptive PCA / trend runs | `position_free_units_v002_…`, `position_free_trend_v003_…`, `position_free_local_trend_v004_…`, `position_free_trend_single_line_v005_…`, `position_free_trend_five_line_v006_…` |
| Frozen unit scores for the step correction | `position_free_units_v002_20261009T061328Z/tables/unit_scores.csv` |
| Frozen v004 S4 results | `position_free_local_trend_v004_20261009T075113Z/tables/transition_fits.csv` |
| Sheet maps | `wikimedia_matched_20261005T150210Z/results/sheet_map_used.csv`, `zenodo_isaiah_20261005T142538Z/results/sheet_map_used.csv`, `required_validation_20261006T204044Z/sheets/sheet_map_status.csv` |
| Appearance analysis | `followup_validation_20261008T062105Z/photography/p3_*.csv`, `code/p3_photography.py` |
| Sensitivity | `followup_validation_20261008T062105Z/sensitivity/p2_*.csv` |
| Segmentation audit | `required_validation_20261006T204044Z/segmentation_audit/` (non-private files) |

Known absences at plan time (reported, not substituted): (a) no "supplied corrected v004 step-coordinate results" exist anywhere on disk; (b) no existing Fig 6 assets or Fig 6 figure code exist (no file or text references "Fig 6"; the stage-3 v001 fig1 has no archived generating script). An entire run-tree SHA-256 snapshot (1,551 files) was taken at session start, before this plan.

## 2. Step-coordinate correction (exploratory v004 S4 only)
Convention: a unit in physical column c occupies [c, c+1); unit position x = c + (first_line − 1)/lines_in_column (as frozen in v004).
Defect in v004: step candidates were `(c_i + c_{i+1})/2` with assignment `x >= b`. For adjacent columns this is c + 0.5, which splits physical column c. (At the gaps 15|17 and 45|47 the midpoint is 16 / 46 and happens not to split a column.)
Correction: candidates are the 51 boundaries between consecutive *present* physical columns; assignment `physical_column >= right_column`; both `left_column` and `right_column` exported. Boundaries 15|17 and 45|47 are labelled `spans_unobserved_column` = 16 / 46; no localisation within column 16 or 46 is claimed.
Procedure (window = 10-line units, v004 axes):
1. Rebuild the v004 series from frozen v002 scores; re-select the axis by max |Spearman| (no permutations); assert axis equals the frozen axis.
2. Reproduce frozen `rss_constant`, `rss_linear`, `rss_step`, `step_cut` with the original midpoint rule; tolerance 1e-9 relative. If reproduction fails, stop the correction and report.
3. Corrected step fit over all candidates; export RSS profile by candidate, best boundary, RSS ratios.
4. Ramp fit, ramp breakpoints and ramp bootstrap intervals are **reused** from frozen v004 (not recomputed; no bootstrap is rerun). `ramp_vs_step` is recomputed against the corrected step RSS. Bootstrap intervals are reported as conditional summaries of the ramp-only fit; they are not a test of, and do not reject, a discrete-step null.
5. All RSS here are in-sample (full-data, descriptive); they are tabulated separately from held-out predictive losses (stage 3).
This correction is not propagated to the stage-3 predictive pipeline, whose step locations are line-level midpoints between training lines (separate convention; checked by v003 cut-interval sensitivity).

## 3. Fig 6 (plotting of existing predictive outputs only)
Source: `s3_fold_losses.csv`. Responses: `stroke_width/full_vector` (scalar), `shape_raw/projected_axis`, `shape_stroke_normalized/projected_axis`. Models: step, linear, smooth (= natural cubic spline, 4 df) versus constant; both sources.
Loss convention check (before weighting): confirm the data dictionary definition (component-weighted mean over held-out lines) and that within each (source, feature, target, fold) all models share `held_out_lines`, `held_out_components`, `target_dimension`. Then fold ratio r_f = loss_model_f / loss_constant_f and pooled R = Σ n_f·loss_model_f / Σ n_f·loss_constant_f with n_f = `held_out_components` (because the exported loss is a component-weighted mean, this is the ratio of total weighted squared error). Recomputed R must match `s3_summary.pooled_ratio` to 1e-12.
Display: horizontal axis "Held-out loss / constant-model loss — Lower is better", reference at R = 1, all six fold ratios plus pooled R per model, identical x-scale in every panel (log scale so ratios above and below 1 are symmetric and the largest fold is retained), side label `100·(1−R)% · k/6` with k = folds with r_f < 1; negative percentages shown with a minus sign. PNG, SVG, PDF.
Supplementary tables: full-vector, PCA-1/3/5/10 and projected-axis targets, all five models, fold ratios and pooled R. No target is labelled prospectively primary; the projected axis was added after an earlier exploratory result (follow-up run) and is labelled as such.

## 4. Evidence table, appearance audit, validation status
Compiled from existing tables and reports by reading; every number quoted is traced to a run/table/field. For the appearance audit, the only computation is arithmetic on existing fold rows (`p3_width_prediction_folds.csv`): per-fold `photo_3_plus_step` vs `photo_3` comparison, and a check that all models in a fold share the held-out columns. If the "position beyond appearance" comparison is absent or incomplete, a minimal follow-up specification is written and **not executed**.

## 5. Consistency checks (logged in `evidence/consistency_checks.json`)
Input hashes unchanged after execution; frozen v004 values reproduced; corrected candidates never split a column (assert every unit's side is determined by its physical column); pooled R reproduces `s3_summary`; fold sets complete (6/6) and denominators identical across models; evidence CSV numbers spot-checked against source tables by code.

## 6. Timing
Execution wrapped by `/usr/bin/time -v` (wall, user+sys CPU, max RSS) plus in-script `time.perf_counter`/`time.process_time` per stage; threads pinned (`OMP/OPENBLAS/MKL_NUM_THREADS=1`). Timed: the consolidation script only (input hashing, step correction, Fig 6 tables and figure, checks). Not timed: the manual reading and writing of reports. No random numbers are drawn; no seed is needed (stated explicitly).

## Deviations
(appended after execution)
