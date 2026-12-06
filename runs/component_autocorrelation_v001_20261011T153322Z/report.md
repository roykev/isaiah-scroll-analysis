# Within-line autocorrelation of component width and ink darkness (v001)

Run `component_autocorrelation_v001_20261011T153322Z`. Exploratory and descriptive. It asks whether component-level width or darkness shows serial structure within text lines, as an ink-replenishment hypothesis would predict. **Any replenishment interpretation is a hypothesis requiring follow-up.** The manuscript was not modified. The plan was frozen before execution (`analysis_plan.md`, deviations appended).

## 1. Data and design
- **Source.** Wikimedia colour composite photograph, full run `isaiah_run_20261005T112916Z`. The Zenodo images are binarised and carry no grey levels.
- **Six preselected columns: 5, 14, 23, 32, 41, 50.** Rule: c = 9i − 4, i.e. evenly spaced, two per composite strip. They were fixed before any width or darkness value was seen.
  - 5,437 components in 183 lines; 28–36 components per line (column medians).
- **Width.** Frozen `stroke_px`: twice the mean distance-transform value on the component skeleton, in source pixels, so not size-normalised. Sensitivity: `stroke_rel` (ink ÷ skeleton on the 32-px normalised patch).
- **Darkness.** D = B − I, in grey levels on the frozen grayscale column crop.
  - I = mean grey of the component's own ink pixels.
  - B = median grey of parchment pixels within 8 px of the bounding box, excluding any thresholded ink dilated by 2 px.
  - Masks were re-derived with the frozen thresholding steps. **All 5,437 components matched the frozen components exactly** on box and area, and the recomputed `stroke_px` agrees to 2.4e-7.
  - No darkness value is missing.
- **Order.** Right to left within each line (writing direction), by horizontal centre. Lag k means k components later in the same line; pairs never cross lines.
  - Components are connected components, not letters (merged and broken letters occur).
  - Contributing pairs per lag are given in `tables/acf_by_lag.csv` and `figures/pair_counts.*`. Pooled pairs fall from 5,254 at lag 1 to 2,752 at lag 15; per column, 749–1,000 at lag 1 and 346–568 at lag 15.
- **Two versions of each series.**
  - *Raw:* line-centred, which removes between-line and broad column trends.
  - *Size/type-adjusted:* residual from a per-column OLS on 30 letter types + log area + log width + log height, then line-centred. Size/type R² is 0.32–0.39 for width and 0.18–0.37 for darkness.
  - Within-line trends were deliberately not removed.
- **Reference.** Within-line permutation (999 per series; seeds in `run_metadata.json`), which keeps the line-centring bias (null mean about −0.03 to −0.05). Pointwise 95 % band and a simultaneous 95 % band over lags 1–15.

## 2. Results

### Lag-1 autocorrelation r(1) by column (permutation null mean ≈ −0.04)
| Column | Width raw | Width adjusted | Darkness raw | Darkness adjusted |
|---|---|---|---|---|
| 5 | 0.03 | −0.03 | **0.33** | **0.17** |
| 14 | −0.07 | −0.05 | **0.19** | **0.12** |
| 23 | 0.05 | 0.02 | **0.38** | **0.34** |
| 32 | **0.11** | 0.04 | **0.48** | **0.28** |
| 41 | 0.03 | 0.02 | **0.41** | **0.37** |
| 50 | 0.09 | 0.08 | **0.35** | **0.23** |
| Pooled | 0.04 | 0.02 | 0.36 | 0.26 |

Bold: outside the per-column simultaneous 95 % band. Full lags and bands are in `tables/acf_by_lag.csv`; per-series summaries in `tables/acf_consistency.csv`.

**Width.** No consistent within-line serial structure.
- After size/type adjustment, r(1) is −0.05 to 0.08, and no column exceeds its simultaneous band at lag 1.
- Raw width exceeds it only in Column 32 (0.11).
- Pooled across columns, adjusted r(1) is 0.017 against a null mean of −0.034. That is detectable with 5,254 pairs but small.
- `stroke_rel` shows nothing in any column.

**Darkness.** Short-range persistence in **all six columns**, raw and adjusted.
- Adjusted r(1) is 0.12–0.37.
- It decays over about 2–5 components: adjusted lags outside the simultaneous band are {1, 2} in Columns 5 and 50, {1} in 14, {1–3} in 23, {1–3, 7} in 32, and {1–5} in 41.
- At long lags (about 10–15) correlations turn negative. Pooled adjusted r(12) is −0.13 against a pointwise lower band of −0.07, and r(15) is −0.10. **This is the pattern a slow within-line drift produces after line-centring**: values at opposite ends of a line lie on opposite sides of the line mean.
- The representative traces show such drifts, e.g. Column 41 line 24 darkens steadily from right to left.

**Periodicity.** No consistent repeated peaks.
- Local maxima at k ≥ 2 above the pointwise band are isolated: adjusted darkness at lag 5 in Columns 41 and 50 only, and scattered single lags for width.
- None recurs at multiples, and none appears in the majority of columns.
- With 15 lags × 6 columns × 4 series, isolated pointwise exceedances are expected by chance.
- The planned "k and 2k both above the band" flag is also triggered by plain monotone decay (lags 2 and 4 both still positive), so it is not used as evidence of periodicity (deviation 2).

### Which term carries the darkness persistence (diagnostic; `tables/acf_diagnostic_ink_vs_background.csv`)
| Raw, line-centred | r(1) range over columns | Pooled r(1) | Pooled r(2) | Pooled r(3) |
|---|---|---|---|---|
| Background B | 0.69–0.87 | 0.82 | 0.62 | 0.47 |
| Ink grey I | 0.24–0.70 | 0.42 | 0.24 | 0.16 |

- The background term is strongly persistent. That is expected: neighbouring components' rings overlap, and parchment tone and illumination vary smoothly along a line.
- The ink term is also persistent, so the darkness persistence is not solely a background-ring artefact.
- Ink grey still depends on illumination, focus/blur, JPEG compression and stroke width (thin strokes are lighter through partial pixels). Its persistence is therefore **not specific to ink load**.

## 3. Reading
1. **Width:** no evidence of within-line serial structure (no persistence, no periodicity, no drift signature) in any of the six columns. If ink replenishment changed stroke width within a line, these measurements do not show it at component level.
2. **Darkness:** consistent short-range persistence plus slow within-line drift, in all six columns. This is compatible with gradual ink depletion along a line. It is equally compatible with illumination gradients across the photograph, local parchment tone, focus variation and compression, none of which this analysis separates.
3. **No periodic decline-and-reset signature** is visible in the ACFs. Autocorrelation cannot distinguish gradual thinning followed by abrupt recovery from the reverse. The representative traces show drifts and abrupt jumps in both directions, and no statistic of that asymmetry was computed.

## 4. Limitations
- **One photograph.** It is a JPEG composite with uncontrolled lighting. Darkness is in uncalibrated grey levels and is affected by blur and compression. There is no second source with grey levels.
- **Units.** Connected components are not letters, and their writing order is approximated by horizontal centre (overlaps and ligatures are possible). Segmentation was not reviewed against annotations.
- **Columns.** Six columns of 52–54; the results describe these columns only.
- **Reference bands.** The permutation null treats lines as independent and components within a line as exchangeable. Bands are reference envelopes, not confirmatory tests; no correction across columns, series and lags beyond the simultaneous band.
- **Adjustment.** The size/type model is linear and per column; type is the full-data k-means letter type.

## 5. Possible follow-up (not run)
- Separate illumination from ink: model B as a smooth 2-D surface per column and test whether ink-grey persistence remains after subtracting it.
- Look for asymmetric decline-and-reset sequences with a pre-specified statistic, e.g. the asymmetry of first differences within lines.
- Repeat on an independent, calibrated image if one becomes available.
- Place line breaks against word and verse boundaries, where a scribe would likely re-dip.

## 6. Files and reproduction
- **Figures:** `figures/acf_grid.{png,svg}`, `figures/pair_counts.{png,svg}`, `figures/representative_traces.{png,svg}`.
- **Tables:**
  - `components.csv`: every component with measurements, residuals, order and type.
  - `acf_by_lag.csv`, `acf_consistency.csv`, `acf_diagnostic_ink_vs_background.csv`, `adjustment_r2.csv`, `representative_lines.json`, `darkness_nan_counts.csv`.
- **Reproduce:** `OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 python code/component_acf.py` (about 35 s), then `python code/build_html.py`. The frozen column crops are needed and are not in the ZIP; their hashes are in `evidence/input_manifest_before.csv`.
