# Validation stage 3 v003: corrected calibration and cut-interval sensitivity

Run `validation_stage3_v003_20261008T090806Z`; parents v001 (`validation_stage3_v001_20261008T071144Z`) and v002 (`validation_stage3_v002_20261008T080424Z`), both unchanged (`evidence/integrity_before.txt`, `integrity_after.txt`). Plan frozen before execution (`analysis_plan.md`). No manuscript was edited. No new feature family. Nothing was tuned for significance or agreement. Tables: `calibration/`, `cut_interval/`; schema in `tables_data_dictionary.md`; figure `figures/fig_calibration_v003.png`.

Everything in section 2 is simulation conditional on the fixed matched-Wikimedia representation (52 columns, letter model, residual PCA, line units and column margins all held fixed); only line-level noise, column offsets and the mean pattern are generated. "Observed" values quoted for context come from the frozen parent runs.

## 1. Which previous statements were inaccurate?

Numerical or definitional errors (v001 `comparison_report.md`, section 3, and `analysis_plan.md`):

1. **"Under independence and under the estimated dependence the test holds its level."** v001's D1 setting had column offsets with the estimated (spline-detrended) covariance but **no serial correlation** (rho_c = 0, rho_l = 0; `config.json` of v001). It was therefore an independent-offsets setting, not an "estimated dependence" setting. The sentence was correct for what was simulated and wrong as a description of what was simulated. The corrected D1 is now named `independent_offsets_estimated_cov`; serial dependence is simulated separately (D2lin, D2spl). Under the serial settings the level is **not** held for the shape features (section 2).
2. **"Lag-1 column correlation … 0.73 / 0.09 / −0.13 (width), 0.34 / 0.25 / 0.13 (raw shape)."** For the multi-dimensional shape features the v001 quantity was the correlation *across feature dimensions* between adjacent column-offset vectors (a profile-similarity diagnostic), not a serial autocorrelation. The corrected pooled per-dimension lag-1 autocorrelation over the 49 physically adjacent pairs is 0.26 / 0.19 / 0.09 (raw shape, none / linear / spline detrending) and 0.22 / 0.17 / 0.08 (stroke-normalized); the width values (one dimension) were already per-dimension and are unchanged (0.74 / 0.09 / −0.13). Per-dimension spread is wide (raw shape, linear detrending: IQR 0.07–0.33). Line-level lag-1 within columns: 0.18 (width), −0.006 (raw), 0.005 (normalized). `calibration/dependence_audit.csv`.
3. **"Localisation within one column of a planted 1-SD step: 99–100% (D0), 79–97% (D1), 9–56% (D2)."** The v001 quantity was |error| ≤ 30 global lines, which is not one column (columns have 28–32 lines and the cut can fall anywhere inside a column). The corrected within-one-column rate (|column-position error| ≤ 1) for a 1-SD step is 0.78–0.90 (shape, D1), 0.95 (width, D1); see section 2.3. The old metric is retained as `within_30_lines` for comparison and gives similar numbers to v001 under D1 (0.79–0.95).
4. **Seeds.** v001 derived replicate seeds from Python's `hash(scenario_id)`, which is salted per interpreter process (PYTHONHASHSEED) and therefore not reproducible across launches. v003 uses SHA-256 of `master|scenario_id|feature|replicate` → `SeedSequence`, with separate data and permutation streams; determinism across launches, worker counts and an interrupted resume is verified (`calibration/determinism_check.json`, identical hashes). v001 replicates were not merged and are retained as history.
5. **Column adjacency.** v001's dependence generation treated present columns as consecutive; the missing columns 16 and 46 make 15|17 and 45|47 two physical steps apart. v003 generates the AR(1) offsets over physical columns 1–54 and reads them at present columns (`code/test_v3.py`, gap test).

Statements that were over-scoped in wording rather than numerically wrong:

6. **"For the shape features the data as simulated do not distinguish a step from drift at the observed effect sizes."** Correct as a statement about the simulated step-vs-spline statistic along a *seeded random direction*; it was presented without that scope. The observed separation is along a data-derived direction (the first residual axis), which is not what the simulations plant. Section 2.4 restates it with that scope.
7. **"The archived test therefore cannot support a localized-transition claim."** Still correct, and now for two reasons: smooth drift is rejected at high rates (question A/B confusion, as in v001) *and* the level itself is not held under the estimated serial dependence for the shape features.

What did not change: the predictive (training-only) results of v001 section 1 and the spacing results of v002 are unaffected by any of the above (no code issue identified there); the cut-interval sensitivity (section 3) adds to them.

## 2. Corrected calibration (simulated; 48 scenarios × 3 features × 500 replicates × 199 permutations)

Dependence settings (per feature, `calibration/scenarios.csv`): D1 independent column offsets at the spline-detrended Ledoit-Wolf covariance; D2lin serial offsets with rho_c at the linear-detrended estimate (0.093 width, 0.193 raw, 0.166 normalized) and rho_l at the line estimate (0.18, −0.006, 0.005); D2spl rho_c at the spline-detrended estimate (−0.130, 0.093, 0.084); D3 stress (offsets ×2, rho_c 0.5, rho_l 0.3). The two estimates bracket the plausible range because detrending with a 4-df spline absorbs part of any genuine slow serial structure while linear detrending leaves it in; neither is a stationary-noise estimate. A single scalar rho_c stands for a per-dimension range.

### 2.1 Level of the column-block permutation test (constant mean; rejection at nominal 0.05, Clopper-Pearson 95%)

| Feature | D1 independent | D2lin | D2spl | D3 stress |
|---|---|---|---|---|
| Stroke width | 0.062 (0.043–0.087) | 0.064 (0.044–0.089) | 0.012 (0.004–0.026) | 0.366 (0.32–0.41) |
| Raw shape | 0.040 (0.025–0.061) | **0.402** (0.36–0.45) | **0.142** (0.11–0.18) | 1.000 |
| Stroke-normalized shape | 0.048 (0.031–0.071) | **0.290** (0.25–0.33) | **0.102** (0.08–0.13) | 0.986 |

The block test holds its level only when column offsets are serially independent. At the estimated serial dependence the false-rejection rate for the shape features is 0.10–0.14 (spline-detrended estimate) to 0.29–0.40 (linear-detrended estimate); at 0.01 nominal, 0.02–0.04 and 0.08–0.15. For width the level is held (the estimated rho_c is small, and negative under spline detrending makes the test conservative, 0.012). This is the main numerical change from v001.

### 2.2 Rejection under drift and steps (question A versus B)

| Pattern | Width D1 / D2lin / D2spl / D3 | Raw shape | Stroke-normalized |
|---|---|---|---|
| Linear drift 0.5 SD | 0.82 / 0.76 / 0.70 / 0.58 | 0.10 / 0.54 / 0.30 / 1.00 | 0.15 / 0.45 / 0.32 / 0.99 |
| Linear drift 1 SD | 1.00 / 1.00 / 1.00 / 0.88 | 0.54 / 0.90 / 0.75 / 1.00 | 0.79 / 0.93 / 0.87 / 1.00 |
| Half-sine drift 0.5 SD | 0.48 / 0.43 / 0.35 / 0.48 | 0.06 / 0.45 / 0.18 / 1.00 | 0.05 / 0.36 / 0.17 / 0.99 |
| Half-sine drift 1 SD | 0.98 / 0.96 / 0.95 / 0.76 | 0.14 / 0.66 / 0.36 / 1.00 | 0.25 / 0.65 / 0.43 / 0.99 |
| Step 0.5 SD (after 12 / 27 / 42) | 0.97–1.00 / 0.95–0.98 / 0.93–0.99 / 0.67–0.81 | 0.17–0.37 / 0.62–0.76 / 0.34–0.56 / 1.00 | 0.28–0.57 / 0.59–0.80 / 0.42–0.68 / 0.99–1.00 |
| Step 1 SD | 1.00 / 1.00 / 1.00 / 0.96–0.99 | 0.97–1.00 / 1.00 / 0.98–1.00 / 1.00 | 1.00 / 1.00 / 1.00 / 1.00 |
| Drift 0.5 + step 0.5 after 27 | 1.00 / 1.00 / 1.00 / 0.96 | 0.93 / 0.99 / 0.97 / 1.00 | 0.99 / 1.00 / 1.00 / 1.00 |

Smooth drift is rejected at substantial rates in every setting; a rejection is evidence of structure beyond a constant process (question A) and not of an abrupt change (question B). Under serial dependence the apparent "power" against drift for the shape features rises mainly because the level rises. The observed between-part separations (v001: 0.9 SD width, 1.8 raw shape, 1.0 normalized along the observed axis) are large relative to the 1-SD scenarios, but along a data-derived direction; the simulated amplitudes are along a seeded random direction (section 2.4).

### 2.3 Localisation of a planted step (explicit metrics)

Cut position in column units (a cut after the last line of column c is c + 1). Medians of the absolute error in column position and the share within one column (|error| ≤ 1); `within_30_lines` is the v001 metric.

| Step | Feature | D1 abs-error median / within 1 col / within 30 lines | D2lin | D2spl | D3 |
|---|---|---|---|---|---|
| 1 SD after 12 | width | 0.09 / 0.95 / 0.94 | 0.13 / 0.92 / 0.91 | 0.12 / 0.95 / 0.94 | 0.86 / 0.55 / 0.53 |
| 1 SD after 12 | raw shape | 0.12 / 0.83 / 0.79 | 0.19 / 0.76 / 0.72 | 0.12 / 0.83 / 0.78 | 10.0 / 0.14 / 0.11 |
| 1 SD after 12 | normalized | 0.10 / 0.89 / 0.86 | 0.13 / 0.86 / 0.84 | 0.12 / 0.87 / 0.83 | 6.0 / 0.23 / 0.19 |
| 1 SD after 27 | width | 0.07 / 0.95 / 0.95 | 0.10 / 0.94 / 0.93 | 0.10 / 0.96 / 0.95 | 0.77 / 0.55 / 0.55 |
| 1 SD after 27 | raw shape | 0.10 / 0.89 / 0.89 | 0.14 / 0.80 / 0.79 | 0.10 / 0.83 / 0.83 | 5.95 / 0.20 / 0.19 |
| 1 SD after 27 | normalized | 0.07 / 0.90 / 0.89 | 0.10 / 0.86 / 0.85 | 0.07 / 0.88 / 0.88 | 4.8 / 0.24 / 0.23 |
| 1 SD after 42 | width | 0.07 / 0.95 / 0.95 | 0.10 / 0.93 / 0.93 | 0.08 / 0.94 / 0.94 | 0.64 / 0.59 / 0.59 |
| 1 SD after 42 | raw shape | 0.17 / 0.78 / 0.78 | 0.45 / 0.66 / 0.67 | 0.20 / 0.72 / 0.72 | 8.8 / 0.13 / 0.13 |
| 1 SD after 42 | normalized | 0.10 / 0.88 / 0.89 | 0.10 / 0.79 / 0.81 | 0.13 / 0.84 / 0.84 | 7.1 / 0.15 / 0.16 |
| 0.5 SD (three positions) | width | 0.45–0.53 / 0.67 / 0.64–0.68 | 0.65–0.80 / 0.56–0.61 / 0.56–0.60 | 0.52–0.90 / 0.55–0.67 / 0.56–0.67 | 4.0–5.1 / 0.19–0.25 / 0.19–0.24 |
| 0.5 SD | raw shape | 3.0–4.6 / 0.19–0.30 / 0.20–0.28 | 4.4–6.1 / 0.15–0.23 / 0.16–0.22 | 3.5–5.5 / 0.18–0.25 / 0.18–0.24 | 9.4–15 / 0.06–0.07 / 0.03–0.07 |
| 0.5 SD | normalized | 1.9–2.1 / 0.32–0.37 / 0.33–0.35 | 2.5–4.0 / 0.27–0.32 / 0.26–0.32 | 2.0–3.0 / 0.31–0.37 / 0.30–0.36 | 9–14 / 0.08–0.09 / 0.06–0.09 |

Reading: when a 1-SD step is detected the cut is usually exactly at the boundary (median absolute error ≤ 0.2 columns), but the error distribution has a tail: for raw shape at D1 17% of replicates are more than one column away and 2% more than five columns away (26% and 5% at D2lin); for width 5% and 0%. At 0.5 SD the shape features localise within one column in only 15–37% of replicates, and the signed errors show a bias toward the middle of the scroll (median signed error +0.5 to +6 columns for a step after 12 and −0.9 to −4 for a step after 42, larger for raw shape; width unbiased), a consequence of the weighted separation statistic favouring balanced splits when the signal is weak. Under D3 localisation fails (median error 5–15 columns for the shape features). The within-30-lines figures are close to the within-one-column figures here (median lines per column ≈ 30), so the v001 numbers were not far off in magnitude; their label was wrong.

### 2.4 Step versus smooth drift (descriptive statistic; split-sample evaluation)

The RSS ratio (best step / natural cubic spline, 4 df, global least squares on simulated line means) is a candidate statistic, not a calibrated test. Threshold = 5th percentile over the drift scenarios on replicates 0–249; evaluated on replicates 250–499 of every scenario (`calibration/step_vs_spline_split_sample.csv`). Share of held-out replicates called "step":

| Scenario | Width D1 / D2lin / D2spl / D3 | Raw shape | Stroke-normalized |
|---|---|---|---|
| Constant (false call) | 0.05 / 0.01 / 0.04 / 0.03 | **0.15 / 0.14 / 0.14** / 0.07 | **0.17 / 0.20 / 0.19** / 0.08 |
| Linear drift 0.5 / 1 SD (false call) | 0.14, 0.04 / 0.09, 0.05 / 0.16, 0.06 / 0.05, 0.07 | 0.08, 0.03 / 0.11, 0.03 / 0.09, 0.03 / 0.07, 0.06 | 0.12, 0.04 / 0.17, 0.02 / 0.12, 0.03 / 0.07, 0.05 |
| Half-sine drift 0.5 / 1 SD (false call) | 0.01, 0.00 / 0.02, 0.00 / 0.02, 0.00 / 0.04, 0.01 | 0.06, 0.00 / 0.06, 0.01 / 0.05, 0.00 / 0.05, 0.03 | 0.10, 0.00 / 0.07, 0.00 / 0.05, 0.00 / 0.06, 0.03 |
| Step 0.5 SD (recognised) | 0.55 / 0.39 / 0.53 / 0.09 | 0.07 / 0.07 / 0.06 / 0.05 | 0.11 / 0.13 / 0.10 / 0.05 |
| Step 1 SD (recognised) | 0.92 / 0.85 / 0.90 / 0.28 | 0.13 / 0.09 / 0.12 / 0.05 | 0.25 / 0.22 / 0.22 / 0.04 |
| Drift 0.5 + step 0.5 (recognised) | 0.37 / 0.26 / 0.38 / 0.09 | 0.03 / 0.04 / 0.05 / 0.05 | 0.05 / 0.10 / 0.06 / 0.05 |

For width the statistic separates a 1-SD step from drift (85–92% recognised at ≤ 5% false calls under drift and 1–5% under a constant mean) as long as dependence is at or below the estimate; it degrades for a 0.5-SD step and for a step superimposed on drift, and fails under stress. For the shape features it does not: a 1-SD step is recognised in 9–25% of replicates while a constant mean is called "step" in 14–20% (the drift-derived threshold does not control the constant null, so the statistic is not even a usable screen there). Scope: the planted signal is along a seeded random direction in the 71/37-dimensional residual space, where a one-dimensional step is diluted across the whole vector norm; the observed Zenodo/Wikimedia separation is along the first residual axis. The simulation therefore says nothing about whether a data-derived axis could separate transition forms; it says that the archived whole-vector statistic cannot, at these amplitudes. No calibrated step-versus-drift test exists in this evidence chain.

## 3. Cut-interval sensitivity of the predictive evaluation (observed data, training-only; `cut_interval/`)

For every source, feature, fold and model the chosen step was bracketed by its two neighbouring training positions and the held-out loss recomputed at seven positions inside the bracket (coefficients refitted on training; representation and projection fixed; training partition asserted identical at every grid point).

- **Step model: every interval is one training line wide** (0.03 columns) and contains no held-out material in any fold or source. The held-out loss is therefore identical at all seven grid points; the midpoint result is exact and there is no sensitivity to report (ratio min = max in `cut_interval_sensitivity_summary.csv`).
- **Linear-plus-step model:** the same holds except in one case: Zenodo stroke-normalized, fold 19-27, where the training step is bracketed by positions 17.98 and 29.02 (the held-out block lies inside; 269 held-out lines). There the projected-axis ratio moves between 0.85 and 1.00 across the grid (midpoint 0.91); the full-vector and PCA ratios move by ≤ 0.06. The pooled ratio for that target is 0.91 at the midpoint, 0.85 at the minimum, 1.00 at the maximum: the linear-plus-step gain for that one case is not robust to where inside the held-out block the step is placed.

Zenodo gains (pooled held-out loss ratio to the constant model, step model, midpoint = min = max):

| Target | Raw shape | Stroke-normalized | Width |
|---|---|---|---|
| Projected axis | **0.695** (6/6 folds) | **0.767** (6/6) | — |
| PCA 1 / 3 / 5 / 10 | 0.905 (5/6) / 0.879 (6/6) / 0.921 (6/6) / 0.953 (6/6) | 1.023 (2/6) / 0.930 (6/6) / 0.951 (6/6) / 0.972 (6/6) | — |
| Full vector | 0.991 (6/6) | 0.990 (6/6) | 0.687 (6/6) |

Wikimedia (matched, 52 columns), step model: projected axis 0.906 (4/6 folds), PCA 1 0.831 (4/6), PCA 3/5/10 0.97–0.99 (4/6), full vector 0.997 (4/6) for raw shape; stroke-normalized projected axis 0.893 (3/6), other targets 0.98–1.00 (3–4/6); width 0.772 (6/6). Linear-plus-step adds nothing for Wikimedia shape (pooled ratios 0.92–1.10, 2–5 folds).

## 4. Results under simulated serial dependence (summary)

Relative to independent column offsets: (a) the level of the column-block test rises for the shape features from 0.04–0.05 to 0.10–0.14 (spline-detrended rho) or 0.29–0.40 (linear-detrended rho) and to ≈ 1 under stress; width is unaffected at the estimate; (b) apparent power against drift and 0.5-SD steps rises for the same reason; (c) localisation of a 1-SD step degrades mildly (within-one-column 0.78–0.90 → 0.66–0.88 for the shape features) and collapses under stress; (d) the step-vs-spline statistic for width is slightly less sensitive (0.92 → 0.85 for a 1-SD step) and for the shape features was uninformative already. The level inflation depends on rho_c, which the data do not pin down (0.08–0.19 depending on detrending, per-dimension IQR 0.07–0.33), so the honest statement for the shape features is a range, not a number.

## 5. Conclusions conditional on dependence assumptions

- Any claim that the observed shape separation is "significant" by the column-block test depends on column offsets being serially independent, which the audit does not support (lag-1 0.08–0.19 after detrending). Under the estimated range the test's false-rejection rate is 0.10–0.40. The observed p-value (no exceedance in 10,000 reorderings, v001) is not translatable into a calibrated level without a dependence model.
- For stroke width the block test keeps its level at the estimated dependence, so "width differs between the two parts beyond column exchangeability" stands under D1–D2 but not under D3.
- Localisation statements ("the cut is at column 27 ± 1") are conditional on the signal being ≥ 1 SD along the direction tested and on dependence at or below the estimate; at 0.5 SD the cut is biased toward the centre.
- All of the above is conditional on the fixed representation: the simulation does not re-learn the letter model or PCA, so representation-induced structure is not calibrated.
- Not conditional on dependence: the training-only predictive gains (section 3), which compare models on held-out blocks and do not use the permutation null. Their caveats are different (lines and folds are not independent replicates; six folds).

## 6. Do Zenodo's predictive shape gains persist across cut intervals?

Yes. The step intervals are a single training line wide, so the midpoint evaluation is the only possible one; the projected-axis step gain is 0.695 (raw) and 0.767 (stroke-normalized), in 6/6 folds, and the PCA-3/5/10 gains (0.88–0.97) also persist in 6/6 folds. The only interval that spans excluded material (stroke-normalized, linear-plus-step, fold 19-27) shows that in that fold the gain can vanish (ratio up to 1.00) depending on placement, which bounds that one secondary result but does not touch the step-model results.

## 7. Which Wikimedia gains remain spatially unstable?

All shape gains. The strongest (raw shape, step model: PCA 1 0.83, projected axis 0.91) persist in 4 of 6 folds; stroke-normalized projected axis (0.89) in 3 of 6; linear-plus-step in 2–5 folds with pooled ratios above 1 for most targets. The cut-interval analysis does not change this (intervals one line wide) — the instability is across folds, not across cut placement. Width (0.77, 6/6 folds) is the only Wikimedia gain that is fold-stable.

## 8. What can now be stated about broad structure and transition form?

**Broad structure.** Two independent photographs give a training-only, held-out predictive gain for a two-part description of letter shape along a data-derived axis in Zenodo (30% reduction of held-out loss for the projected axis, 6/6 folds; 5–12% on PCA targets), and a weaker, fold-unstable gain in Wikimedia; width shows a fold-stable gain in both sources. This does not depend on the permutation null and is the strongest statement the evidence supports. It describes a change of the column-mean process along the scroll, with a two-part model fitting held-out material better than a constant one.

**Transition form.** Nothing can be stated. The archived permutation test does not distinguish a step from smooth drift (section 2.2), is anti-conservative under the estimated serial dependence for the shape features (section 2.1), and the candidate step-vs-spline statistic separates the two only for width and only for a strong step along the tested direction (section 2.4). In the observed data (v001 / B4) the step and spline models were close for shape targets. "Two hands", "a change of scribe after column 27" or "an abrupt transition" are not supported or refuted by this chain; "a change along the scroll whose form is unresolved" is.

**Spacing (v002, carried forward unchanged).** Single-line spacing above/below adds no reproducible information about line-level shape beyond position in either source (paired ratios 0.97–1.03); 2–5% for Wikimedia width only.

## 9. Changes: numerical versus wording

Numerical: level of the block test under serial dependence (new result; v001 had no serial setting); dependence estimates (0.34/0.25/0.13 → 0.26/0.19/0.09 raw shape; 0.25/0.20/0.12 → 0.22/0.17/0.08 normalized; definition changed); localisation metric (within 30 lines → within one column; magnitudes similar at D1, tail newly reported); seeds (reproducibility, not values; v001 values are not reproduced and not merged); cut-interval sensitivity (new, null). Wording: D1 renamed and described as independent offsets; step-vs-drift statement scoped to the seeded direction; "estimated dependence" no longer used for a zero-correlation setting. Unchanged: v001 predictive results, v002 spacing results, the manuscript (not edited; proposed corrections in v001 section 4 still apply, plus: replace any "holds its level at the estimated dependence" statement for shape features with the 0.10–0.40 range).

## 10. Runtime, interruptions and limits

Full calibration 72,000 replicates, 16 worker processes: external wall clock 09:12:33–10:25:53 UTC (73.3 min) including three interruptions (one for BLAS thread oversubscription, two launcher errors; all recorded in `evidence/timings.txt`; resumable from the saved table, determinism verified so no replicate differs by launch). Last launch: 21.2 min wall, 19,606 s CPU user, peak RSS 385 MB (parent process). Cut-interval stage 31.7 min wall (concurrent with the calibration; default BLAS threading). One pandas DtypeWarning in the first summariser attempt (boolean columns with blanks read as mixed types; fixed by explicit mapping and rerun; both logs kept). Limits: 199 permutations (p resolution 0.005; 0.01 level coarse); a scalar rho_c per feature; Gaussian offsets; the representation is fixed; six folds; lines are not independent replicates; segmentation unreviewed by a human.
