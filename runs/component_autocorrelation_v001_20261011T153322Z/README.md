# component_autocorrelation_v001_20261011T153322Z

Within-line autocorrelation of unsmoothed component-level **width** and **local-background-adjusted ink darkness**. Wikimedia photograph, six preselected columns (5, 14, 23, 32, 41, 50). Raw and size/type-adjusted series, lag-wise pair counts, within-line permutation bands, and representative traces. Exploratory; any ink-replenishment reading is a hypothesis requiring follow-up. The manuscript was not modified.

Start with `report.html` (self-contained) or `report.md`.

| Path | Content |
|---|---|
| `figures/acf_grid.*`, `pair_counts.*`, `representative_traces.*` | Figures (PNG + SVG) |
| `tables/components.csv` | Every component: frozen measurements, re-derived darkness (I, B, D), residuals, writing order |
| `tables/acf_by_lag.csv` | r(k), pair counts, null mean, pointwise and simultaneous bands per column/pooled × measure × version |
| `tables/acf_consistency.csv` | Per-series summary: lag-1 r and p, lags outside bands, periodicity flags |
| `tables/acf_diagnostic_ink_vs_background.csv` | Diagnostic: ACF of the ink-grey and background terms separately |
| `tables/adjustment_r2.csv`, `representative_lines.json`, `darkness_nan_counts.csv` | Supporting tables |
| `code/component_acf.py`, `code/build_html.py`, `config/config.json` | Executed code and settings |
| `analysis_plan.md` | Frozen before execution (frozen text in `evidence/analysis_plan_as_frozen.md`, sha256 a91568f6…), deviations appended |
| `run_metadata.json`, `evidence/` | Timestamps, timings, environment, seeds, validation checks, input manifests before/after, whole-tree integrity, logs, output manifest |

**Not in the ZIP (by reference, hashed in `evidence/input_manifest_before.csv`):** the frozen column crops `isaiah_run…/columns/col_{05,14,23,32,41,50}.png` (derived from the Wikimedia image), `letter_features.csv.gz`, and the feature cache (used only for its crop-hash signature). They are needed only to recompute; all plotted values are in `tables/`.
