# Cross-line periodicity of stroke width and ink darkness (ink-replenishment hypothesis), v001

Run `periodicity_cross_line_v001_20261011T154328Z`. Exploratory. **Question:** do width or darkness rise and fall in a repeating cycle that spans lines, as periodic re-dipping of the pen might produce? The cycle length is not assumed. "~100 letters" was only an example, so all periods from about one line to half a column are scanned. The manuscript was not modified. A replenishment interpretation, positive or negative, remains a hypothesis.

## Answer
**No evidence of a cyclic pattern at any period from ~40 components (≈ 1.3 lines) to ~450 components (15 lines), in either measure, in either source.**
- Against a fair reference that keeps the real within-line structure and the slow line-to-line drift:
  - the largest spectral peak is 1.08–1.35 × the reference;
  - family-wise p = 0.30 (Zenodo width), 0.87 (Wikimedia width), 0.99 (ink grey), 1.00 (darkness).
- What does exist:
  - **persistence:** neighbouring lines resemble each other;
  - **slow drift** at about half-column scale.
  Neither is a repeating cycle.
- **Sensitivity.** A regular decline-and-reset cycle in darkness of ±0.2 SD (about ±2.7 grey levels, a ~6 % swing in ink contrast) would have been detected every time; ±0.1 SD in 34 % of simulations. If cycle lengths vary by ±20 %, ±0.3 SD is needed for reliable detection. Power was simulated only for a 100-component cycle (see Limitations).

## 1. Data
| Source | Columns | Lines | Components | Measures |
|---|---|---|---|---|
| Wikimedia photograph (full run) | 54 | 1,608 | 47,405 (4 lack a background ring → no darkness) | width (`stroke_px`, source px); darkness D = B − I; ink grey I alone |
| Zenodo cleaned (binarised) | 52 | 1,502 | 42,016 | width (`stroke_px`) only; no grey levels |

- **Masks.** Darkness was re-derived on the frozen column crops. All 47,405 components matched the frozen components exactly in every column (as in `component_autocorrelation_v001`).
- **Reading order.** Lines top to bottom within a column; components right to left within a line. The median line holds 30 (Wikimedia) or 28 (Zenodo) components.
- **Columns.** Each column is analysed as its own sequence (a cycle need not keep phase across columns), and results are pooled over columns.

## 2. How the series were built
1. **Size/type adjustment.** Per-column OLS residual on 30 letter types + log area + log width + log height.
2. **Within-line pattern removed** (component analysis). The column's mean residual by position decile within the line is subtracted. This removes left–right effects repeated in every line, such as horizontal lighting, which would otherwise mimic a one-line cycle.
3. **Line series.** The mean residual per line, with a straight-line trend down the column removed. **Component series.** The step-2 values in reading order, with a straight-line trend removed.
4. **Two resolutions.**
   - Line level: ACF at lags 1–12 lines; periodogram at periods 2–15 lines.
   - Component level: ACF at lags 1–300; periodogram at periods 40–300 components.
   - Periodograms are averaged over columns, so phase does not matter.

## 3. Reference distributions (what "no cycle" looks like)
| Null | What it keeps | What it destroys | Use |
|---|---|---|---|
| N1 line shuffle (planned) | everything inside each line | all order across lines, including slow drift | **too conservative for spectra**: it scatters drift power across every period, so observed spectra lie below it (ratios 0.2–0.9). Reported, not used for conclusions. |
| N2 AR(1) of line means (planned) | persistence between neighbouring lines | cycles | line level |
| N3 within-line structure + AR(1) line drift (added; see Deviations) | real within-line deviations in place, plus an AR(1) series of line means | cycles | component level: the fair reference |

Seeds, counts (999 line-level, 499 component-level) and bands are listed in `run_metadata.json` and the tables.

## 4. Results

**Line-level ACF** (`figures/A_line_acf`, `tables/line_acf.csv`)
| | lag 1 | lag 2 | lag 3 | lag 4 | lag 5 | lag 8 | lag 10 |
|---|---|---|---|---|---|---|---|
| Wikimedia width | 0.21 | 0.11 | 0.09 | 0.02 | −0.06 | −0.13 | −0.17 |
| Wikimedia darkness | 0.59 | 0.38 | 0.22 | 0.08 | −0.05 | −0.32 | −0.35 |
| Wikimedia ink grey | 0.54 | 0.35 | 0.22 | 0.12 | 0.03 | −0.19 | −0.25 |
| Zenodo width | 0.24 | 0.14 | 0.06 | −0.01 | −0.09 | −0.16 | −0.13 |

- Every series declines smoothly from lag 1, crosses zero at about 4–6 lines, and stays negative.
- There is **no secondary rise** at any lag, as a cycle would produce.
- The pattern is persistence plus slow drift. The negative values at 8–11 lines indicate column-scale curvature that a straight-line trend does not remove.

**Line-level periodogram vs AR(1)** (`figures/B_line_spectrum`)
- Periods of 2–13 lines are within the AR(1) band, apart from one isolated point (ink grey at 6.5 lines).
- Excess power appears only at the longest periods, 14–15 lines (half a column):
  - darkness: family-wise p = 0.001;
  - Zenodo width: 0.06;
  - Wikimedia width: 0.20;
  - ink grey: 0.40.
- At about two repeats per column, this is the same column-scale drift seen in the ACF. It is plausibly lighting or parchment variation down the column, and cannot be distinguished from a trend.
- The line-level all-periods test is therefore not usable as a cycle detector for darkness: the drift alone exceeds the AR(1) threshold (100 % "detections" with nothing injected).

**Component-level periodogram vs N3** (`figures/D_component_spectrum`, `tables/component_spectrum.csv`)
| Series | Highest peak (period, components) | Peak / N3 mean | Family-wise p (40–300) |
|---|---|---|---|
| Wikimedia width | 97 | 1.21 | 0.87 |
| Wikimedia darkness | 44 | 1.08 | 1.00 |
| Wikimedia ink grey | 47 | 1.14 | 0.99 |
| Zenodo width | 62 | 1.35 | 0.30 |

- No period stands out in any series.
- The two width series do not share a peak (97 vs 62 components), as they would if the scribe's practice caused one.

**Component-level ACF to 300** (`figures/C_component_acf`)
- Positive values to about one line length (lags 11–30), above the line-shuffle band. This reflects similarity between adjacent lines.
- No recurring peaks at any spacing.

**Power check** (`figures/E_power`, `tables/power_sawtooth_darkness_v2_fair_nulls.csv`)
- Setup: a sawtooth that thins gradually and resets abruptly, with a 100-component cycle and random phase per column, injected into the observed darkness series of all 54 columns; 100 simulations per condition.

| Half-amplitude (× SD of darkness residual ≈ 13 grey levels) | 0 | 0.1 | 0.2 | 0.3 | 0.4 |
|---|---|---|---|---|---|
| Regular cycle, component spectrum vs N3 (all periods) | 0.00 | 0.34 | 1.00 | 1.00 | 1.00 |
| Cycle length 100 ± 20, same test | 0.00 | 0.00 | 0.51 | 1.00 | 1.00 |

- Zero false positives with nothing injected.
- The planned version of this check, with N1 thresholds, needed ±0.4 SD and is kept in `tables/power_sawtooth_darkness.csv`.

**Hypothesis-window tests (secondary).** These were planned around the example value of 100 components (80–125 components; 2.5–4.5 lines). They are retained only for completeness: component-level p = 0.52–1.00 vs N3; line-level p = 0.24–0.49 vs N2.

## 5. Reading
- In these measurements, from this photograph and the Zenodo images, there is **no detectable periodic re-dipping signature between about 1.3 and 15 lines**.
- A regular cycle with a contrast swing of roughly ±3 grey levels would have been seen. A strongly irregular one (cycle length varying a lot), or a smaller one, could be missed.
- Irregular replenishment does not produce a spectral peak at all. That case is better approached by looking for abrupt upward jumps in darkness (resets) and testing whether their spacing is more regular than chance. That analysis was not run.
- Darkness here mixes ink with lighting, focus and compression. Binarised width (Zenodo) has no darkness information. A true ink-load signal may be weaker in these images than on the parchment itself.

## 6. Limitations
- One colour photograph (JPEG composite, uncontrolled lighting); darkness in uncalibrated grey levels.
- Components approximate letters: merges and splits occur, and order is by horizontal centre.
- Segmentation was not reviewed against reference annotations.
- Columns of about 30 lines allow at most about two cycles at the longest periods tested. Periods longer than half a column cannot be assessed within columns.
- Power was simulated only for darkness, for a 100-component sawtooth, against thresholds computed once from the unaltered data. Other periods and shapes were not simulated. Shorter periods give more cycles per column and probably higher power, but this was not verified.
- AR(1) is a simple model of line-to-line drift. The observed drift has more column-scale curvature than AR(1), which affects only the longest periods.

## 7. Files and reproduction
- **Figures:** `figures/A_line_acf`, `B_line_spectrum`, `C_component_acf`, `D_component_spectrum`, `E_power` (PNG + SVG).
- **Tables:** `summary.csv`, `line_acf.csv`, `line_spectrum.csv`, `component_acf.csv` (with pair counts), `component_spectrum.csv`, `power_sawtooth_darkness.csv` (planned), `power_sawtooth_darkness_v2_fair_nulls.csv`.
- **Reproduce:** `OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 python code/periodicity.py` (about 90 s), then `python code/build_html.py`. Frozen inputs and hashes are in `evidence/input_manifest_before.csv`; the crops are not included in the ZIP.
