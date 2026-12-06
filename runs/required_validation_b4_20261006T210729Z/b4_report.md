# B4 corrected: held-out model comparison

Run `required_validation_b4_20261006T210729Z`, 7 October 2026 (clock in the folder name is UTC of 6 October). Corrections frozen in `b4_corrections_frozen.md` before the rerun; B2, B3 and all earlier runs untouched. Code in `code/b4_model_comparison.py`; the original is kept as `code/b4_model_comparison_original.py`. Runtime 30 s.

## What changed and what it did

| Correction | Effect on results |
|---|---|
| Natural cubic spline (4 df, boundary knots at the training range, two interior knots at the training terciles, linear beyond the boundaries; verified on synthetic inputs: exact for linear functions, zero second derivative outside the boundary knots, continuous second derivative at the interior knots) | Only the `smooth` model changed (36 of 36 smooth rows; 0 of 144 other rows). Its mean held-out loss fell from 3.20 to 2.76 (Wikimedia raw shape), 1.60 to 1.41 (stroke-normalized), 0.087 to 0.054 (width), and from 0.39 to 0.066 for Zenodo width. The end-fold failure (fold 47–54: +2.94 against the constant) became +0.26: the earlier result was extrapolation of the cubic basis, not evidence against smooth drift. |
| Cut intervals exported | In no fold does the training-chosen step fall across held-out or missing material: every interval lies between two consecutive lines of one training column (width 0.03 columns). The loss varies by at most 0.0007 across the interval. The midpoint convention is therefore immaterial here. |
| Cache identity | Every cached HOG row used was matched to the exported component identity under the matched run's numbering (row index within the cache restricted to the 52 columns), with x, y, w, h, area, line (1-based in the export), column and both stroke measures compared one by one, in order. |
| Leakage labels | Zenodo shape: `global_representation_leakage`; Zenodo width: `training_only`; Wikimedia: `training_only` for all features. The original row-level label for Zenodo width was already "standardised on training components", but the source was named `zenodo_cleaned_fixed_representation` and the validation report described all Zenodo B4 rows as fixed-representation, which was wrong for width. |
| Exports | `b4_observed_predicted.npz` (observed and predicted vectors per held-out line, fold and model), `b4_coefficients.npz`, `b4_parameters.csv` (knots, coefficient shapes, representation dimension), `b4_fold_losses.csv` (training range, interval end points, interval loss range), `b4_line_losses.csv.gz`. |

## Corrected results (mean weighted held-out loss; relative difference to the constant model; folds better than constant, of 6)

| Source, feature | Constant | Linear | Smooth (NCS) | Step | Linear + step |
|---|---|---|---|---|---|
| Wikimedia, raw shape | 2.693 | 2.704 (+0.4%, 4) | 2.764 (+2.6%, 3) | 2.687 (−0.3%, 4) | 2.724 (+1.1%, 4) |
| Wikimedia, stroke-normalized | 1.388 | 1.391 (+0.2%, 4) | 1.414 (+1.9%, 2) | 1.382 (−0.4%, 3) | 1.405 (+1.3%, 2) |
| Wikimedia, stroke width | 0.0671 | 0.0518 (−23%, 6) | 0.0537 (−20%, 5) | 0.0515 (−23%, 6) | 0.0542 (−19%, 5) |
| Zenodo, raw shape (global representation) | 3.056 | 3.056 (0%, 4) | 3.114 (+1.9%, 3) | 3.032 (−0.8%, 6) | 3.066 (+0.3%, 3) |
| Zenodo, stroke-normalized (global representation) | 1.455 | 1.454 (−0.1%, 5) | 1.478 (+1.6%, 2) | 1.444 (−0.8%, 5) | 1.467 (+0.8%, 3) |
| Zenodo, stroke width (training-only) | 0.0928 | 0.0726 (−22%, 6) | 0.0655 (−29%, 6) | 0.0636 (−31%, 6) | 0.0649 (−30%, 6) |

Training-chosen step locations (midpoints): Wikimedia width 29.0 in four folds, 26.7 in two; Wikimedia raw shape 26.0–26.8 in four folds, 18.0 and 29.0 in one each; Zenodo width and raw shape 29.5–29.6 in five folds, 26.8 in one (the fold that holds out columns 28–36).

## Interpretation (updated)

- **Stroke width:** every non-constant model beats the constant in all or nearly all folds, by 20–31%. Linear drift, a natural spline and a single step fit held-out material about equally; the step is marginally best in both sources but the margins (1–3 points of loss) are within fold-to-fold variation. The data show spatial structure in width and do not decide its form.
- **Shape features:** all five models are within 3% of each other. The step is marginally best (better than the constant in 3–6 of 6 folds) and the spline marginally worst, but no difference exceeds the spread across folds. Held-out fit does not separate a step from drift, nor either from a constant mean, for the shape features.
- The step's advantage in the Zenodo shape rows (6 of 6 folds for raw shape) is obtained with a representation that saw the held-out components and is labelled accordingly; it is supplementary.
- The smooth model's earlier large losses were an artefact of the truncated-power basis and are withdrawn.
- These are model-comparison results on one evaluation geometry (six contiguous blocks, one-column buffer); they are not calibrated tests and carry no significance claim.

## Files
`b4_fold_losses.csv`, `b4_summary.csv`, `b4_old_vs_corrected_fold_losses.csv`, `b4_line_losses.csv.gz`, `b4_parameters.csv`, `b4_coefficients.npz`, `b4_observed_predicted.npz`, `b4_spline_verification.json`, `b4_input_identity_checks.json`; `evidence/` (hashes before the run, console log, GNU time, timing).
