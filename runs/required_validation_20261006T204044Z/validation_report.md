# Required validation: report

Run `required_validation_20261006T204044Z`, 6 October 2026. Exploratory follow-up to the frozen analyses; plan in `analysis_plan.yaml` (one dated amendment: the reporting checklist was itemised before any B2/B4 outcome existed). No frozen file was altered (integrity verified before and after). Simulated results are kept apart from observed ones throughout.

## A. Segmentation audit: tooling complete, validation blocked

- Seeded sample (seed 20261006): 18 random shared columns (6 per stratum: 5, 6, 9, 11, 17, 18 / 20, 21, 24, 32, 33, 36 / 37, 39, 40, 44, 51, 54), the targeted columns 25–30, columns 16 and 46 as a Wikimedia-only coverage check, and five image-quality extremes (19, 42, 52, 1) chosen from frozen tables.
- Prepared for each: blind full-resolution views, views with detected lines, contact sheets of all columns in both sources, and an annotation template with every row `unreviewed`.
- **Reference annotations: none.** The author decided not to annotate. A3 (error rates) and A4 (sensitivity to verified errors) are `blocked_pending_annotations`. No bypass was found that the specification allows: equal line counts, automatic proposals and agent inspection are not reference annotations.

## B. Drift and dependence calibration

**B1, implementation.** The archived test reorders intact columns, repeats the full admissible scan per permutation and takes its maximum; eligibility is fixed; the representation is fitted once on all data and held fixed. Five synthetic checks pass. The test asks whether ordered separation exceeds that under column reordering; it does not ask whether a step differs from drift.

**B2/B3, simulated calibration (smoke test: 100 replicates × 100 permutations per scenario, 21 scenarios × 3 features, in the frozen matched-Wikimedia representation; `b2_scenarios.csv`, `b3_calibration_summary.csv`).** Nuisance scales from the frozen lines: within-column residual variance 2.77 (raw shape, 71 dims), 1.44 (stroke-normalized, 37), 0.052 (width); column-offset variance about 5% of that; lag-1 column correlation about 0.1; within-column line correlation 0.16 (width), about 0 (shape). The "correlated" setting (0.5 / 0.3) is a prespecified stress level above these estimates. Signal amplitude: one residual SD along a seeded random direction; for context, the observed between-part separation along the observed axis is 0.9 (width), 1.8 (raw), 1.0 (stroke-normalized) residual SD.

| Scenario (nominal 0.05) | Width | Raw shape | Stroke-normalized | Reading |
|---|---|---|---|---|
| Constant, independent | 0.04 [0.01, 0.10] | 0.07 [0.03, 0.14] | 0.07 [0.03, 0.14] | nominal within Monte Carlo error |
| Constant, column offsets | 0.05 | 0.04 | 0.08 | nominal |
| Constant, correlated offsets (stress) | 0.25 | 0.99 | 0.97 | anti-conservative: column-exchangeability violated |
| Linear drift, no step | 1.00 | 0.48–1.00 | 0.75–1.00 | drift is rejected as readily as a step |
| Nonlinear drift, no step | 0.93–1.00 | 0.16–1.00 | 0.24–0.99 | same |
| Step after 12 / 27 / 42 | 1.00 | 0.98–1.00 | 1.00 | detected |
| Linear drift + step | 1.00 | 0.94–1.00 | 0.99–1.00 | detected |

Localization (share of replicates with the cut within one column of a planted step): 91–100% with independent columns, 82–96% with independent offsets, 44–81% under the correlated stress setting. Under pure drift the cut lands near the middle of the sequence for linear drift (median columns 27–29) and near the ends for the half-sine drift. With 100 permutations the 0.01 level is at the resolution floor and is not calibrated.

What this supports: at the archived estimates of column dependence the test holds its level and detects a one-SD step, but it also rejects smooth drift, so a small p-value is evidence of non-exchangeable spatial structure, not of a localized transition. Under stronger column dependence than estimated it is anti-conservative. These are conditional results for a fixed representation and a smoke-test grid; they do not validate preprocessing.

**B4, held-out model comparison (`b4_summary.csv`).** Six contiguous column blocks with a one-column buffer; Wikimedia with the representation refitted per fold; Zenodo with the frozen representation (supplementary, leakage caveat).

- Shape features, Wikimedia: differences between constant, linear, step and linear-plus-step are below 1.5% of the loss; the step model is marginally best (better than constant in 4 of 6 folds, raw shape; 3 of 6, stroke-normalized) and its training-chosen location is column 26 in most folds. The smooth model fails on the last block (extrapolation of the cubic basis), an evaluation-geometry artefact.
- Stroke width: linear and step both beat the constant in all six folds in both sources, by about 23% of the loss, and are indistinguishable from each other; linear-plus-step adds nothing.
- Zenodo raw shape (fixed representation): step beats constant in all six folds, step location column 29.

What this supports: there is spatial structure along the scroll in all three features; for the shape features a single step and a linear drift fit held-out material about equally well, so the data do not decide between them; for stroke width either model is clearly better than none. Rankings are model-comparison results, not calibrated tests.

## C. Sheets

`sheet_map_status.csv`: all 54 rows `unverified` (by-eye map, no documented source). `identifiability_check.csv`: a part indicator split at a sheet boundary (25|26, 27|28) is a linear combination of the sheet indicators and is not identifiable given sheet fixed effects; a split inside sheet 9 (the width and Zenodo cuts in column 29) is identified only by the within-sheet contrast of columns 28–30. Sheet-based results stay auxiliary; no "net of sheets" estimate is offered.

## D. Reporting audit

`claim_audit.csv` (15 claims), `manuscript_amendments.md` (14 amendments), `submission_checklist.md`. Main corrections: "thickness-free" → "stroke-normalized"; "2–3 pixels" → "about 3 pixels (2.8–3.8)"; no width-independent-morphology claim; three objects named distinctly; correlations with runs, columns, N and missing-value policy; conditional resampling wording; provisional line-level Jaccard; permutation results paired with the calibration; no causal ranking; sheets auxiliary.

## What the evidence now supports, and what it cannot distinguish

Supported: accessible imagery and label-free classical measurements recover broad spatial structure along the scroll in stroke width and letter shape; both image sources place the strongest single-split separation between the end of column 25 and the end of column 29; the localization is source-sensitive (columns 25|26 to 28|29 in the photograph, inside column 29 in the binarised images); per-column measures correlate across sources at 0.80–0.87 over the scroll but only 0.4–0.7 within each half.

Not distinguishable with the present evidence: a localized step from smooth drift (B2 and B4 agree on this); the contribution of column-level dependence beyond the archived estimate; segmentation error (unmeasured without annotations); the role of sheets (map unverified; split not identifiable at sheet boundaries); and any cause. Writer identification is outside scope.

## Blockers and next actions

- Reference line annotations by a human (unblocks A3, A4).
- A documented column-by-sheet table (unblocks sheet-adjusted analysis where identifiable).
- Full-scale calibration (≥500 replicates, ≥999 permutations; about 1–2 hours here) if the smoke-test levels are to be quoted with tighter intervals; a calibrated step-versus-drift procedure if that claim is wanted.
