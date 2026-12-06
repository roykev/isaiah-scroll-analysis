# v002: single-line spacing context

Run `validation_stage3_v002_20261008T080424Z`, 8 October 2026; parent v001. Plan frozen before execution (`analysis_plan.md`). Exit status 0; 31 s wall clock (external), 136 s CPU, peak RSS 563 MB; no warnings. Frozen inputs unchanged.

## Features
For every line, spacing_above and spacing_below are the frozen adjacent-line centre-path separations (layout run), the same pair value serving both neighbours; normalised by the pair-level component height (median of the two lines' median heights, exported) and also kept in pixels. They are centre-to-centre spacings, not blank ink-to-ink gaps. Coverage: 1,548 Wikimedia lines, 1,496 with spacing above, 1,496 below, 1,444 with both; 1,502 / 1,450 / 1,450 / 1,398 for Zenodo. Missing values are first lines (no above) and last lines (no below); no pair lacked horizontal overlap or crossed. Primary rows: lines with both spacings; identical rows and component weights for every model in a comparison.

## Incremental value at line level (pooled paired ratios, normalised spacing; with spacing / without, same positional basis)

| Target | Source | A above: vs const / +linear / +smooth | B below | C both |
|---|---|---|---|---|
| Width | Wikimedia | 0.99 / 0.99 / 0.97 | 0.98 / 0.99 / 0.97 | 0.97 / 0.98 / 0.95 |
| Width | Zenodo | 0.97 / 1.00 / 1.01 | 0.98 / 1.00 / 1.01 | 0.96 / 1.00 / 1.02 |
| Raw-shape axis | Wikimedia | 1.02 / 1.01 / 1.00 | 1.02 / 1.01 / 1.00 | 1.03 / 1.02 / 1.00 |
| Raw-shape axis | Zenodo | 0.98 / 1.01 / 1.00 | 0.98 / 1.00 / 1.00 | 0.97 / 1.00 / 1.00 |
| Stroke-normalized axis | Wikimedia | 1.01 / 1.02 / 1.01 | 1.01 / 1.02 / 1.01 | 1.03 / 1.03 / 1.02 |
| Stroke-normalized axis | Zenodo | 1.00 / 1.01 / 1.01 | 1.00 / 1.01 / 1.01 | 1.00 / 1.02 / 1.02 |

Full per-fold values, raw-pixel variants and fold counts are in `spacing_lines/spacing_prediction_by_fold.csv` and `spacing_prediction_summary.csv`; the raw-pixel normalisation gives the same picture (`normalisation = px`).

## Reading
- Neither direction, nor both together, contributes reproducible information about line-level shape beyond position: every paired ratio for the shape targets is between 0.97 and 1.03, with folds split on either side of 1.
- For width the spacing predictors give a small, consistent improvement in the Wikimedia photograph (2–5%, 4–5 of 6 folds, largest with the smooth positional basis) and a small improvement over the constant in the Zenodo images (3–4%) that vanishes once position is in the model.
- This is conditional prediction of one image measurement from neighbouring image measurements, not prediction from position alone. The spacing measures are an adaptation of established interline-spacing layout measurements and are not claimed as new.
- Cross-source agreement is reported at column level only (layout run: spacing/height r = 0.82 over 52 columns, 0.77 and 0.85 within columns 1–24 and 31–54); no line-to-line comparison was made.
- Lines are not independent replicates; adjacent lines share their spacing measurement. Segmentation is unreviewed. Five-line blocks were not run.

## Conclusion
Local spacing context does not add information beyond position for the shape features in either source, and adds a few percent for stroke width in the photograph only. It does not reproduce or contradict the central split; it is a null result for the question asked.
