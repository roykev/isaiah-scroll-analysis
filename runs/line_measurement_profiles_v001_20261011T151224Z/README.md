# line_measurement_profiles_v001_20261011T151224Z

Descriptive three-panel charts of line-level measurements along the Great Isaiah Scroll: relative stroke width, raw-shape score and stroke-normalised-shape score. There is one complete figure set per source, built from frozen outputs. The manuscript and supplement were not modified, and the reverse position-prediction experiment is not included.

**Start with `report.html`** (self-contained, all figures embedded) or `report.md`.

| Path | Content |
|---|---|
| `figures/wikimedia_matched_{full_range,zoom_columns_25_30}.{png,svg}` | Wikimedia matched, 52 columns / 1,548 lines |
| `figures/zenodo_cleaned_{full_range,zoom_columns_25_30}.{png,svg}` | Zenodo cleaned, 52 columns / 1,502 lines |
| `figures/wikimedia_full_54_optional_*` | Optional, separately labelled: Wikimedia full, 54 columns / 1,608 lines |
| `tables/line_measurements_{wikimedia_matched,zenodo_cleaned,wikimedia_full_54_optional}.csv` | Plotted data. Fields: source, run_id, physical_column, line_in_column (1-based), global_line_index (0-based frozen `global_line`), n_components, relative_width, raw_shape_score, normalized_shape_score, and the three *_moving_mean_5 fields |
| `tables/projection_axes.json` | Per source and family: dimension, cut, F, part sizes, axis norm |
| `tables/column_summary_comparison.csv`, `fulldata_vs_heldout_line_scores.csv`, `nonfinite_and_blank_counts.csv` | Comparisons with existing summaries; missing/blank counts |
| `code/line_profiles.py`, `code/plotting.py`, `code/build_html.py`, `code/redraw_from_csv.py` | Executed code |
| `config/config.json` | All settings |
| `analysis_plan.md` | Plan frozen before execution, with deviations appended (frozen text: `evidence/analysis_plan_as_frozen.md`, sha256 033c7e9d…) |
| `run_metadata.json`, `evidence/` | Timestamps, timings, environment, package versions, 58 validation checks, input manifests before/after, whole-tree integrity, console logs, output manifest |

**Key points**
- Shape scores are **full-data descriptive projections** on one fixed between-part axis per shape family per source, not held-out targets. No fold-specific or leave-column-out scores are plotted. Axes are never transferred between sources; line indices and score scales are not comparable between sources.
- **Wikimedia matched shape representation:** not frozen by the original run. At the user's direction it was re-executed deterministically from the frozen cache with the frozen code, seed and package versions. It was verified exactly against the frozen type labels (45,657 components, both families) and the frozen scan statistics and cuts. Zenodo and Wikimedia-54 use frozen vectors.
- **Optional fold-grouped figure:** not produced. No exact training-only line-level targets are exported.

**Reproduce:** from this folder with the parent runs at `../`, run `python code/line_profiles.py`, then `python code/build_html.py`. To redraw the figures from the exported CSVs only, run `python code/redraw_from_csv.py` (pixel-identical).

**Not in the ZIP (dependencies, by reference with SHA-256 in `evidence/input_manifest_before.csv`):**
- `isaiah_run_20261005T112916Z/results/cache/letters_c12.npz` (feature cache, 47 MB; contains letter patches derived from the source image).
- `zenodo_isaiah…/results/component_shape_vectors_binet_cleaned.npz` and `component_features.csv.gz`.
- `isaiah_run…/results/letter_vectors.npz` and `letter_features.csv.gz`.
- The line and cut tables of the three runs.
- All source imagery: the Wikimedia JPEG and the Zenodo BiNet images, whose dataset terms forbid redistribution.

These are needed only to recompute the measurements, not to redraw the figures.
