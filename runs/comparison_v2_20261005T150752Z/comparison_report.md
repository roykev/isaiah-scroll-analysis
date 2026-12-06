# Corrected comparison with a matched-column Wikimedia run

Written 5 October 2026. This supersedes the report in `comparison_20261005T144748Z` (kept unchanged). It is a post-freeze sensitivity analysis designed after a disagreement between two runs had been seen; everything in it is exploratory.

| Label | Run folder | Fitted columns | Lines | Components |
|---|---|---|---|---|
| Wikimedia full | `isaiah_run_20261005T112916Z` | 54 | 1,608 | 47,405 |
| Wikimedia matched | `wikimedia_matched_20261005T150210Z` | 52 (without 16, 46) | 1,548 | 45,657 |
| Zenodo cleaned | `zenodo_isaiah_20261005T142538Z` | 52 | 1,502 | 42,016 |

The matched run uses the identical per-component measurements of the full run for its 52 columns and refits every learned quantity. Equal column coverage does not mean identical pixels, segmentation, component populations or fitted feature spaces: each run has its own representation, so scores and F-like values are compared by location, sign, rank and correlation only.

## Short factual summary

1. **Missing-value corrections changed nothing.** The line tables of all runs contain no nonfinite score, width or weight (audit: 0 of 6,238 line records). The imputation code in the first comparison never acted on a value, and every recomputed correlation equals the earlier one.
2. **Removing columns 16 and 46 has a negligible effect on the Wikimedia estimates, and does not move them towards the Zenodo estimates.** The disagreement about where the strongest separation lies remains.
3. **Unresolved:** why the Wikimedia scans peak at boundaries 25|26 to 28|29 while the Zenodo cleaned scans peak inside column 29; and how much of the per-column agreement is more than the shared broad trend.
4. **Supportable now:** both sources show a separation between the two halves of the scroll under the single-split scan, with the strongest split somewhere from the end of column 25 to the end of column 29, exceeding the block-permutation null in both. Not supportable: a specific line, a cross-source "transition zone", or any statement about physical overlap of intervals between sources.

## 1. Effect of the missing-value corrections

- `missing_value_audit.csv`: no nonfinite value and no invalid weight in any source, measure or column.
- `comparison_corrections.csv`: all 24 recomputed Pearson and Spearman values are identical to the first comparison.
- An ambiguous fold is not a missing score: the six ambiguous column folds all have valid scores, and they are included in per-column means.
- The code no longer imputes; a future missing value would be excluded, counted and reported.

## 2. Wikimedia full against Wikimedia matched

Both runs share one segmentation, so their line numbers are the same physical lines.

| Representation | Full (54): last line before \| first after | Matched (52) | F-like maximum, full / matched |
|---|---|---|---|
| Stroke width | 29:1 \| 29:2 | 29:1 \| 29:2 | 371.2 / 358.1 |
| Raw shape | 26:27 \| 26:28 | 25:32 \| 26:1 | 19.5 / 19.7 |
| Stroke-normalized shape | 25:32 \| 26:1 | 25:32 \| 26:1 | 12.4 / 11.5 |

- Stroke-width and stroke-normalized cuts are unchanged. The raw-shape cut moves by 27 lines, from inside column 26 to the boundary before it. In the full run that boundary already stood at 0.99 of the maximum, so this is a move along a flat top.
- Per-column scores correlate at 1.000 (width), 0.992 (raw shape) and 0.978 (stroke-normalized). Signs differ in one column for raw shape (26) and four for stroke-normalized (13, 14, 15, 21).
- Boundary curves correlate at 0.98–1.00, with the same best boundary for each representation.
- The admissible range is unchanged (margin 179 lines; first and last admissible cut 7:4 and 48:13).
- Column-held-out agreement changes by at most 1.3 points (for example raw shape, ten lines: 88.6% to 89.7%).
- Permutation tests: no exceedance with column blocks in either run. With sheet blocks the matched run has 0, 2 and 56 exceedances of 10,000 (width, raw, stroke-normalized), against 0, 0 and 107 in the full run. Holm over the six tests of the supplemental family: 0.0006 for five and 0.0057 for stroke-normalized with sheet blocks. The adjustment does not remove the exploratory status of this run.
- **One instability.** Sheet-held-out agreement for raw shape drops (ten lines: 87.1% to 81.1%). It comes from a single fold: with sheet 7 (columns 23–25) held out, the matched run's training cut falls at 22:22 instead of 26:27, so those three columns get the opposite reference side and score 0–32% agreement. The estimated split is therefore sensitive to which sheet is left out near the transition.

## 3. Wikimedia against Zenodo cleaned

### Cut locations (each in its own source's line numbering)

| Representation | Wikimedia full | Wikimedia matched | Zenodo cleaned |
|---|---|---|---|
| Stroke width | 29:1 \| 29:2 | 29:1 \| 29:2 | 29:18 \| 29:19 |
| Raw shape | 26:27 \| 26:28 | 25:32 \| 26:1 | 29:14 \| 29:15 |
| Stroke-normalized shape | 25:32 \| 26:1 | 25:32 \| 26:1 | 29:17 \| 29:18 |

No cut bridges a missing column. Conditional bootstrap intervals (components within lines), each in its own numbering:

| Representation | Wikimedia full | Wikimedia matched | Zenodo cleaned |
|---|---|---|---|
| Stroke width | 26:22 – 29:18 | 26:21 – 29:18 | 29:15 – 29:30 |
| Raw shape | 25:32 – 29:2 | 25:32 – 28:31 | 29:9 – 29:28 |
| Stroke-normalized shape | 25:27 – 29:2 | 25:30 – 27:19 | 28:22 – 29:21 |

The earlier statement that the raw-shape intervals of the two sources "do not overlap" is withdrawn. Line numbers are not registered between sources (in column 26, for instance, one source numbers a short line the other leaves out), so physical overlap within a column is unassessed. What can be said by column: the Wikimedia raw-shape and stroke-normalized intervals lie mostly in columns 25–28 and the Zenodo ones in columns 28–29.

### Columns 25–30, mean held-out score

| Raw shape | 25 | 26 | 27 | 28 | 29 | 30 |
|---|---|---|---|---|---|---|
| Wikimedia full | −1.50 | 0.14 | 0.30 | −0.10 | 1.25 | 1.24 |
| Wikimedia matched | −1.39 | −0.15 | 0.33 | −0.17 | 1.09 | 1.33 |
| Zenodo cleaned | −1.84 | −0.91 | −0.64 | −0.86 | −0.44 | 1.35 |

| Stroke width | 25 | 26 | 27 | 28 | 29 | 30 |
|---|---|---|---|---|---|---|
| Wikimedia full | −0.59 | −0.52 | 0.26 | −0.51 | 0.93 | 1.41 |
| Wikimedia matched | −0.58 | −0.51 | 0.27 | −0.50 | 0.94 | 1.42 |
| Zenodo cleaned | −1.73 | −1.66 | −0.76 | −1.41 | −0.79 | 1.74 |

About −1 and +1 are each run's own part centres. The sources agree on columns 25 and 30. For columns 26–29 the Wikimedia scores are intermediate (26–28) or on the second side (29), while the Zenodo scores are on the first side (26–28) or intermediate (29). Matching the columns does not change this. The intermediate scores of columns 26–28 are specific to the Wikimedia source.

### Agreement across the scroll

| Per-column measure, Pearson (52 columns) | Full vs Zenodo | Matched vs Zenodo |
|---|---|---|
| Relative stroke width | 0.83 | 0.83 |
| Stroke-width score | 0.83 | 0.83 |
| Raw-shape score | 0.85 | 0.87 |
| Stroke-normalized score | 0.80 | 0.81 |

| Same measure within one half only | Columns 1–24 (23 columns) | Columns 31–54 (23 columns) |
|---|---|---|
| Relative stroke width | 0.39 | 0.55 |
| Raw-shape score (full / matched) | 0.43 / 0.50 | 0.66 / 0.67 |
| Stroke-normalized score (full / matched) | 0.47 / 0.51 | 0.53 / 0.59 |

- Most of the whole-scroll correlation is the shared difference between the halves. Within a half, the two sources agree only moderately on which columns score higher.
- Sign agreement, matched against Zenodo: 46 of 52 (width), 48 (raw shape), 41 (stroke-normalized). For raw shape the differing columns are 27, 29, 42, 53.
- Boundary curves (37 adjacent boundaries admissible in both): correlation 0.90, 0.90, 0.91 for full against Zenodo and 0.89, 0.87, 0.84 for matched against Zenodo. Best boundary: 28|29, 25|26, 25|26 in both Wikimedia runs; 29|30, 29|30, 28|29 in Zenodo cleaned. Neighbouring boundaries are not independent, and scaling each curve by its own maximum does not make magnitudes equivalent.

### Did matching the columns move Wikimedia towards Zenodo?

| Evidence | Direction |
|---|---|
| Stroke-width cut, scores and correlations | No change |
| Raw-shape cut (26:27 to 25:32) | Marginally away, along a flat top |
| Raw-shape score correlation (0.85 to 0.87); sign agreement (47 to 48) | Marginally towards |
| Stroke-normalized correlation (0.80 to 0.81); sign agreement (43 to 41) | Mixed |
| Boundary-curve correlations (0.90–0.91 to 0.84–0.89) | Marginally away |
| Scores in columns 26–29 | No material change |

Overall: negligible. The two missing columns do not account for the disagreement. No cause for the remaining difference is established; resolution, binarisation, geometric correction, preservation and preprocessing all remain possible.

### Held-out agreement

Each run is scored against its own training-derived parts, so these are levels of internal consistency, not results on a shared benchmark.

| Column held out | 1 line | 5 lines | 10 lines |
|---|---|---|---|
| Raw shape: full / matched / Zenodo cleaned | 74.8 / 74.7 / 78.1% | 85.5 / 85.9 / 88.4% | 88.6 / 89.7 / 92.9% |
| Stroke-normalized | 65.9 / 65.6 / 71.0% | 75.8 / 74.5 / 83.0% | 81.1 / 80.6 / 90.0% |
| Stroke width | 67.0 / 66.8 / 73.0% | 76.1 / 76.2 / 84.5% | 81.5 / 81.7 / 91.0% |

| Sheet held out (auxiliary) | 1 line | 5 lines | 10 lines |
|---|---|---|---|
| Raw shape: full / matched / Zenodo cleaned | 73.1 / 68.7 / 72.6% | 82.8 / 77.8 / 84.2% | 87.1 / 81.1 / 88.8% |
| Stroke-normalized | 62.7 / 62.5 / 66.0% | 71.8 / 69.7 / 77.4% | 76.3 / 73.0 / 83.6% |

Coverage is 98–100% for column folds and 100% for sheet folds; counts are in `held_out_agreement_comparison.csv`.

## 4. Column correspondence

The available checks support consistent numbering between the sources; they do not verify all 52 columns.

- Lines per column correlate at 0.84 with no shift and 0.41–0.61 with the Zenodo numbering shifted.
- Columns 25–30 were each compared by eye (Wikimedia crop beside Zenodo cleaned overlay): the same layout anchors in all six (short lines, indents, line shapes). One line of text was read, in column 29.
- A numeric check on components per line supports columns 25, 27, 28 and 30 and is inconclusive for 26 and 29.
- A matching column does not give matching line numbers. Details are in `alignment_evidence.csv`; the contact sheets stay private.

## 5. Appendix: Zenodo direct variant (descriptive only)

The direct images contain text from neighbouring columns. The same physical text can therefore sit in a training file and a held-out file, and permutation blocks are not separate; an audit of component IDs cannot detect this. The direct variant is not an independent replication and its p-values and agreement figures are not used to support any claim above.

For description: its cuts are at 29:30 | 30:1 (width and raw shape) and 26:24 | 26:25 (stroke-normalized), and its per-column scores correlate at 0.93–0.96 with the cleaned variant. Neighbouring text may blur or shift the apparent separation; by how much is not established.

## 6. Wording carried forward

- "One dominant change" becomes "the strongest separation under the single-split scan". The scan always returns a best split and no competing-change analysis was run on the Zenodo or matched data.
- "A three-column transition zone" becomes "intermediate scores for columns 26–28 in the Wikimedia source", which the Zenodo source does not show.
- "The numbering matches" becomes "the available checks support consistent numbering".

## 7. Limits

- Same manuscript, and a method developed on it; the analyst knew earlier results.
- The block-permutation null does not model drift along the scroll; bootstrap intervals are conditional on fitted representations.
- The sheet map is unverified; sheets 5 and 14 are incomplete in the 52-column runs.
- Segmentation differs between sources and was checked by eye on samples only.
- No image registration, no cross-source transfer, no retuning and no new preprocessing were attempted.

## Files and reproduction

From this folder: `python compare.py --wikimedia-full <full run> --wikimedia-matched <matched run> --zenodo <zenodo run> --comparison-v1 <first comparison>`; then `python test_compare.py`. `comparison_metadata.json` lists the hash of every file read and the two freeze manifests. `integrity_after.txt` records that the earlier folders are unchanged.

Tables: `missing_value_audit.csv`, `comparison_corrections.csv`, `cut_comparison.csv`, `per_column_side_by_side.csv`, `per_column_agreement.csv`, `column_boundary_curves.csv`, `column_boundary_curve_agreement.csv`, `held_out_agreement_comparison.csv`, `sheet_fold_changes_full_vs_matched.csv`, `alignment_evidence.csv`, `alignment_numeric_checks.csv`. Figure: `three_way_comparison.png`.
