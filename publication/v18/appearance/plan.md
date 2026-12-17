# Audit of existing image-appearance analyses (no new fitting)

**Question.** Does position improve held-out prediction beyond measured brightness, contrast and composite-strip indicators?

**Answer from existing work: not answered.**
- Only one analysis puts appearance into a held-out model: `followup_validation_20261008T062105Z`, Part 3.
- That analysis has one source (Wikimedia), one response (stroke width), one row per column, and one position form (a training-chosen step).
- There is no strip indicator in any model, and no appearance + linear or spline position model.
- The single available "position beyond appearance" comparison is mixed across folds and worse on average.

## 1. What exists

| Item | Detail |
|---|---|
| Code / tables | `followup_validation_…/code/p3_photography.py`; `photography/p3_width_prediction_folds.csv` (header `fold,model,n_held_out_columns,mse,step_at`), `p3_width_prediction_summary.csv`, `p3_column_appearance_and_profiles.csv`, `p3_correlations.csv`, `p3_strip_means.csv`, `p3_composite_strips.csv` |
| Source | Wikimedia composite colour photograph only. Zenodo has no appearance model. |
| Covariates in models | `photo_3` = `background_mean` (brightness), `contrast` (background_mean − ink_mean), `sharpness_proxy` (variance of the Laplacian). Measured per column on the whole crop with fixed masks; nothing fitted. |
| Covariates measured but never modelled | `ink_mean`, `background_sd`, `foreground_share`, `rejected_share`, **composite-strip indicator** (strips 1–22, 23–37, 38–54; assigned by a nearest-crop-height heuristic; the code has an unfinished `for … pass` loop) |
| Response | `width` = n_components-weighted column mean of `stroke_width_rel`. Raw and stroke-normalised shape scores appear **only in correlations**, never in held-out models. |
| Measurement level | Column (52 columns; 16 and 46 absent). No line-level appearance model. |
| Folds | Same six column blocks as stage 3: (1–9), (10–18), (19–27), (28–36), (37–45), (47–54). Held-out sizes 9, 8, 9, 9, 9, 8 columns. |
| Buffer | One column on each side excluded from training. |
| Weights | Unweighted OLS. MSE is an unweighted mean over held-out columns. The only weighting is in forming the column-mean response. |
| Training-only transformations | Standardisation of the three covariates uses training mean and SD. The step location is chosen by least squares on training columns (`pos[tr][3:-3] + 0.5`). No PCA and no residualisation. |
| Models | `constant`, `photo_3`, `position_linear`, `position_step`, `photo_3_plus_step` |
| Identical held-out observations | **Yes.** All models in a fold are scored on the same held-out columns (checked: `n_held_out_columns` constant within each fold). |
| Residualisation on appearance | **None anywhere.** The plan states: "Residuals are not called 'writing free of photography'." |

## 2. Findings already available

The ratios below were derived by arithmetic on the existing fold rows (`tables/appearance_audit_derived_ratios.csv`). The pooled ratio weights each fold by its number of held-out columns, because the exported MSE is a per-column mean.

| Comparison | Pooled ratio | Mean fold ratio | Folds improved | Fold ratios (1–9, 10–18, 19–27, 28–36, 37–45, 47–54) |
|---|---|---|---|---|
| Appearance-only vs constant | 0.423 | 0.364 | 6/6 | 0.21, 0.42, 0.24, 0.20, 0.40, 0.70 |
| Position linear vs constant | 0.294 | 0.344 | 6/6 | 0.55, 0.22, 0.42, 0.52, 0.26, 0.10 |
| Position step vs constant | 0.507 | 0.812 | 5/6 | 0.05, 0.17, 3.53, 0.52, 0.37, 0.23 |
| **Position (step) beyond appearance**: photo_3 + step vs photo_3 | 1.352 | 3.428 | 4/6 | 0.29, 0.50, **16.1**, 2.23, 0.96, 0.50 |
| Appearance beyond position (step): photo_3 + step vs step | 1.129 | 1.176 | 1/6 | 1.28, 1.21, 1.09, 0.87, 1.04, 1.56 |

Reading:
- Appearance alone and position alone (linear) each predict held-out column width much better than a constant, and to a similar degree.
- Adding a step to appearance helps in four folds but makes fold 19–27 far worse. There the training-chosen step lands at 17.5, inside the held-out block's neighbourhood. The pooled result is therefore worse than appearance alone.
- The report's own summary sentence is: "Photography and position carry overlapping information; neither is separable from the other with 52 columns" (`comparison_report.md` l.31).
- Correlations (all 52 columns, Pearson) are high: contrast vs width 0.735, background_mean vs width 0.696, contrast vs raw-shape score 0.864. For width, the correlations within strips 1 and 3 are near 0 (−0.06 to 0.13), and within the halves 1–25 and 30–54 they are 0.08–0.18. Within strip 2 (columns 23–37, n = 15), which spans the transition region, they remain high (0.69 background, 0.64 contrast). Most of the association therefore runs between strips and halves and through the middle strip, the same region that carries the positional signal.
- **Direction matters.** The row "appearance beyond position (step)" answers the reverse question and must not be cited as evidence that position adds beyond appearance.
- None of this identifies causes. Appearance and position are confounded along the scroll; a residualised analysis would also not be causal identification.

## 3. Exact remaining gap
1. No appearance + **linear** (or spline) position model. Only a step was added to appearance, and its training-chosen location is unstable (17.5–28.5).
2. No **composite-strip indicator** in any model, alone or with position.
3. Only **width**, only **Wikimedia**, only **column** level. There is no shape response (raw or stroke-normalised training-derived axis), no Zenodo, and no line-level analysis.
4. No component weighting, unlike stage 3, so the losses are not on the Fig 6 scale.

## 4. Minimal follow-up specification (proposed, NOT executed)

- **Aim.** Held-out test of whether position adds to appearance. The reverse direction is reported as secondary.
- **Data.** Wikimedia matched, 52 columns. Responses are the stage-3 responses at column level: width, and the raw and stroke-normalised training-derived axes, each recomputed within fold exactly as in stage 3 v001. Columns are weighted by component count (n_c).
- **Covariates.** A = {background_mean, contrast, sharpness_proxy} from the frozen `p3_column_appearance_and_profiles.csv`, plus strip indicators S (2 dummies) from the frozen `p3_composite_strips.csv`. No new image measurement.
- **Folds.** The six stage-3 column folds with a one-column buffer. Covariate standardisation and every response representation are fitted on training columns only.
- **Models (all weighted least squares by n_c, identical held-out columns).** M0 constant; M1 A; M2 A + S; M3 A + S + linear position; M4 A + S + natural cubic spline (4 df, training-tercile knots). Also P-only (linear) for reference.
- **Pre-stated comparison.**
  - Primary: M3 vs M2 and M4 vs M2. For each, report the six fold ratios, pooled R = Σ n_f·loss / Σ n_f·loss_M2 with n_f = held-out components, and folds improved.
  - Secondary (reverse direction): M3 vs P-only.
  - No step model, because of the unstable location.
  - No thresholds or success criteria.
- **Limits stated in advance.**
  - 52 columns and about 9 per fold. Appearance, strips and position are collinear (strips are contiguous position blocks), so M2 already contains a coarse position function. A null M3-vs-M2 result would not show that position is irrelevant.
  - Zenodo has no colour photograph; its BiNet images would need a separately specified appearance measure. Out of scope here.
- **Seeds.** None needed (no randomness).
- **Cost.** Seconds per response, except the per-fold stage-3 representation refit (reuse stage-3 v001 code).

Stopped here; not executed.
