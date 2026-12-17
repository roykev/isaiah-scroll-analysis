# Figure and table audit: status (6 December 2026)

All checks were read-only. No model was refitted and no original output was changed. The evidence bundles, with their scripts, inputs and results, are kept outside this repository because they contain source imagery or unpublished material.

## Verified

| Item | What was verified | How |
|---|---|---|
| Fig 3 | The plotted matrix, PC1 and groups trace to `column_level_output/` from `pipeline/scroll.py` (sha256 `8f7f79b3…`). `np.corrcoef` and `PCA(1)` recomputed from `shape_frequencies.csv` match to within 4e-15, and Ward reproduces `frequency_group`. | Recomputed from the saved tables |
| Fig 4 | The plotting code reproduces the manuscript image pixel for pixel. Scores, smoothing and correlations match the saved tables. | Separate Fig 4 audit |
| Fig 5 | Width and shape curves equal component-weighted column means of the saved line values and cross-fitted scores (< 1e-9). Assignment strips equal the recorded cuts. The specimen retrieval reruns exactly. Every curve point, inset point and strip cell in the manuscript raster matches the data. The recovered builder (`manuscript_tools/fig5/`) reproduces the archived full-size figure outside the scroll strip. | Recomputation, pixel checks against the data, builder rerun |
| Figs 1, 2, 6; S1–S3 Figs | Exact image replay | Main audit |
| Table 1, Table 2 | Dataset counts; all nine cut locations, including matched Wikimedia (`runs/wikimedia_matched_*/results/cut_summary.csv`, cross-checked against `cut_curves.csv`) | Recomputation |
| S9.8 table | All six full-data scan dimensions (71/37, 75/36, 72/37) | Saved `feature_dimensions` and vector shapes |
| S2/S3 Tables (appearance models) | All fold ratios, column-weighted pooled ratios, mean ratios and folds improved, from `runs/followup_validation_*/photography/p3_width_prediction_folds.csv` (manifest-verified) | Recomputation, 57/57 checks |
| Prediction tables (S8) | 104 model rows and 624 fold ratios, recomputed from saved losses (< 4e-15); 1,456 printed cells | Main audit |

## Open

1. Fig 3: the original run left no environment record. A later run with the same code (`runs/isaiah_run_20261005T112916Z`) reproduced its headline numbers. The final composed Fig 3 image has not been compared.
2. Fig 5: the scroll-strip thumbnails were lost, and the export to the manuscript raster has not been reproduced. The caption doesn't mention the dotted lines at Columns 1, 29 and 50, and the artwork title differs from the caption title.
3. S5 Fig: the plotted distributions are not mapped to their permutation and bootstrap outputs. S6 is not rebuilt.
4. S7–S11 Figs: local redraws differ from the archived images. The numerical content is verified.
5. Reproducibility from a clean environment has not been tested. Several scripts keep absolute workspace paths.
6. Reuse terms for Zenodo-derived image crops in figures: permission requested, not yet resolved.

## Note added 17 December 2026: V18 submission materials

The entries above are kept as written on 6 December. `publication/v18/` adds S2 File of the V18 submission unchanged (69 files under its `SHA256SUMS.txt`, plus the manifest). The following checks ran on 17 December in disposable copies, each in a fresh Python 3.12 environment built from that folder's `requirements.txt`. No model was refitted and no reported result was changed.

- **Appearance analysis** (`publication/v18/appearance/`): `compare.py` and `verify.py` run from the supplied fold-specific targets, with no images needed. All 27 comparisons in `results/summary.csv` match the archived table, with identical counts of folds improved and a largest absolute difference of 5.6e-14. `verify.py` rechecks 936 component-weighted predictions (largest difference 3.2e-15). The image-dependent steps (`extract.py`, `validate.py`, `targets.py`) were not run.
- **Main figures** (`publication/v18/figures/`): run on the Wikimedia JPEG, whose SHA-256 matched the value in the S2 README. `extract.py` and `units.py` reproduce the column split, the three ink masks, the 30 selected components and the saved line and component counts for Columns 1, 10, 20, 29, 40 and 50. In the `figures.py` output, compared with the V18 TIFFs, Figs 3, 4 and 6 are pixel-identical. Figs 2 and 5 differ by at most one intensity level, in 3,088 and 84 pixels. In Fig 1, panel A's image pair and three arrows match. The only differences above rounding are in the 54-column thumbnail strip under the photograph (about 12,500 pixels), which is consistent with resampling of the small thumbnails. `PyMuPDF` is not pinned in `figures/requirements.txt`; version 2.2 was used.
- **Scope:** these checks rebuild figures from archived numerical tables, plus a partial rerun of image extraction (column split, masks, line counts for six columns). This is not a full image-to-results rerun and not an independent replication. Relevant to Open items: item 1 (Fig 3) now has a composed image that regenerates from the saved tables, but this is the V18 figure, not the original October export. Item 2 (Fig 5): the scroll strip is newly rendered from the JPEG; the original thumbnails remain lost. Item 5: clean-environment runs now cover these two V18 workflows only. Item 6 is unchanged.
