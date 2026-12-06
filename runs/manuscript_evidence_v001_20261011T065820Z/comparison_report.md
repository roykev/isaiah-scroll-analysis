# Comparison report — manuscript evidence package v001 (post-review consolidation)

Package `manuscript_evidence_v001_20261011T065820Z`. Consolidates existing outputs; no new experiments. The only recomputation is the closed-form least-squares step fit of exploratory v004 S4 under the corrected step coordinate (§2). Every number is traced to a run/table/field in `manuscript_evidence.csv`. 31 internal consistency checks (`evidence/consistency_checks.json`) and 19 quoted-number checks (`evidence/evidence_number_checks.json`) pass. A first version of one quoted-number check was itself wrong; it was corrected, not the quote (`evidence/check_evidence_first_run_note.txt`).

## 1. Frozen inputs and what was unavailable

All inputs are listed with path, size and SHA-256 in `evidence/input_manifest_before.csv` and `_after.csv` (91 files, identical). A whole-tree snapshot of `runs/` (1,551 files) was taken at session start and compared after packaging (`evidence/runs_tree_integrity.txt`).

| Role | Run (under `runs/`) | Status |
|---|---|---|
| Training-only predictive results | `validation_stage3_v001_20261008T071144Z/shape_prediction/s3_fold_losses.csv`, `s3_summary.csv` | Latest verified. v003 §1/§9: "Unchanged: v001 predictive results". All 312 v003 midpoint losses equal v001. |
| Position-free clustering | `position_free_clustering_v001_20261008T185132Z` | Manifest verifies. |
| Descriptive PCA / trend | v002 `position_free_units_…061328Z`, v003 `…trend_…070505Z`, v004 `…local_trend_…075113Z`, v005 `…single_line_…092218Z`, v006 `…five_line_…092442Z` | v002–v004 manifests verify. **v005 and v006 have no manifest and no report**, and their console logs are empty. They are hashed here for the first time. |
| Corrected v004 step-coordinate results | — | **Not available anywhere on disk** (filesystem search of `/home/roy` and `/media/roy/hdd`). Not substituted. The correction was recomputed deterministically from frozen v002 scores, after the frozen v004 numbers were reproduced exactly (§2). |
| Fig 6 assets / code | — | **None exist.** No file or text mentions "Fig 6". The stage-3 v001 `fig1` has no archived generating script. Fig 6 was drawn new from `s3_fold_losses.csv` (`code/consolidate.py`). |

## 2. Step-coordinate correction (exploratory v004 S4 only)

**Convention.** A unit in physical column c occupies [c, c+1). Unit position x = c + (first_line − 1)/lines_in_column, as in v004.

**Defect.** In v004 (`code/pf_local_trend.py`, `rss_step`), step candidates were `(c_i + c_{i+1})/2` with `x >= b`, i.e. c + 0.5 for adjacent columns. Each such candidate splits physical column c. All four frozen cuts (20.5, 19.5, 26.5, 26.5) split a column: the last 10-line unit (lines 21–) fell on the "after" side. The v004 report's wording "after 20 / 19 / 26" is therefore inaccurate.

**Correction.** Candidates are the 51 boundaries between consecutive present physical columns. Assignment is `physical_column >= right_column`, and both neighbouring columns are exported. The boundaries 15|17 and 45|47 are flagged `spans_unobserved_column` = 16 / 46. A cut there means "somewhere in unobserved material", never a location inside column 16 or 46.

**Verification.** On the frozen v002 scores, the axis, `rss_constant`, `rss_linear`, `rss_step` and `step_cut` reproduce v004 to ≤ 1e-16 relative in all four cases. The correction is asserted never to split a column. Tables: `tables/v004_S4_step_corrected.csv` and `tables/v004_S4_step_rss_profile_corrected.csv` (RSS for every candidate).

**Updated comparison table.** All values are **in-sample, full-data RSS ratios** (descriptive). They are not held-out losses.

| Source · family (axis) | v004 cut (splits column) | Corrected boundary | Step / const | Linear / const | Ramp / const (v004) | Ramp / corrected step | Next-best boundary (RSS ÷ best) | Ramp width, 95 % bootstrap (v004, conditional) |
|---|---|---|---|---|---|---|---|---|
| Wikimedia raw (PC1) | 20.5 | **19 \| 20** | 0.636 | 0.745 | 0.592 | 0.932 | 25 \| 26 (1.017) | 8.5–32 |
| Wikimedia stroke-norm (PC2) | 19.5 | **19 \| 20** | 0.738 | 0.921 | 0.742 | **1.005** | 18 \| 19 (1.043) | 1–14 |
| Zenodo raw (PC2) | 26.5 | **26 \| 27** | 0.626 | 0.746 | 0.617 | 0.985 | 27 \| 28 (1.011) | 1–13.5 |
| Zenodo stroke-norm (PC2) | 26.5 | **26 \| 27** | 0.613 | 0.735 | 0.586 | 0.956 | 28 \| 29 (1.034) | 1–22.5 |

Reading:
- After correction the best single boundary is **19|20 in both Wikimedia families and 26|27 in both Zenodo families**. In Wikimedia raw this moves the boundary by one column relative to the reported "after 20".
- The location is weakly determined. A second boundary is within 1–4 % of the best RSS in every case. For Wikimedia raw that boundary is 25|26, six columns away. A single "best" boundary should not be read as a localisation.
- Wikimedia stroke-norm: the frozen ramp now fits *worse* in-sample than the corrected step (ratio 1.005). This happens because the v004 ramp grid (0.5-column steps, minimum width 1) does not contain a pure step at an integer column boundary, so the two families are not nested. The "ramp improves on step by 0.4–7 %" statement in v004 is superseded. With the corrected step the ramp/step ratios are 0.93–1.005.
- The ramp breakpoints, widths and bootstrap intervals are reused unchanged from v004 (no bootstrap was rerun). They are **conditional summaries of the ramp-only fit**: they describe where the best ramp sits under within-column resampling. They are not a test, and they do not reject a discrete-step null. A lower width bound of 8.5 (Wikimedia raw) does not show the transition is gradual.
- In-sample RSS (this table) and held-out predictive loss (§3) answer different questions. They are reported separately and must not be combined into one ranking.
- **Scope.** The correction applies only to exploratory v004 S4. The stage-3 predictive pipeline places steps at midpoints between consecutive *training lines*. That is a different, line-level convention, already checked by v003's cut-interval sensitivity (intervals one training line wide, 0.03 columns). It was not changed.

## 3. Fig 6 — held-out predictive comparison (from existing stage-3 v001 outputs)

**Loss convention.** Confirmed before weighting, from the data dictionary: `weighted_held_out_loss` is a component-weighted *mean* over held-out lines of the squared error summed over target dimensions. Within each source × feature × target × fold, all models share `held_out_lines`, `held_out_components` and `target_dimension` (156 cells checked). Fold ratio r_f = loss_model / loss_constant. The pooled ratio is R = Σ n_f·loss_model,f / Σ n_f·loss_constant,f with n_f = `held_out_components`, which equals the ratio of total weighted squared error. R reproduces `s3_summary.pooled_ratio` to 1e-15 for all 104 rows.

**Design (unchanged from stage 3).**
- Six spatial folds of physical columns: 1–9, 10–18, 19–27, 28–36, 37–45, 47–54, with a one-column buffer excluded from training on each side.
- Every representation is fitted on training folds only: letter types, residual PCA, whitening, standardisation, the training cut and the projected axis.
- Fits are weighted least squares, with each line weighted by its component count.
- Spline = natural cubic, 4 df, knots at training terciles.

Fig 6 data: `tables/fig6_data.csv`. Figure: `figures/fig6_predictive_ratios.{png,svg,pdf}`.

| Source | Response | Step | Linear | Spline |
|---|---|---|---|---|
| Wikimedia | Stroke width (scalar) | 22.8 % · 6/6 | 22.4 % · 6/6 | 19.9 % · 5/6 |
| Wikimedia | Raw-shape training-derived axis | 9.4 % · 4/6 | 4.2 % · 5/6 | 15.5 % · 5/6 |
| Wikimedia | Stroke-norm training-derived axis | 10.7 % · 3/6 | 1.0 % · 5/6 | 11.3 % · 3/6 |
| Zenodo | Stroke width (scalar) | 31.3 % · 6/6 | 21.8 % · 6/6 | 29.2 % · 6/6 |
| Zenodo | Raw-shape training-derived axis | 30.5 % · 6/6 | 15.1 % · 4/6 | 24.4 % · 6/6 |
| Zenodo | Stroke-norm training-derived axis | 23.3 % · 6/6 | 14.5 % · 5/6 | 16.9 % · 5/6 |

Entries are 100·(1 − R) · folds with r_f < 1. No negative pooled percentage occurs in these 18 cells. Individual folds above 1 are shown in the figure: the largest is Wikimedia raw-axis linear in fold 47–54, at 2.60.

Reading:
- Width gains are fold-stable in both sources.
- On the training-derived shape axes, Zenodo gains are stable across folds (step 6/6). Wikimedia gains are smaller and fold-unstable: one or two folds are worse than the constant model, and the mean fold ratio exceeds 1 for linear (1.06 raw, 1.10 stroke-norm).
- Pooled R and the mean fold ratio differ markedly for Wikimedia. The figure and caption use pooled R.
- The folds share training material and are not independent replicates.
- Step, linear and spline are not nested, and their differences are small relative to fold spread. **These comparisons do not establish transition form** (step versus gradual).
- The training-derived axis was added in the follow-up run, after an earlier exploratory result had been seen. It is not a prospectively primary target.

## 4. Supplementary predictive tables

`tables/supp_predictive_all_targets.csv` covers all sources × features × targets (full vector, projected axis, PCA-1/3/5/10) × models (linear, spline, step, linear+step). Each row gives the six fold ratios, pooled R, mean fold ratio and folds improved. Rows are labelled by role; no target is labelled primary.
- Full-vector shape: pooled R is 0.990–1.024 in both sources.
- PCA targets, step model: Zenodo raw shape 0.905 / 0.879 / 0.921 / 0.953 (PCA-1/3/5/10); Wikimedia raw shape 0.831 / 0.975 / 0.981 / 0.987.
- The gain therefore concentrates in a narrow, training-derived direction and is diluted in the full vector.

## 5. Unresolved validation (documented, not resolved)

**Sheet maps.**
- Files (copied in `inputs_copied/sheet_maps/`):
  - `wikimedia_matched_…/results/sheet_map_used.csv` (sha256 c0c82dcf…)
  - `zenodo_isaiah_…/results/sheet_map_used.csv` (9e3a1184…)
  - `required_validation_…/sheets/sheet_map_status.csv` (49a0e58a…)
- Origin: `scroll.py` `SHEET_FIRST_COLUMNS = (1, 4, 8, 12, 16, 20, 23, 26, 28, 31, 34, 37, 40, 44, 47, 50, 53)`. The Hebrew code comment translates as: first column of each leather sheet, from seams visible in the image, to be checked against the literature.
- All 54 rows have `verification_status = unverified` and `page_table_image_reference = none`.
- No authoritative column-by-sheet source is documented. This uncertainty is retained: sheet-block nulls rely on an unverified map.

**Reference segmentation.**
- None exists. `segmentation_audit/annotation_template.csv` has 58 rows, all `unreviewed`.
- `review_provenance.md`: "Reference annotations: none. The author decided on 6 October 2026 not to annotate."
- Segmentation accuracy is unmeasured (A3/A4 blocked).

**Acquisition independence.**
- Not documented. `comparison_20261005T144748Z/comparison_report.md` l.87: "Whether the two sources derive from independent photographs is not documented."
- The Zenodo images are BiNet outputs from Brill grayscale photographs. The Wikimedia JPEG has no recorded photographer or download date.
- `validation_stage3_v003…/comparison_report.md` l.127 says "Two independent photographs". That wording is unsupported and should not be carried into the manuscript.
- No external generalisation is claimed: one manuscript, and a method developed on it.

## 6. Discrepancies found in existing outputs (reported; frozen runs not edited)

1. v004 report "step cut after 20 / 19 / 26": the cuts were mid-column (§2).
2. v004 "ramp improves on the step by 0.4–7 %": superseded by §2. With the corrected step this is −0.5 % to 7 %.
3. stage-3 v003 report l.127 "Two independent photographs": unsupported (§5).
4. Clustering v001 report:
   - Best-matching Jaccard maximum is 0.5398, quoted as 0.53.
   - Wikimedia stroke-norm pc5 / pc10 silhouette seed means (0.155 / 0.092) fall just outside the quoted ranges.
5. Sensitivity (follow-up p2), patch-24 failure:
   - Recorded only in report text. `p2_configurations.csv` has `status = ok` on every patch_24 row.
   - "Patch 24" is the outer patch size (inner = patch − 8 = 16 px). The baseline is patch 32 with inner 24 px, so "24-pixel" is ambiguous and should be written "patch size 24 (inner 16 px)".
   - The stated cause ("too few pixels for the skeleton redraw") is not backed by any output.
   - The Wikimedia width cut under patch 24 (28:9) is omitted from the report's exceptions list.
   - The configuration counts are 15 (Wikimedia) and 12 (Zenodo), not 14 × 2.
6. v003 trend segment table: no exported code or table produces it. A reconstruction from column means gives similar but not identical values.
7. Stage-3 v001 report "full vector (71 d)" for Wikimedia raw: the CSV has 72 dimensions in fold 1–9 and 71 elsewhere (per-fold PCA at 80 %).
