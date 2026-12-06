# Line-level pipeline, revision v4: change log

Date: 5 October 2026. Implements `isaiah_code_change_instructions.md`.

## Files

| File | Status |
|---|---|
| `scroll.py`, `scroll_lines.py` | Baseline, unchanged by this revision. `scroll_lines_v4.py` imports them. |
| `column_level_output/`, `line_level_output/` | Baseline outputs, unchanged. Read only to build the comparison table. |
| `scroll_lines_v4.py` | Revised pipeline. Writes to `line_level_output_v4/`. |
| `test_scroll_lines_v4.py` | Focused checks for the changed logic. Run with `python test_scroll_lines_v4.py`. |
| `line_level_output_v4/` | Revised outputs. Start from `MANIFEST.json`; provenance is in `run_metadata.json`. |

Script hashes, input hashes, configuration, seed and package versions are in `run_metadata.json`. The project is not under source control, so hashes stand in for a commit.

## What changed, by section of the instructions

**2. Held-out reference sides.** The full-data cut is no longer used anywhere in a label. A training cut is represented by the last retained line on side A and the first on side B. A held-out block entirely before the first is A, entirely after the second is B, and otherwise ambiguous. Ambiguous blocks keep their scores and predicted sides, are counted, and are excluded from accuracy. The rule is applied separately for each feature and vector variant. New exports: fold tables, and accuracy tables with `n_correct`, `n_evaluated`, `n_ambiguous`, `n_candidate_snippets`, `n_columns_too_short`, accuracy and coverage, overall and per column.

**3. Column cross-fitting.** For every held-out column the letter types (k-means), the residual PCA, the type-frequency standardisation and the stroke-width standardisation are fitted on the other 53 columns only. The cut, the two centroids and the scores follow within that fold's representation. Scores keep the same convention (about −1 and +1 at the two training centroids); each fold has its own representation. Regenerated from these: line trajectories, per-column scores, column-held-out window accuracy, the transition summary and the BIC fits on the score series.

**4. Thickness simulation.** Same computations and the same order of random draws as the baseline. The export now separates the value at the boundary from the maximum of the scan, gives each maximum its own location and distance from the boundary, and adds stretch length, units, components, dimensionality, calibration columns, the populations behind each width ratio, and component and line counts before and after. The real reference appears twice, labelled: at the column boundary after the column that contains the strongest raw-shape cut, and at the exact line cut. No ratio is exported as a share of signal explained. The figure plots boundary against boundary and maximum against maximum.

**5. Caches and provenance.** Each cache stores a signature: ordered crop names and SHA-256, threshold, ink spread, extraction, segmentation, descriptor and stroke-normalisation settings, a hash of the extraction code, and package versions. A cache is reused only if the signature matches; otherwise it is recomputed and the reason logged. Caches are written atomically. `run_metadata.json` records stage timings, cache hits and misses, total time through plots, and whether the run was clean. Image, columns, output and baseline paths are command-line arguments.

**6. Terminology and metadata.** "Stroke-normalized" replaces "thin" and "thickness-free" in every key and file. The statistic is called F-like and is calibrated by permutation only. File descriptions state how each width measure, the residual vectors, the scan units, the segmentation, the bootstrap and the seam test are actually computed. `component_accounting.csv` gives total, outside lines only, border only, both, and retained. The summary file is named `line_level_v4_summary.json`. JSON files contain nulls, never NaN.

## Checks

| Check | Result |
|---|---|
| Reference-side rule on synthetic brackets (before, after, bracketing, splitting) | Passed |
| Synthetic scroll: columns clearly before or after the shift get A or B; a bracketed column is ambiguous with predictions kept | Passed |
| Changing held-out feature values leaves the training representation, cut, centroids, side and ambiguity status unchanged; predictions change | Passed |
| Evaluated plus ambiguous equals candidate snippets, for every length | Passed (asserted in the run and in the test) |
| Held-out components entering any fit, over 548 audited fits | 0 |
| Unchanged configuration reuses its cache; changed crop, threshold, segmentation setting or crop order invalidates it | Passed |
| Strict JSON (no NaN literals) | Passed |
| Column-level baseline reproduced by the revised run | Yes |
| Reference values in section 7 of the instructions | All matched (components 50,834 / 3,231 / 285 / 87 / 47,405; 1,608 lines; scan maxima; 107 of 10,000 exceedances, p = 0.0107989; width splits) |

## What was rerun and what was retained

Everything was rerun in one clean run (368 seconds, no cache reused). Nothing is copied from the baseline outputs.

- **Unchanged computations, rerun with the same seed:** full-data cut scan, block permutation tests, bootstrap, further cuts, sensitivity, dropout, seam comparison, the simulation's scans. All 22 directly comparable metrics in `before_after_comparison.csv` are identical to the baseline.
- **Changed definitions, not directly comparable:** column-held-out scores and window accuracy, BIC fits on those scores, sheet-held-out snippet accuracy.

## What the revision changed in the results

- **Sheet-held-out snippets:** no sheet is ambiguous under the new rule, and every accuracy is identical to the baseline (raw shape 73.13%, 82.83%, 87.08% for 1, 5, 10 lines; coverage 100%). The full-data fallback in the baseline never decided a label.
- **Column-held-out windows:** two folds are ambiguous: column 25 for stroke-normalized shape and column 29 for stroke width. Raw shape has none. Raw-shape accuracy moves from 75.0 / 86.6 / 90.4% to 74.8 / 85.5 / 88.6% (1, 5, 10 lines). Stroke-normalized shape moves from 66.0 / 75.7 / 80.1% to 65.9 / 75.8 / 81.1% with 98% coverage.
- **Scores around the transition:** small shifts. Column 25 stays clearly on side A (raw −1.50), column 29 on side B (+1.25), columns 26–28 near zero (0.14, 0.30, −0.10). For stroke-normalized shape column 28 moves from −0.25 to +0.10 and column 29 from 1.13 to 1.66.
- **BIC on the raw-shape score series:** constant 1,593, trend 1,167, step 1,008, ramp 1,000, step plus ramp 982 (same ordering as before).
- **Simulation, now read correctly:** after the ink spread the raw-shape value at the artificial boundary rises from 4.37 to 6.68 and from 3.54 to 8.15; the real transition at its column boundary is 11.82. The maximum of the raw-shape scan in those stretches does not move to the artificial boundary (it stays 268 and 150 lines away) and barely changes (6.79 to 6.77; 8.18 to 8.25). The threshold perturbation reaches a width ratio of only about 1.00–1.02 against a target of 1.067.

## Statements in report v2 that these outputs supersede

- "It also produces a raw-shape 'break' 55–70% as large as the real one": this compared a boundary value with a maximum and read a ratio as a share. Replace with the boundary and maximum values above.
- "Inside each part (where no break was found)": the control stretches do contain internal structure in the shape scans.
- "A lower threshold (darker ink)" row: state that it did not reach the target width.
- "Thickness-free shape": use "stroke-normalized shape".
- Column-held-out window accuracies and per-column scores: use the v4 values with their coverage.

## Not done

- Stage-specific caches for the held-out fits: not needed, the folds take under a minute and a half.
- The extensions in section 8 of the instructions (dependence-aware models, sheet-aware model, calibrated change-point uncertainty, external validation, annotated segmentation) are left as proposed analyses.
- `scroll.py` was not modified; the wording about group counts is corrected in the v4 metadata only.
