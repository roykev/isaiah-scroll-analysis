# Plan — cross-line periodicity (ink-replenishment hypothesis), v001; frozen before execution

Written and hashed before execution (2026-10-11 UTC). The user's hypothesis: ink is replenished roughly every ~100 letters, so a measurement would cycle over a span of several lines (a line holds about 30 components). The question is whether width or darkness shows **cyclic structure across lines**. Within-line structure (previous run) is not the target and is treated as a confound. Exploratory: no period, amplitude or p-value is a target. The manuscript is not modified. Any replenishment interpretation remains a hypothesis.

## Data
- **Wikimedia full run** (`isaiah_run_20261005T112916Z`), **all 54 columns**, frozen retained components (`letter_features.csv.gz`).
  - Width = frozen `stroke_px`.
  - Darkness D = B − I, re-derived on the frozen grayscale column crops exactly as in `component_autocorrelation_v001`: exact mask match to the frozen components is required; ring 8 px; ink halo 2 px; at least 30 ring pixels. The ink-grey term I is analysed separately (illumination-sensitive).
- **Zenodo cleaned** (`zenodo_isaiah_20261005T142538Z`, variant `binet_cleaned`), 52 columns, width (`stroke_px`) only, as a second-source check. The images are binarised, so there is no darkness.
- **Reading order:** lines top to bottom within a column; components right to left within a line. Columns are analysed separately (phase may reset or be unrelated across columns) and pooled as replicates.

## Series construction (per source, measure, column)
1. **Size/type adjustment:** e = residual of a per-column OLS on letter type (30-level `type_raw`) + log area + log w + log h.
2. **Within-line position profile removed** (component-level analysis only): subtract the column's mean of e by within-line relative position decile (position = rank / (n_in_line − 1)). This removes systematic left–right patterns repeated in every line (horizontal illumination, line-start effects), which would otherwise create a spurious one-line "cycle".
3. **Line series:** m_l = mean of e over the line. Within each column, subtract a linear trend in line index (vertical illumination gradient) to give u_l.
4. **Component series:** the step-2 values in reading order, concatenated over the lines of a column, with a column-level linear trend in component index removed.

## Analyses
- **A. Line-level ACF.** r(k), k = 1…12 lines, pooled over columns (pairs within a column only), with pair counts.
- **B. Line-level spectrum.**
  - Per column, the periodogram of u at periods P = 2.0, 2.5, …, 15 lines, via a direct DFT at those frequencies: |Σ u_l e^{−2πi l / P}|² / n.
  - Averaged over columns (phase-free).
  - Statistic: power ratio to the null mean at each P, and the maximum ratio over P (family-wise).
- **C. Component-level ACF.** r(k), k = 1…300 components, pooled over columns, with pair counts. Pairs may cross line boundaries, but not column boundaries.
- **D. Component-level spectrum.** Periods 40–300 components (log-spaced grid, 60 values), averaged over columns. Same ratio and maximum statistics.

## Null references
- **N1. Line shuffle within column** (A–D; 999 for A/B, 499 for C/D). Lines are permuted, and each line's internal component order and values are kept. This preserves all within-line structure and line-length effects but destroys any order across lines, so a cross-line cycle should exceed N1. For C/D the within-line profile removal and the column trend are recomputed after shuffling.
- **N2. AR(1) red noise** (A, B). Per column, an AR(1) is fitted to u (Yule–Walker) and simulated with Gaussian innovations, 999 times. This guards against slow persistence being read as low-frequency power.
- Seeds: `SeedSequence(20261012)`, spawned in a fixed order and recorded.
- Reported:
  - pointwise 95 % bands;
  - family-wise max-statistic p-values for B and D;
  - a ±2 lines / ±(two median line lengths) window around 3 lines / 100 components, the hypothesis region, reported but not privileged for testing.

## Power check (to interpret a negative result)
- A sawtooth (linear decline from +a to −a over a cycle, then an abrupt reset) is added to the observed **darkness** component series of every Wikimedia column, with random phase per column.
  - Cycle length N = 100 components, either fixed or jittered (each cycle's length drawn from N(100, 20²), min 40).
  - a ∈ {0.1, 0.2, 0.4} × SD of the series.
  - 100 simulations per condition.
- Detection: the D max-statistic exceeding the N1 95 % critical value computed once on the unaltered data, and the B max-statistic likewise. Detection rate is reported, together with whether the peak falls within 80–125 components (D) or 2.5–4.5 lines (B).
- This is approximate: the null is not recomputed per simulation.

## Outputs
- Figures (PNG + SVG): line ACF, line spectrum, component ACF (markers at multiples of the median line length), component spectrum, power curves.
- Tables: series, ACF and spectrum with bands, per-column summary, power.
- report.md + self-contained HTML; code, config, metadata, timings, hashes; review ZIP. No imagery.

## Deviations
(appended after execution; the frozen text is evidence/analysis_plan_as_frozen.md, sha256 77167765…)
1. **N3 null added after run 1.** The planned line-shuffle null (N1) proved too conservative for spectra: it spreads slow drift power over all periods, so observed component-level spectra lay at 0.2–0.9 × the N1 mean, and the planned power check needed ±0.4 SD to detect anything. N3 keeps the real within-line deviations and replaces line means with an AR(1) series fitted to the detrended observed line means; it is now the reference for component-level conclusions. Seeds were spawned after the planned children, so all planned outputs are byte-identical (checked on `tables/summary.csv`).
2. **Power check v2 added**, with N3 (component) and N2 (line) thresholds, amplitudes 0–0.4 including a 0 baseline, and window statistics. The planned power check is kept unchanged.
3. **Window statistics** (80–125 components; 2.5–4.5 lines) were added as tests. **After the user clarified that "100 letters" was only an example**, they are reported as secondary. The primary result is the scan over all periods, and the highlighted 100-component band was removed from the figures.
4. **Figure-D title** wrapped; reruns gave identical tables.
