# Plan — within-line autocorrelation of component width and ink darkness (v001; frozen before execution)

Written and hashed before any measurement in this folder was computed (2026-10-11 UTC). Exploratory and descriptive. The question is whether component-level width or darkness shows serial structure within text lines: persistence, periodic repetition, or slow drift. This is motivated by an ink-replenishment hypothesis. **Any replenishment interpretation is a hypothesis requiring follow-up.** No value, lag or pattern is a target. The manuscript is not modified.

## Source and columns
- **Source:** the Wikimedia colour composite photograph (full run `isaiah_run_20261005T112916Z`). Darkness needs grey levels; the Zenodo images are binarised, so they cannot be used.
- **Components:** the frozen retained components and their line assignment, letter type (`type_raw`, full-data fit) and width (`results/letter_features.csv.gz`).
- **Six preselected columns: 5, 14, 23, 32, 41, 50.**
  - Rule: evenly spaced over 1–54, c_i = 9·i − 4 for i = 1…6 (the centres of six equal 9-column blocks, rounded up). This gives two columns in each composite photographic strip (1–22, 23–37, 38–54).
  - All six are present in every source run. They were chosen before any width or darkness value was inspected; only component counts per column were looked at.
  - None is selected for being unusual. Column 23 is outside the 25–30 inspection region, and no column falls inside it.

## Measurements (per component, unsmoothed)
- **Width (primary): `stroke_px`**, the frozen value: twice the mean distance-transform value on the skeleton, in source pixels. Sensitivity: `stroke_rel` (frozen; ink ÷ skeleton on the size-normalised patch), reported in tables only.
- **Darkness (new measurement on frozen crops): local-background-adjusted ink darkness**, D = B − I.
  - Image: grey levels of the frozen column crop `columns/col_XX.png`, read as grayscale exactly as the pipeline does.
  - I = mean grey of the component's own ink pixels.
  - B = median grey of a local background ring: pixels within 8 px of the component's bounding box that are inside the parchment mask and not ink of any thresholded component (ink dilated by 2 px to exclude halo).
  - Higher D means darker ink relative to the adjacent parchment.
- **Masks:** re-derived with the frozen `extract_letters` steps (grayscale, parchment mask, adaptive threshold 25/12, 8-connected components, size filter). Each re-derived component must match the frozen component exactly on (x, y, w, h, area) and `stroke_px`; otherwise stop and report. Components without a valid background ring (fewer than 30 pixels) get D = NaN; they are reported, not imputed.

## Ordering and lags
- Within each line, components are ordered by horizontal centre **right to left** (Hebrew writing direction). Lag k = k components later in that order.
- Pairs never cross a line boundary. Lags 1–15; the number of contributing pairs is reported at every lag.
- Components are connected components, not letters: touching letters merge and broken letters split. Lag therefore approximates letter distance.

## Versions of each series
1. **Raw (line-centred):** the measurement minus its line mean. Removing between-line level differences is required for a within-line correlation.
2. **Size/type-adjusted (line-centred):** residual from an OLS fit, separately per column, of measurement ~ letter type (30-level `type_raw`) + log area + log w + log h. The residual is then line-centred.

"Broad trends" (column- and line-level drift) are removed by line-centring. **Within-line linear trends are not removed**, because a within-line decline is itself part of the hypothesis.

## Statistic and reference
- r(k) = Pearson correlation over all within-line pairs (e_i, e_{i+k}) of a column, plus the same pooled over the six columns.
- Reference band: a **within-line permutation null** that shuffles each line's values. It keeps the line-centring bias (about −1/(n−1)) and the line composition. 999 permutations per column × measure × version. Seeds come from `np.random.SeedSequence(20261011)` spawned in a fixed order.
- Outputs:
  - pointwise 2.5–97.5 % band;
  - simultaneous 95 % band (95th percentile of max_k |r_null(k) − mean_null(k)| over k = 1…15);
  - permutation p for lag 1 (two-sided around the null mean).
- Not modelled: dependence between lines, shared photographic or segmentation effects, and multiple testing across columns and measures beyond the simultaneous band. Read the bands as reference envelopes, not confirmatory tests.

## Consistency across columns
- r(1)…r(15) are tabulated per column.
- Reported per column and measure: sign and band status at lag 1; lags outside the simultaneous band; any lags k ≥ 2 above the pointwise band that recur at multiples of k (periodic signature).
- Descriptive comparison only; no heterogeneity test.

## Representative traces
- Per column, one line chosen by rule: the line whose component count is closest to the column median (ties go to the lower line number).
- Plotted in writing order, unsmoothed: raw width, adjusted width, raw darkness, adjusted darkness.
- For visual inspection of decline-and-reset sequences only. Autocorrelation cannot tell gradual-thinning-then-abrupt-recovery from the reverse sequence, and no statistic of that asymmetry is computed here.

## Checks
- Exact component matching; one-to-one joins.
- Lines and pairs counted; no pair across lines.
- NaN darkness reported.
- Permutation reproducibility (seeded).
- Frozen inputs unchanged (manifest and whole-tree snapshot).

## Outputs
- Component table, ACF table with pair counts and bands, consistency table, traces table.
- Figures in PNG/SVG; report.md and a self-contained HTML report.
- Code, config, metadata, timings; review ZIP with SHA-256. No imagery in the ZIP: crops are referenced by hash.

## Deviations
(appended after execution; the frozen text is evidence/analysis_plan_as_frozen.md, sha256 a91568f6…)
1. **Diagnostic added after the first run:** ACF of the two darkness terms separately (ink grey I and background B, raw line-centred, the same permutation bands). Reason: overlapping background rings could mechanically correlate D. Seeds are spawned after the 42 planned children, so the planned series are byte-identical to the first run (checked: `tables/acf_by_lag.csv` identical).
2. **Periodicity criterion.** The planned flag (k and 2k both above the pointwise band) is also triggered by monotone decay. A local-peak criterion was added after the first run: k ≥ 2, above the pointwise band, and greater than r(k−1) and ≥ r(k+1). Both are reported; only the local-peak one is used in the reading.
3. **Trace figure x-labels** were shortened after visual inspection; the rerun gave identical tables.
4. **HTML builder** was copied from line_measurement_profiles_v001 and adapted.
