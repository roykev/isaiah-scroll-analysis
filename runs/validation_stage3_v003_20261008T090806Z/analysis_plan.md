# Correction plan, validation stage 3 v003 (frozen before execution, 8 October 2026)

Parents: v001 (`validation_stage3_v001_20261008T071144Z`), v002 (`validation_stage3_v002_20261008T080424Z`). Scope: correct the v001 calibration (seeds, dependence scenarios, localisation, scoping of step-vs-drift) and add cut-interval sensitivity to the v001 predictive evaluation. No new feature families; v002 spacing results carried forward unchanged (no code issue identified). No manuscript edits.

## 1. Seeds
master seed 20261008; per replicate: SHA-256 of "master|scenario_id|feature|replicate" → 128-bit integer → `numpy.random.SeedSequence(entropy)`; two child streams spawned in fixed order: data generation, permutations. Mapping exported (`calibration/seed_mapping.csv`). Determinism checks: a set of 12 replicates (4 scenarios × 3 features) recomputed in a separate interpreter launch, with pool sizes 1 and 16, and in an interrupted-then-resumed execution of the main grid; outputs sorted by (feature, scenario_id, replicate) before hashing. Earlier replicates (v001, Python `hash()` seeds) are not merged; retained as history.

## 2. Dependence scenarios (from `calibration/dependence_audit.csv`, computed before this plan)
The v001 "rho_column_lag1" was the correlation across feature dimensions between adjacent column-offset vectors (profile similarity), not a serial autocorrelation. The corrected estimator is the pooled per-dimension lag-1 autocorrelation of standardised column offsets over the 49 physically adjacent column pairs (15|17 and 45|47 excluded), reported with its per-dimension interquartile range. Line-level lag-1 is the pooled within-column autocorrelation of standardised residuals. Estimates depend on detrending (raw / linear / spline, 4 df); the raw value absorbs the broad trend and is not a stationary-noise estimate.
Grid (frozen): offsets covariance = spline-detrended Ledoit-Wolf estimate in all settings except D3.
- D1 `independent_offsets_estimated_cov`: rho_c = 0, rho_l = 0.
- D2lin `serial_linear_detrended`: rho_c = pooled linear-detrended estimate per feature (0.093 width, 0.193 raw, 0.166 normalized); rho_l = line estimate (0.18, −0.006, 0.005; negative kept).
- D2spl `serial_spline_detrended`: rho_c = spline-detrended estimate (−0.130 width, 0.093 raw, 0.084 normalized; negative kept); rho_l as above.
- D3 `stress`: offsets 2×, rho_c 0.5, rho_l 0.3.
A single scalar rho_c per feature is an approximation of a per-dimension range (IQR 0.07–0.33 raw, linear-detrended); sensitivity to it is covered by the spread between D1, D2lin, D2spl and D3 rather than by a continuous grid. Offsets are generated as an AR(1) over physical column numbers 1–54 and then read at the present columns, so 15→17 is two steps.
Patterns as v001 (constant; linear and half-sine drift at 0.5 and 1 SD; steps after 12, 27, 42 at 0.5 and 1 SD; drift 0.5 + step 0.5 after 27): 12 patterns × 4 dependence = 48 scenarios × 3 features; 500 replicates, 199 permutations (p resolution 0.005; 0.01 level coarse). Pilot: 2 replicates per scenario. Full eligible cut search in every replicate. Conditional on the fixed matched-Wikimedia representation (no representation-learning calibration).

## 3. Localisation metrics
Cut position = left_column + left_line / lines_in_column (a cut after the last line of column c has position c + 1 = the boundary before column c + 1). Planted boundary "after column c" has position c + 1 (first line of the next present column; for c = 12, 27, 42 the next column is present). Signed and absolute errors in global line index and in column position; proportion with |column error| ≤ 1; the old metric kept as "within 30 lines". Verified on synthetic examples in `code/test_v3.py`.

## 4. Step-versus-drift scoping
Simulated signal direction: a seeded random unit vector per feature; amplitude in residual-SD units along it. Observed separation is along a data-derived direction and is reported as context only. The RSS ratio (best step / natural spline) remains descriptive; additionally, a threshold estimated on replicates 0–249 of the drift scenarios (per feature and dependence) is evaluated on replicates 250–499 of every scenario separately (each null and each step scenario), labelled a split-sample evaluation of a candidate statistic.

## 5. Cut-interval sensitivity (predictive evaluation)
Training-only representations, folds, buffers, targets and models as v001 section 3. Step locations for all targets are selected on the full training vector (an evaluation of that partition on other targets). For each source, feature, fold: the two training positions bracketing the chosen cut, whether the interval spans excluded material, its column extent; held-out loss of the step and linear-plus-step models at a grid of 7 positions inside the interval (immediately inside each end, 1/6 … 5/6; midpoint retained as the headline). The training partition is asserted identical at every grid point. Representation and projection fixed; coefficients refitted on training. Reported: midpoint, min and max over the grid, whether the ratio to constant stays below 1 across the grid, per fold and pooled. The minimum is a sensitivity bound.

## 7. Runtime and evidence
Each stage launched with /usr/bin/time -v; peak RSS = ru_maxrss of the largest single process in the tree (GNU time on the parent), not the sum over workers. Pool of 16 processes for simulations.
