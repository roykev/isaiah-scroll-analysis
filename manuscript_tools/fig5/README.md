# Fig 5 builder

`build_unified.py` is the recovered script that assembles manuscript Fig 5 ("Visual measurements, spatial trajectories and positional parts"). Its output is `unified_central_figure.png`, which `../visual_sources/recovered/integrate_unified.py` copies into the article. It is kept unchanged (sha256 `0ce8d714…`).

Inputs, under the original workspace root `R`:

| Input | Where to find it in this repository |
|---|---|
| `evidence_map_inputs/isaiah_figures/data/per_column_side_by_side.csv` | `runs/comparison_v2_20261005T150752Z/per_column_side_by_side.csv` (byte-identical) |
| `deliverables/fig6_regional_preview/selection_provenance.csv` | `manuscript_tools/visual_sources/recovered/regional_example_selection.csv` (byte-identical) |
| frozen `scroll.py`, `scroll_lines.py` | `runs/isaiah_run_20261005T112916Z/code/` |
| column crops `col_01/29/50.png` | not included (source imagery); regenerate from the Wikimedia photograph, see `data/README.md` |
| scroll-strip thumbnails `deliverables/visual_series/assets/thumb_XX.png` | **lost**; not recoverable |

Verification (6 Dec 2026, path-adapted copy, no model fitting): the output matched the archived full-size figure (2720×3230) pixel for pixel outside the scroll-strip region. Within that region, column crops replaced the lost thumbnails. The final export to the manuscript's 1724×2048 raster has not been reproduced. See `AUDIT.md`.
