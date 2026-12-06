# Next calibration plan (statistical design only; no simulation run here)

## Two nulls, kept apart
1. **No spatial structure.** Lines exchangeable within columns and columns exchangeable: the archived block-permutation null. The smoke test (required_validation, B2) found it holds its level at the estimated dependence and is anti-conservative under stronger column correlation.
2. **Smooth drift without a step.** Mean varies smoothly along the scroll (linear, low-order spline, half-sine) with the same residual and column-offset structure. The archived test rejects this null as readily as a true step; any claim of a *localized* transition must be calibrated against it, which the present procedure does not do.

## Dependence range to cover
Column-offset variance, lag-1 column correlation and within-column line correlation estimated from the frozen lines (B2 nuisance file), each covered by a grid spanning half to twice the estimate plus the stress setting (0.5 / 0.3); report calibration as a function of these parameters, not at one value.

## The procedure to calibrate is the whole selection
Each replicate: fit the representation (or keep it fixed and say so), scan all admissible cuts, take the maximum, and apply whatever test is proposed. The cut search is part of the procedure; its multiplicity is what the maximum-statistic permutation already absorbs for null 1 but not for null 2.

## Conditional and refitted stages
- Fixed and conditional: component extraction, line segmentation, raw descriptors (deterministic measurements).
- Refitted inside each replicate if the claim concerns the full pipeline: letter types, PCA, standardisation; otherwise state that calibration is conditional on the frozen representation.
- Cut location and part centroids: always re-estimated.

## Candidate procedures for the step-versus-drift question (to be calibrated, not adopted)
- Held-out comparison of step against spline models with contiguous blocks (as in B4), with its own calibration under null 2.
- A likelihood-ratio-type statistic step-vs-spline, maximised over the cut, with the null distribution obtained by simulating from the fitted smooth model with the dependence grid.
- Any residual-permutation scheme after detrending must itself be calibrated; detrending followed by arbitrary residual permutation does not restore exchangeability.
- CUSUM/HAC corrections and larger permutation counts are not automatic solutions: they address different nulls or only resolution.

## Budget
At the measured cost (0.06 s per replicate-test of 100 permutations), 500 replicates × 999 permutations × ~40 scenarios × 3 features ≈ 1–2 hours on 16 workers for the conditional version; the refitted version is about 50 times slower and would be run only on a reduced grid.
