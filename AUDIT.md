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
| S5 Fig | The original reproduces exactly in RGB. All five inputs match the `runs/isaiah_run_20261005T112916Z` manifest. Permutations: 0/10,000 exceedances for each feature (p = 1/10,001); the normalized-shape sheet grouping has 107 exceedances (p ≈ 0.0108). Observed maxima and cut markers match the saved scan curves. **Display issue:** the bootstrap bars cover Columns 20–34 only. That hides 3/1,000 normalized-shape resamples (Columns 8–9) and clips Column 20, so the panel totals 99.7%. A full-range corrected rendering with unchanged data is proposed. | Replay and recomputation; independently rechecked against `bootstrap_cuts.csv` |
| Prediction tables (S8) | 104 model rows and 624 fold ratios, recomputed from saved losses (< 4e-15); 1,456 printed cells | Main audit |

## Open

1. Fig 3: the original run left no environment record. A later run with the same code (`runs/isaiah_run_20261005T112916Z`) reproduced its headline numbers. The final composed Fig 3 image has not been compared.
2. Fig 5: the scroll-strip thumbnails were lost, and the export to the manuscript raster has not been reproduced. The caption doesn't mention the dotted lines at Columns 1, 29 and 50, and the artwork title differs from the caption title.
3. S5 Fig: decide whether to replace it with the full-range version and add the suggested caption note. The lines-within-columns bootstrap scheme, which S5 doesn't show, has the same tail (Columns 8, 8 and 19); any display of it needs the full range too. S6 is not rebuilt.
4. S7–S11 Figs: local redraws differ from the archived images. The numerical content is verified.
5. Reproducibility from a clean environment has not been tested. Several scripts keep absolute workspace paths.
6. Reuse terms for Zenodo-derived image crops in figures: permission requested, not yet resolved.
