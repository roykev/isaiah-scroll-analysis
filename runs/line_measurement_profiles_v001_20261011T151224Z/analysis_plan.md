# Plan — line measurement profiles v001 (descriptive visualisation; frozen before execution)

Written and hashed before any code in this folder ran (2026-10-11 UTC). This is a descriptive visualisation of existing line-level measurements. It does not change the manuscript and does not include the reverse position-prediction experiment. No statistical value, location or pattern is a target.

## Sources (one complete figure set each; no transfer of axes between sources)
| Set | Run | Expected | Representation used for shape scores |
|---|---|---|---|
| A. Wikimedia matched (primary Wikimedia) | `wikimedia_matched_20261005T150210Z` | 52 columns, 1,548 lines | **Not frozen** (only fold-specific held-out scores were exported). Per the user's decision: deterministic **re-execution** of the frozen fitting code on the frozen HOG cache, accepted only after verification (below); otherwise stop and report. |
| B. Zenodo cleaned | `zenodo_isaiah_20261005T142538Z` (variant `binet_cleaned`) | 52 columns, 1,502 lines | Frozen full-data vectors `results/component_shape_vectors_binet_cleaned.npz` (raw 75 d, stroke-normalised 36 d) |
| C. Wikimedia full, 54 columns (optional, labelled separately) | `isaiah_run_20261005T112916Z` | 54 columns, 1,608 lines | Frozen full-data vectors `results/letter_vectors.npz` (72 d / 37 d) |

## Measurements (per line; no PC1, predicted column, cluster label or model prediction)
1. **Relative stroke width**: the exported `stroke_width_rel`, which is the unweighted mean over the line's retained components of `stroke_rel`. Its definition is read from frozen code and documented. It is checked against the component tables by recomputation.
2. **Raw-shape score** and 3. **stroke-normalised-shape score**: the full-data descriptive projection in each source's own full-data representation.
   - Line mean vector z_l = component mean of the shape vectors.
   - The full-data strongest cut (1-line units, archived `strongest_cut` with `margin_for`) defines parts A and B.
   - m_A and m_B are the component-weighted means of the parts; the axis is m_B − m_A.
   - score_l = 2·(z_l − (m_A + m_B)/2)·axis / |axis|², the convention of the frozen `cross_fitted_axis`, so that about −1 and +1 sit at the two part means.
   - **One fixed axis per shape family per source, computed on all lines.** These are full-data descriptive projections, not held-out targets. Fold-specific or leave-column-out scores are not used in any curve.

## Verification (stop if any fails)
- **Set A re-execution** (frozen `scroll_lines.fit_letter_model`, seed 0 from the run config, 52-column subset exactly as in `matched_run.py`, frozen cache signature-verified, default threading as in the original run). Requirements:
  - k-means type labels equal the frozen `type_raw` and `type_stroke_normalized` in `component_features.csv.gz` for every component.
  - `stroke_rel` is identical.
  - Recomputed 1-line `F_like_max` and cut location equal `cut_summary.csv` (rtol 1e-9) for all three features.
- **Sets B and C:** the recomputed scan `F_like_max` and cut equal the frozen `cut_summary.csv` (B) or `cut_by_window.csv` window 1 (C).
- **All sets:**
  - Line identifiers unique; physical order; expected line counts and columns.
  - Joins component↔vector↔line are one-to-one, with counts equal to the exported `n_components`.
  - Non-finite values reported, not imputed.
  - No line dropped or duplicated.
  - Moving means never cross a column boundary.
  - Zoom figures use the same arrays as the full figures.
  - Width column means reproduce existing column summaries where definitions match; differences are explained, not forced.
  - All frozen inputs are unchanged (input manifest before/after, plus a whole `runs/` tree snapshot).

## Display
- Per source: (i) full range, three vertically aligned panels sharing x = sequential line index; (ii) zoom on Columns 25–30.
- Points: small, semi-transparent, every retained line.
- Line: centred five-line moving mean within each column, requiring 5 finite values; blank otherwise.
- Column boundaries: subtle vertical lines. Top axis: sparse physical column labels. Missing columns 16 and 46 (sets A and B): visible markers.
- Columns 25–30 lightly shaded and labelled "inspection region (not an uncertainty interval)".
- Independent y-scales, not standardised. Zoom keeps the full-range y-limits of the same source.
- Identical panel order, colours and labelling across sources. Line indices are not registered between sources, and score scales are not comparable between sources.
- Outputs: PNG + SVG, plus a self-contained HTML report with embedded figures.

## Optional fold-grouped figure
Only if exact training-only line-level evaluation targets exist. Stage-3 exports contain fold losses only, so this is expected to be reported as unavailable, not built.

## Seeds / threads
- Seed 0 (frozen run config), used only by the Set A re-execution of MiniBatchKMeans/PCA.
- No other randomness.
- Default threading for the Set A refit (as the original run); the rest is single-threaded.

## Deviations
(appended after execution; the frozen plan is evidence/analysis_plan_as_frozen.md, sha256 033c7e9d…)
1. **First run stopped** at the check "A stroke_rel identical to frozen". The cached values differ from the frozen CSV by at most 1.8e-15 in 3,479 of 45,657 components (last-digit CSV text round-trip). The check was changed to max |Δ| ≤ 1e-12 with the value reported. That log is kept as `evidence/console_log_run1_failed_stroke_rel_identity.txt`. All type-label checks had already passed.
2. **Figure layout** was revised twice after visual inspection; values were unchanged and the full script was rerun each time:
   - the inspection-region label moved inside the panel;
   - missing-column labels moved to the top panel;
   - the legend moved below the panels;
   - zoom tick labels set to lines 1/10/20/30, omitting labels within 3 lines of a column end;
   - zoom x-limits set to exactly Columns 25–30;
   - the zoom title wrapped.
3. **HTML** is built by a small in-folder converter (`code/build_html.py`), because no markdown package is installed; nothing was installed.
4. **Descriptive statements** in report §6 were checked against column means and SDs computed from the exported CSVs. That was a read-only, ad-hoc computation, recorded here; its numbers are quoted in §6.
5. **Plotting moved to `code/plotting.py`**, shared with a new `code/redraw_from_csv.py`. The redraw script reproduces all six PNGs pixel-identically from the exported CSVs alone (`evidence/redraw_from_csv_check.txt`). The main script was rerun after the refactor, with 58/58 checks.
