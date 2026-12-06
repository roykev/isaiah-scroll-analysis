# Line-level measurements along the Great Isaiah Scroll — descriptive profiles (v001)

Run `line_measurement_profiles_v001_20261011T151224Z`. This is a descriptive visualisation of existing line-level measurements. There is no new analysis of position, no test, and no prediction. The manuscript and supplement were not modified. The reverse position-prediction experiment is not part of this work.

## 1. Figure sets
| Set | Source run | Columns / lines | Figures |
|---|---|---|---|
| **Wikimedia matched** (primary Wikimedia) | `wikimedia_matched_20261005T150210Z` | 52 / 1,548 (16, 46 absent) | `figures/wikimedia_matched_full_range.{png,svg}`, `…_zoom_columns_25_30.{png,svg}` |
| **Zenodo cleaned** | `zenodo_isaiah_20261005T142538Z`, variant `binet_cleaned` | 52 / 1,502 (16, 46 absent) | `figures/zenodo_cleaned_full_range.{png,svg}`, `…_zoom_columns_25_30.{png,svg}` |
| Optional: Wikimedia full | `isaiah_run_20261005T112916Z` | 54 / 1,608 | `figures/wikimedia_full_54_optional_*` (labelled OPTIONAL; not column-matched to Zenodo) |

Panel order, colours and labelling are identical across sets. Each set uses only its own representation and its own fitted axes. **Line indices are not registered between sources:** line *k* in one source is not line *k* in the other, and segmentation differs. **Score scales are not comparable between sources,** because each axis is defined within its own representation.

## 2. Measurement definitions

**Relative stroke width** (`relative_width`; frozen field `stroke_width_rel`)
- Per component, `stroke_rel` = ink pixel count ÷ skeleton pixel count of the component's size-normalised 32 × 32 patch (`scroll.thin_patches`). This is a thickness in units of the normalised patch, not source pixels, and is dimensionless across sources.
- Per line, the unweighted mean of `stroke_rel` over the line's retained components (not border-touching, assigned to a text line).
- Equal to the frozen export to ≤ 1e-12.
- Not standardised.

**Raw-shape score / stroke-normalised-shape score** (`raw_shape_score`, `normalized_shape_score`)
- *Representation.* Each source's own full-data representation: 30 MiniBatchKMeans letter types, then each component's deviation from its type centre, then whitened PCA keeping 80 % of the variance.
  - Raw shape uses HOG of the binarised letter.
  - Stroke-normalised shape uses HOG of the skeleton redrawn at a fixed 3-px width.
  - Dimensions: Wikimedia matched 71 / 37; Zenodo 75 / 36; Wikimedia full 72 / 37.
- *Line vector.* z_l = mean of the line's component vectors.
- *Fixed axis.* The full-data strongest single cut (archived `strongest_cut` on 1-line units with `margin_for`) splits the lines into parts A and B. m_A and m_B are the component-weighted part means, and the axis is m_B − m_A.
- *Score.* score_l = 2·(z_l − (m_A + m_B)/2)·(m_B − m_A) / ‖m_B − m_A‖². The two part means sit at −1 and +1, the dotted reference lines.
- This is the convention of the frozen `cross_fitted_axis`, applied once with all lines: **one fixed axis per shape family per source.** These are **full-data descriptive projections**, not held-out prediction targets.
- No fold-specific or leave-column-out scores are used in any curve. The exported `column_held_out_score_*` fields were not plotted.

| Source | Family | Cut (last line A \| first line B) | F-like max | Components A / B |
|---|---|---|---|---|
| Wikimedia matched | raw | 25:32 \| 26:1 | 19.72 | 20,988 / 24,669 |
| Wikimedia matched | stroke-norm | 25:32 \| 26:1 | 11.47 | 20,988 / 24,669 |
| Zenodo cleaned | raw | 29:14 \| 29:15 | 20.04 | 21,717 / 20,299 |
| Zenodo cleaned | stroke-norm | 29:17 \| 29:18 | 18.37 | 21,802 / 20,214 |
| Wikimedia full (opt.) | raw | 26:27 \| 26:28 | 19.49 | 22,576 / 24,829 |
| Wikimedia full (opt.) | stroke-norm | 25:32 \| 26:1 | 12.39 | 21,890 / 25,515 |

All cuts and F values reproduce the frozen `cut_summary.csv` / `cut_by_window.csv` (rtol 1e-9). Details: `tables/projection_axes.json`.

**Moving mean** (`*_moving_mean_5`): centred five-line mean within one physical column. It requires five lines and is blank otherwise: two lines at each column edge, and whole columns shorter than five lines. It is unweighted and descriptive, and is never computed or drawn across a column boundary or a missing column.

## 3. Source identity of the shape representations
- **Zenodo cleaned:** frozen full-data vectors `results/component_shape_vectors_binet_cleaned.npz`, joined one-to-one to `component_features.csv.gz` by `component_id`.
- **Wikimedia full (optional):** frozen full-data vectors `results/letter_vectors.npz`, aligned row-for-row with `letter_features.csv.gz` (`global_line` identical).
- **Wikimedia matched: deterministic re-execution, by the user's decision.** The matched run did not save its full-data representation; only fold-specific held-out scores were exported. The frozen fitting code (`scroll_lines.fit_letter_model`; MiniBatchKMeans `random_state = 0`, `n_init = 3`, `batch_size = 4096`; PCA 80 % whitened) was re-executed on the frozen feature cache (`isaiah_run…/results/cache/letters_c12.npz`; SHA-256 equal to the hash recorded as consumed by the matched run). It used the 52-column subset exactly as `matched_run.py` does, in an identical package environment (Python 3.12.9, numpy 2.4.6, scikit-learn 1.6.1, scipy 1.15.2) with default threading as originally used. It was accepted only after these checks passed:
  - every one of 45,657 components has the frozen `type_raw` and `type_stroke_normalized` labels;
  - `global_line` is identical;
  - `stroke_rel` agrees to ≤ 1.8e-15 (CSV text round-trip);
  - the scan F-like maximum and cut location for width, raw shape and stroke-normalised shape equal the frozen `cut_summary.csv` (rtol 1e-9).

## 4. Validation (58 checks, all passed; `evidence/validation_checks.json`)
- **Line structure:** unique line identifiers; strictly increasing physical order (column, line); expected line counts and column coverage (1,548 / 52; 1,502 / 52; 1,608 / 54); columns 16 and 46 absent in both matched sets.
- **Joins:** line table equal to the frozen `line_features.csv` (column, line, global line). Per-line component counts equal the frozen `n_components`; width equals the frozen `stroke_width_rel`.
- **No silent changes:** no line removed or duplicated; no non-finite values in any measurement (`tables/nonfinite_and_blank_counts.csv`); no imputation.
- **Moving means:** blanks are 208 / 208 / 216 per field, all at column edges. Every finite moving mean has two lines on each side in the same column.
- **Full vs zoom:** both figures use identical arrays. The zoom uses the full figure's y-limits, and all points lie inside them.
- **Column summaries** (`tables/column_summary_comparison.csv`):
  - Width reproduced exactly (max |Δ| = 0) against comparison_v2 `per_column_side_by_side.csv` for all three sets, and against the full run's `column_summary.csv`.
  - Shape: existing column scores are **column cross-fitted** (each column scored on an axis fitted without it), a different definition. They are not expected to match and were not forced. Column means of the full-data scores correlate 0.97–0.99 with them (max |Δ| 0.43–0.87).
  - At line level, full-data vs column-held-out scores correlate 0.86–0.96 (`tables/fulldata_vs_heldout_line_scores.csv`).
- **Frozen inputs unchanged:** 25 input files hashed before and after. The whole `runs/` tree was hashed before the task and after packaging (`evidence/runs_tree_integrity.txt`). No bytecode was written into frozen code folders.

## 5. Optional fold-grouped figure: not produced
Exact training-only line-level evaluation targets are not exported anywhere. Stage-3 v001 and the follow-up export fold-level losses only. Building them would require refitting per fold, so no fold-grouped figure was made. The `column_held_out_score_*` fields are leave-one-column-out projections (52 different axes) and were not used.

## 6. What the figures show (descriptive; numbers are column means of the exported line values)
- **Stroke width.** Lines scatter widely within columns: median within-column SD is 0.34 (Wikimedia matched) and 0.47 (Zenodo cleaned).
  - Wikimedia matched: the mean of Columns 1–24 is 4.67 and of Columns 31–54 is 4.99. The rise is uneven, with no single-column step: Columns 29–30 are 4.98–5.05, then Columns 31–32 are 4.86 and 4.77.
  - Zenodo cleaned: 5.22 rising to 5.80, with a visible step at Column 30 (Column 29 is 5.31, Column 30 is 6.05).
- **Shape scores.** In both sources the half means are about −1 and +1, as the axis construction implies.
  - Wikimedia matched raw shape by column, 25 to 29: −1.59, 0.19, 0.56, 0.03, 1.49. Columns 26–28 lie between the two levels.
  - Zenodo cleaned raw shape: Columns 25–28 are −1.84 to −0.76, Column 29 is −0.48 (its cut falls inside this column), Column 30 is 1.50.
  - Stroke-normalised scores follow the same columns with larger scatter: median within-column SD is 1.98 (Wikimedia) and 1.54 (Zenodo), against 1.2 and 1.1 for raw shape.
  - **By construction, each axis is the direction that best separates the two sides of that source's own full-data cut.** A shift at the cut location is therefore partly built into the display and is not independent evidence of a transition.
  - The form of any change (abrupt or gradual) cannot be read from these plots.
- The Zenodo and Wikimedia curves are not aligned line-for-line and their score scales differ, so compare them only qualitatively, by physical column.

## 7. Limitations
- Lines are dependent observations: neighbouring lines share column, sheet, scribe context, photograph region and segmentation behaviour. The moving mean is a descriptive smoother, not an estimate with uncertainty.
- The full-data axes use all lines, including those being displayed. They are not held-out quantities, and the cut that defines them was chosen to maximise between-part separation (selection is built in).
- Measurements depend on binarisation, segmentation (unreviewed; no reference annotations) and stroke normalisation. None of these isolates historical causes. Appearance of the photograph (brightness, contrast) co-varies with width along the Wikimedia image.
- The Wikimedia-matched shape representation is a verified re-execution, not a stored artefact. Agreement is exact on type labels and scan statistics, but the PCA basis itself was not stored originally and cannot be compared directly.
- The two sources' photographic independence is not documented. The sheet map is unverified and not used here.

## 8. Reproduce
From this folder with the parent runs at `../`:
- `python code/line_profiles.py` (≈ 6 s; default threads)
- `python code/build_html.py`

To redraw the figures from this folder alone, with no parent runs, caches or imagery: `python code/redraw_from_csv.py`. It reads `tables/line_measurements_*.csv` and gives pixel-identical PNGs.

Inputs and hashes: `evidence/input_manifest_before.csv`.
