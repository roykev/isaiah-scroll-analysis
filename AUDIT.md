# Figure and table audit: status (7 December 2026)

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
| S5 Fig | The original reproduces exactly in RGB. All five inputs match the `runs/isaiah_run_20261005T112916Z` manifest. Permutations: 0/10,000 exceedances for each feature (p = 1/10,001); the normalized-shape sheet grouping has 107 exceedances (p ≈ 0.0108). Observed maxima and cut markers match the saved scan curves. **Display issue:** the bootstrap bars cover Columns 20–34 only. That hides 3/1,000 normalized-shape resamples (Columns 8–9) and clips Column 20, so the panel totals 99.7%. The submission uses a full-range rendering with unchanged data (see below). | Replay and recomputation; independently rechecked against `bootstrap_cuts.csv` |
| Prediction tables (S8) | 104 model rows and 624 fold ratios, recomputed from saved losses (< 4e-15); 1,456 printed cells | Main audit |

## Updated checks: 7 December 2026

- S5: the revised submission uses the full 1–54 range, showing all 1,000 resamples, with unobscured p-value text and an explicit normalized-shape sheet-test label. Statistical data are unchanged. The lines-within-columns bootstrap scheme is not displayed; it has the same outlying cuts (Columns 8, 8 and 19), so any display of it needs the full range too. The rendering and caption are in the local submission package, which is not part of this repository.
- S6: newly rendered by `reproduce/render_supplement.py` from the two 54 × 54 consensus matrices. Matrix values, symmetry, diagonal, range and plotted arrays are checked (`reproduce/s6_plot_checks.json`). This is a new rendering, not an exact replay of the old layout.
- S7–S11: the replay is byte-identical to the submission rasters. Hashes of both sides are in `reproduce/supplement_replay_comparisons.json`. Earlier redraw differences are resolved.
- Clean installation: successful on a separate machine. On the author's machine, the pipeline test script passes four synthetic checks; the crop-dependent cache check is skipped (`reproduce/pipeline_test.log`). No full image-to-model run was attempted.
- Submission draft (not in this repository): the Fig 5 caption now matches its artwork title and explains the dotted markers at Columns 1, 29 and 50.

## Remaining limits and pre-submission work

1. Fig 3: the original run environment is unavailable. The revised figure is based on verified saved tables, with the scroll strip added. Later-run environment evidence is not an original environment record.
2. Fig 5: the archived builder reproduces the full-size figure outside the scroll strip. The original strip thumbnails and the final manuscript resizing/export history remain incompletely documented. Numerical curves, strips and component selection are verified.
3. Full image-to-results reproducibility remains untested; frozen historical scripts still contain absolute paths and require omitted inputs/caches.
4. Image-reuse permission remains pending. Do not interpret public download access as publication permission.
5. Final publication-size figure typography requires review. Current TIFF exports satisfy the checked file-format bounds, but typography is not certified.
6. No archival release or DOI has been created yet.
