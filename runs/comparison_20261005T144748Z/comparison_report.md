# Post-freeze comparison: Wikimedia photograph against Zenodo BiNet images

Written 5 October 2026, after `zenodo_isaiah_20261005T142538Z` was frozen (its checksums were verified before this comparison read anything). Both runs are left unchanged. Everything here is in this folder; `compare.py` reproduces the tables.

| | Wikimedia run | Zenodo run |
|---|---|---|
| Run | `isaiah_run_20261005T112916Z` | `zenodo_isaiah_20261005T142538Z` |
| Image | One composite colour photograph; letters 15–20 px tall | Per-column binarised images (BiNet); line pitch about 80 px |
| Columns | 54 | 52 (16 and 46 absent); two variants, cleaned and direct |
| Lines / components | 1,608 / 47,405 | 1,502 / 42,016 (cleaned); 1,580 / 69,648 (direct) |

Columns are matched by physical number. Line numbers are not assumed to correspond. The two runs fitted their own representations, so score scales and F-like magnitudes are not the same scale; comparisons below use locations, ranks, signs and correlations.

## Summary

- **Same broad structure.** Per-column held-out scores correlate at 0.80–0.85 between the Wikimedia run and the cleaned Zenodo images across 52 columns, and 43–47 of 52 columns fall on the same side. Per-column stroke width correlates at 0.83.
- **Same region, different point.** Both sources put the change between column 25 and the end of column 29. The Wikimedia scans peak at 25|26 to 28|29; the Zenodo scans peak inside column 29 or at 29|30 (one exception at 26).
- **The Wikimedia "transition zone" in columns 26–28 is not reproduced.** In the Zenodo images columns 26–28 sit clearly with the first part, column 29 is intermediate, and column 30 is the first column clearly in the second part.
- **Significance holds in both.** No permutation exceedances in either source, except the Wikimedia stroke-normalized sheet-block test (107 of 10,000).
- **Agreement of held-out snippets is higher on the Zenodo images** at every snippet length.

## 1. Do the column numbers refer to the same columns?

- Lines per column correlate at 0.84 (cleaned) with no offset, against at most 0.61 with the Zenodo numbering shifted by one or two columns.
- Column 29 was compared by eye in both sources: the same text, starting at the same line.

The numbering matches. This was checked globally and for column 29, not column by column.

## 2. Location of the strongest cut

| Representation | Wikimedia | Zenodo cleaned | Zenodo direct |
|---|---|---|---|
| Stroke width | 29:1; interval 26:22 – 29:18 | 29:18; interval 29:15 – 29:30 | 29:30; interval 29:26 – 29:30 |
| Raw shape | 26:27; interval 25:32 – 29:2 | 29:14; interval 29:9 – 29:28 | 29:30; interval 29:28 – 29:30 |
| Stroke-normalized shape | 25:32; interval 25:27 – 29:2 | 29:17; interval 28:22 – 29:21 | 26:24; interval 26:24 – 29:30 |

- Stroke width agrees to within one column: start of column 29 against middle or end of column 29.
- For raw shape the two sources differ by about three columns, and the bootstrap intervals do not overlap (Wikimedia ends at 29:2, Zenodo cleaned starts at 29:9). The intervals are conditional and narrow by construction, so this is a real disagreement about the point, within an agreed region.
- All scan curves are broad. Relative to its own maximum, the Wikimedia raw-shape scan is at 0.91 at the boundary 29|30, and the Zenodo cleaned scan is at 0.79 at 25|26. Across the 37 column boundaries admissible in both, the relative curves correlate at 0.90–0.94.

## 3. Columns 23–32, mean held-out score (raw shape)

| Column | 23 | 24 | 25 | 26 | 27 | 28 | 29 | 30 | 31 | 32 |
|---|---|---|---|---|---|---|---|---|---|---|
| Wikimedia | −0.54 | −0.53 | −1.50 | 0.14 | 0.30 | −0.10 | 1.25 | 1.24 | 0.72 | 0.49 |
| Zenodo cleaned | −1.05 | −0.68 | −1.84 | −0.91 | −0.64 | −0.86 | −0.44 | 1.35 | 1.15 | 0.83 |
| Zenodo direct | −1.03 | −1.05 | −1.56 | −1.02 | −0.33 | −0.69 | −0.83 | 1.37 | 1.15 | 0.86 |

About −1 and +1 are the two part centres of each run. The sources agree on columns 23–25 and 30–32. They disagree on 26–29: near zero then clearly second-part in the Wikimedia run; first-part then intermediate in the Zenodo runs. The columns whose sign differs between Wikimedia and Zenodo cleaned are 26, 27, 29, 42 and 53.

Within column 29 the Zenodo scores move from the first part's level in the upper half to about zero in the lower half, and the relative stroke width rises from 5.03 to 5.58. A thickening of the writing in the lower part of column 29 is also visible by eye in both images.

## 4. Agreement across all columns

| Measure (per column, 52 columns) | Wikimedia vs cleaned | Wikimedia vs direct | Cleaned vs direct |
|---|---|---|---|
| Relative stroke width, Pearson | 0.83 | 0.79 | 0.94 |
| Stroke-width score, Pearson; same sign | 0.83; 46 | 0.78; 46 | 0.94; 50 |
| Raw-shape score, Pearson; same sign | 0.85; 47 | 0.83; 48 | 0.93; 51 |
| Stroke-normalized score, Pearson; same sign | 0.80; 43 | 0.81; 46 | 0.96; 49 |

The two Zenodo variants agree with each other more closely than either does with the photograph; they share the same underlying images and binarisation.

## 5. Held-out snippet agreement (column held out)

| Representation | Source | 1 line | 5 lines | 10 lines |
|---|---|---|---|---|
| Raw shape | Wikimedia | 74.8% | 85.5% | 88.6% |
| | Zenodo cleaned | 78.1% | 88.4% | 92.9% |
| Stroke-normalized | Wikimedia | 65.9% | 75.8% | 81.1% |
| | Zenodo cleaned | 71.0% | 83.0% | 90.0% |
| Stroke width | Wikimedia | 67.0% | 76.1% | 81.5% |
| | Zenodo cleaned | 73.0% | 84.5% | 91.0% |

Coverage is 98–100% in all cases. Each figure is agreement with that run's own estimated parts, so the two rows do not measure agreement with the same division.

## 6. Reading the differences

- **What is stable across sources:** a change in stroke width and letter shape between the first and second halves, located between column 25 and column 30, significant against block reordering in both.
- **What is not stable:** the exact point, and the status of columns 26–29. The earlier description of columns 26–28 as an intermediate zone appears to depend on the Wikimedia image.
- **Possible reasons, none tested here:** the photograph's low resolution and local thresholding against a parchment background, which may respond to parchment tone as well as ink; the sheet effect measured in the Wikimedia run (sheet 26–27 has its own look); BiNet's own response to ink density; manual editing of the cleaned images; two missing columns in the Zenodo set, which changes the sample.
- **Higher agreement on Zenodo images** is consistent with higher resolution and cleaner ink, but the two sets also differ in content (direct images include neighbouring text) and in the division each is scored against.

## 7. Limits of this comparison

- Same manuscript, same method, and a method developed on this manuscript: agreement is not independent validation.
- Whether the two sources derive from independent photographs is not documented.
- Full-coverage results are compared as they stand: 54 columns against 52. No matched-column rerun of the Wikimedia analysis without columns 16 and 46 was made.
- No transfer of a model from one source to the other was attempted.
- Nothing here bears on who wrote what.

## Files

`cut_comparison.csv`, `per_column_side_by_side.csv`, `per_column_agreement.csv`, `column_alignment_check.csv`, `column_boundary_relative_F.csv`, `column_boundary_curve_agreement.csv`, `held_out_agreement_comparison.csv`, `per_column_comparison.png`, `comparison_metadata.json`.
