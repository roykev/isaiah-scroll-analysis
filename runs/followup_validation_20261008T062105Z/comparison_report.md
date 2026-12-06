# Follow-up validation: shape prediction, parameter sensitivity, composite strips and photography

Run `followup_validation_20261008T062105Z`, 8 October 2026. Exploratory analyses planned after the corrected B4 result was seen (`analysis_plan.md`). Frozen inputs unchanged (`evidence/integrity_*.txt`). No model, configuration or feature was selected as a winner.

## 1. Shape-prediction metric (`shape_prediction/`)
The corrected B4 was reproduced exactly (180 of 180 rows). Two training-only targets were added: the projection on the between-part axis estimated from training folds (cut and axis frozen before projection) and the first 1/3/5/10 unwhitened PCA components of the training line means (evaluated after the representation's whitening). Ratios are held-out loss over the constant model's loss, per fold.

| Target, Wikimedia matched (training-only representation) | step, mean ratio (range over folds) | smooth | linear |
|---|---|---|---|
| raw shape, full vector (71 dims) | 1.00 (0.98–1.02) | 1.03 | 1.00 |
| raw shape, projected axis | 0.96 (0.56–1.87) | 0.89 (0.63–1.44) | 1.06 |
| raw shape, PCA-1 | 0.89 (0.52–1.50) | 0.93 | 1.03 |
| raw shape, PCA-3 / 5 / 10 | 0.99 / 0.99 / 0.99 | 1.13 / 1.17 / 1.09 | 1.04 / 1.03 / 1.02 |
| stroke-normalized, projected axis | 0.94 (0.68–1.32) | 0.92 | 1.10 |

Zenodo cleaned (frozen representation, leakage): projected axis step 0.73 (0.64–0.80, all six folds), smooth 0.75; PCA-3 step 0.90 (6 of 6 folds).

Reading: the full-vector loss does dilute a signal that lives in a narrow direction. On the training-estimated axis or the first component the step and smooth models gain 5–12% on average in the Wikimedia data, but the gain is unstable across folds (ratios from 0.5 to 1.9), so it is a weak and fold-dependent signal, not a hidden strong one. In the Zenodo data the gain is larger and consistent, but that representation saw the held-out components. These are planned follow-ups to an exploratory result and do not change its status.

## 2. Parameter sensitivity (`sensitivity/`, 14 configurations × 2 sources, all refitted, no cache)
- **Broad structure is stable.** Per-column profiles correlate at 0.96–1.00 with the baseline for letter-type count, minimum area and seed changes, 0.91–0.98 for patch 40 and threshold changes, and cross-source profile correlations stay at 0.74–0.90 (baseline 0.83–0.86).
- **Cut locations.** Zenodo: column 29 in every configuration for width and raw shape (line 14–29); stroke-normalized moves between 28:22 and 29:17. Wikimedia: raw shape 25:32–27:2; width stays at 29:1–29:3 except with minimum area 40 (26:23) and threshold 15 (28:10), where the scan maximum also rises.
- **Seed variance is comparable to parameter variance** for raw shape in Wikimedia (seeds move the cut between 25:32 and 26:27; profile correlation 0.993–0.995).
- **One failure:** patch 24 breaks the stroke-normalized feature (22–23 dims; Zenodo cut jumps to column 8, profile correlation with baseline 0.47, cross-source 0.54). Patch 24 leaves too few pixels for the skeleton redraw. Reported, not excluded.
- The source difference in cut location (Wikimedia 25–27 against Zenodo 29 for the shape features) persists in every configuration.

## 3. Composite strips and photographic appearance (`photography/`, Wikimedia)
- Strips map to columns 1–22, 23–37 and 38–54 (frozen crop geometry). These are composite-image boundaries; whether they coincide with separate photographs is unknown, and neither is a parchment seam.
- Mean background grey level rises strip by strip (191, 202, 209) and so does contrast (74, 93, 99); the sharpness proxy rises only in strip 3.
- Over all 52 columns, background brightness and contrast correlate with width at 0.70 and 0.73 and with the raw-shape score at 0.77 and 0.86. Within the outer regions the correlations are small (width: 0.08 and 0.15 with brightness; 0.12 and 0.18 with contrast); within strip 2 (columns 23–37, which contains the cut region) they are 0.69 and 0.64 for width and 0.81 and 0.77 for raw shape.
- Held-out width prediction (unit = column, six spatial folds): three photographic predictors reduce the mean squared error to 0.36 of the constant model; position alone (linear) to 0.34; a training-chosen step to 0.81; photo plus step 0.89. Photography and position carry overlapping information; neither is separable from the other with 52 columns.

Reading: appearance covaries with the broad width and shape pattern and with the composite strips, mostly through the between-part difference and within strip 2. This does not identify a cause: brighter, higher-contrast parchment in the second part may be photography, preservation or ink, and removing it would also remove real positional variation. The earlier statement that the strip boundaries show no local peak in the scan still holds; the strips do, however, differ in appearance.

## 4. What strengthened, weakened, remains open
- **Strengthened:** the broad two-part structure and its cross-source agreement survive all 14 parameter variants and three seeds; the source difference in cut location is not a parameter artefact.
- **Weakened or changed:** the full-vector shape loss understates a narrow-direction signal, but that signal is fold-unstable in the Wikimedia data; the width pattern is as well predicted by photographic appearance as by position; the stroke-normalized feature is fragile at small patch sizes.
- **Open:** step versus drift (unchanged; see `next_calibration_plan.md`); whether appearance differences are photographic or physical; the Zenodo shape results remain conditional on a leaky representation.
- **Implications for the manuscript (proposals only):** state that the shape signal is concentrated in a narrow direction and fold-dependent; report the photographic covariation alongside the width results; present the sensitivity table; keep the cause open.

Figures: `figures/fig1_shape_prediction_by_target.png`, `fig2_profile_stability_vs_parameters.png`, `fig3_strips_appearance_width.png`.
