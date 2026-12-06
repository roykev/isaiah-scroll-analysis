# Reconciliation of existing analyses (before any new computation)

## Frozen inputs
- Wikimedia matched: `runs/wikimedia_matched_20261005T150210Z/results/` (line_features.csv, component_features.csv.gz, cut_summary.csv); measurements cached in `runs/isaiah_run_20261005T112916Z/results/cache/letters_c12.npz` (signature-verified; component_id = row index within the cache restricted to the 52 shared columns).
- Zenodo cleaned: `runs/zenodo_isaiah_20261005T142538Z/results/` (line_features.csv, component_features.csv.gz, component_shape_vectors_binet_cleaned.npz). No raw HOG was exported (caches disabled in that run), so training-only representation learning for Zenodo requires re-extracting the deterministic measurements from the archived PBM images with the frozen configuration and verifying them component by component against the frozen table.
- Layout: `runs/layout_features_20261008T063718Z/tables/` (adjacent_line_pairs.csv, column_summaries.csv, lines.csv).

## Existing evaluation design (corrected B4 and followup p1)
- Spatial folds: held-out column blocks 1–9, 10–18, 19–27, 28–36, 37–45, 47–54; one physical column on each side of the block excluded from training (buffer). Columns 16 and 46 absent in the 52-column runs; physical numbers kept.
- Prediction target: line level. Each line's response is the component-count-weighted mean of its components' vectors. Loss per line = squared error summed over dimensions; fold loss = component-weighted mean over held-out lines. Reported: fold losses, ratios to the constant model, mean of fold ratios. Pooled ratio (sum of weighted losses over folds divided by the same for the constant) was not reported before and is added here.
- Representation fitting scope: Wikimedia: letter types (MiniBatchKMeans, 30 types, seed 0), residual PCA with whitening (80% variance), stroke-width standardisation, all on training components only. Zenodo shape: global (fitted on all columns in the frozen run) — leakage of held-out components into types and PCA; Zenodo width: training-only.
- PCA order: the representation is residual (component minus its type centre) → PCA → whitening. The follow-up's low-dimensional targets are a second, unwhitened PCA fitted on the training line means of that whitened representation; k = 1, 3, 5, 10; the projected-axis target is the unit between-part mean difference from the training cut (archived statistic and margin) applied to training line means. Both are kept unchanged here for comparability.
- Positional models: constant; linear; natural cubic spline, 4 df (boundary knots at the training range, interior knots at training terciles); step (location chosen on training by weighted RSS over candidate cuts with the archived margin); linear plus step. The step location is chosen on the full-vector training target and reused for the projected and PCA targets (as in the follow-up).
- Known leakage: Zenodo shape rows of B4 and followup p1 (global representation). Nothing else.

## Reproduction
Section 3 code first re-runs the follow-up p1 for Wikimedia and checks equality with `followup_validation_20261008T062105Z/shape_prediction/p1_fold_losses.csv` (which itself reproduced the corrected B4 full-vector rows exactly) before extending to a training-only Zenodo representation.
