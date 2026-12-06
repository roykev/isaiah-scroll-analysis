# Standalone analysis of the Zenodo 1QIsaa column images

Run `zenodo_isaiah_20261005T142538Z`, 5 October 2026. This report describes measurements on the images of Zenodo record 4469996 only. It contains no comparison with any other image source, any earlier run, or the literature.

## Summary

- Both image variants show one dominant change along the scroll in all three representations, located between the end of physical column 25 and the end of column 29, depending on variant and representation. In five of the six scans the strongest cut falls in column 29 or at its end.
- All twelve permutation tests (three representations, two variants, column and sheet blocks) have no exceedance in 10,000 permutations: raw p = 0.0001, Holm-adjusted p = 0.0012.
- The cut is not a narrow spike. The scan curves are broad, and the columns just before the cut score between the two parts.
- Direct and cleaned images agree on width and raw shape to within about one column. For stroke-normalized shape they differ more: the cleaned scan peaks in column 29, the direct scan in column 26, with a flat top between.
- Held-out snippets agree with the parts estimated from the other columns in 71–81% of single lines and 90–94% of ten-line snippets.
- These are measurements of visual structure in binarised images. They do not identify writers or causes.

## 1. Data

| Item | Value |
|---|---|
| Source | Zenodo record 4469996, `1QIsaa-data.tar.gz`, 14,735,915 bytes |
| Retrieved | 2026-10-05T14:25:38Z; MD5 equals the checksum published in the record |
| Variants | `binet_cleaned` (primary) and `binet_direct` (sensitivity), 52 files each, never pooled |
| Physical columns | 1–54 by file name; columns 16 and 46 have no file in either variant |
| Duplicates | None detected: no equal decoded images, highest thumbnail correlation between two files of a variant 0.65 |
| Format | NetPBM P4; ink is the minority value in every file (7–14% of pixels); an independent decoder agrees with OpenCV on all files |
| Not used | The archive's Hinge and Adjoined feature files and its plotting scripts |

The images are outputs of a neural binarisation (BiNet) applied to grayscale photographs; the cleaned variant was additionally edited by hand by the data providers (neighbouring columns removed, some geometric correction). Whether the underlying photographs are independent of other photographs of this scroll is not documented in the archive.

## 2. Method as applied

The corrected line-level method was reused unchanged, with every learned quantity fitted on these images alone, separately per variant. Settings were frozen in `config.json` before any image was segmented.

- **Decoding.** The binary image is the ink mask. Parchment masking and thresholding are not used.
- **Scale.** One factor per variant, k = variant line pitch / 36 px, where the line pitch is the median over columns of the autocorrelation peak of the row-ink profile. k = 2.222 (cleaned) and 2.264 (direct). Component geometry is divided by k before the inherited size limits and line segmentation. Images are not resized.
- **Components and lines.** Connected components of letter size, assigned to text lines; components outside lines or touching the image border are left out.
- **Representations.** Relative stroke width (ink area over skeleton length on the size-normalised patch); raw shape; stroke-normalized shape. Shape is the whitened PCA of each component's deviation from the centre of its k-means type (30 types, 80% variance).
- **Scan.** An F-like weighted separation statistic for a cut after every line; cuts closer than six columns' worth of lines to either end are not admissible.

| | binet_cleaned | binet_direct |
|---|---|---|
| Connected components | 59,721 | 149,901 |
| Letter-sized | 42,736 | 75,282 |
| Outside text lines | 720 | 5,634 |
| Retained | 42,016 | 69,648 |
| Text lines | 1,502 | 1,580 |
| Lines per column (min / median / max) | 18 / 29 / 32 | 19 / 31 / 35 |
| Retained components per line (median over columns) | 27.9 | 44.9 |

## 3. Segmentation quality

Inspected before any scan was computed: a fixed sample (columns 1, 7, 13, 20, 26, 32, 38, 44, 51) and every flagged column. Details are in `evidence/preprocessing_freeze.md`; overlays for all 104 images are in `overlays_private/`.

- **Cleaned.** Lines follow the visible text in all inspected columns.
- **Direct.** The images also contain parts of neighbouring columns, sheet edges, a ruler and plate numbers. Text of neighbouring columns is assigned to the target column's lines and retained; edge and ruler marks produce a few spurious lines. This is why the direct variant has about 65% more retained components and 78 more lines. A direct-image "column" is therefore a mixture of the target column and its neighbours' margins.
- **Flagged.** Column 54 in both variants (18–19 lines; line pitch about 105 px against 80 px for the variant, so its writing is larger in the image and is measured at a larger relative size). Column 37 in the direct variant (21% of components outside lines).
- No file was excluded and no setting was changed after inspection.

## 4. Where the structure is

Strongest admissible cut at single-line resolution. "29:18 | 29:19" means the cut lies between lines 18 and 19 of column 29.

| Variant | Representation | Strongest cut | F-like maximum | 95% bootstrap interval (components within lines) | Share of resamples in the modal column |
|---|---|---|---|---|---|
| cleaned | stroke width | 29:18 \| 29:19 | 584.7 | 29:15 – 29:30 | 100% in column 29 |
| cleaned | raw shape | 29:14 \| 29:15 | 20.0 | 29:9 – 29:28 | 99% in column 29 |
| cleaned | stroke-normalized shape | 29:17 \| 29:18 | 18.4 | 28:22 – 29:21 | 69% in column 29 |
| direct | stroke width | 29:30 \| 30:1 | 830.7 | 29:26 – 29:30 | 100% in column 29 |
| direct | raw shape | 29:30 \| 30:1 | 34.0 | 29:28 – 29:30 | 100% in column 29 |
| direct | stroke-normalized shape | 26:24 \| 26:25 | 26.9 | 26:24 – 29:30 | 48% in column 26 |

The second bootstrap scheme (lines resampled within columns) gives similar intervals; see `bootstrap_summary.csv`. Both schemes keep the fitted representation fixed. The intervals reflect sampling of components and lines only, and omit uncertainty from spatial dependence, preprocessing and earlier method choices.

With coarser units (2, 3 or 5 lines) the cut stays in the same column in every case except cleaned stroke-normalized shape at 3-line units, where it falls on the boundary 28 | 29.

**The curves are broad.** F-like values at column boundaries near the maximum:

| Variant, representation | 25\|26 | 26\|27 | 27\|28 | 28\|29 | 29\|30 |
|---|---|---|---|---|---|
| cleaned, raw shape | 15.8 | 16.9 | 17.5 | 19.2 | 19.8 |
| cleaned, stroke-normalized | 16.0 | 16.5 | 16.7 | 18.3 | 17.8 |
| direct, raw shape | 27.8 | 29.8 | 30.2 | 31.6 | 34.0 |
| direct, stroke-normalized | 25.6 | 26.5 | 26.0 | 26.1 | 26.4 |

For direct stroke-normalized shape the curve is flat from column 26 to column 29 (25.6 to 26.9); the location of its maximum inside that range is not determined.

**Within the columns around the cut** (cleaned variant, mean held-out score, first half of the lines / second half; about −1 and +1 are the two part centres):

| Column | Raw shape | Stroke-normalized shape | Relative stroke width |
|---|---|---|---|
| 28 | −1.18 / −0.52 | −1.22 / −0.30 | 4.84 / 5.35 |
| 29 | −0.93 / +0.13 | −0.13 / +0.60 | 5.03 / 5.58 |
| 30 | +1.76 / +0.93 | +1.79 / +1.38 | 6.29 / 5.82 |

Scores rise through columns 28 and 29 and are at the level of the second part from the top of column 30. The direct variant shows the same ordering. Mean relative stroke width is 5.22 in columns 1–28 and 5.84 in columns 30–54 (cleaned), and 5.28 and 5.93 (direct).

Figures: `results/plots/cut_curves.png`, `held_out_trajectories.png`, `bootstrap_distributions.png`. Missing columns 16 and 46 appear as grey gaps.

## 5. Permutation tests

Each test permutes whole blocks, keeps the order of lines inside a block, repeats the whole admissible scan, and records the maximum. 10,000 permutations each.

| Variant | Representation | Column blocks (52): exceedances, 99th percentile of null | Sheet blocks (17, auxiliary): exceedances, 99th percentile of null |
|---|---|---|---|
| cleaned | stroke width (584.7) | 0; 128.8 | 0; 276.6 |
| cleaned | raw shape (20.0) | 0; 8.2 | 0; 13.2 |
| cleaned | stroke-normalized (18.4) | 0; 9.0 | 0; 15.0 |
| direct | stroke width (830.7) | 0; 160.1 | 0; 390.5 |
| direct | raw shape (34.0) | 0; 10.8 | 0; 22.1 |
| direct | stroke-normalized (26.9) | 0; 9.5 | 0; 19.0 |

Raw p = 1/10,001 = 0.0001 for all twelve; Holm-adjusted over the declared family of twelve, p = 0.0012. With zero exceedances the p-value is bounded by the number of permutations, not measured more finely.

These tests reject exchangeability of blocks along the scroll. They do not distinguish an abrupt change from a smooth drift, and the adjustment does not account for the fact that the method was developed on this manuscript.

**Sheet map.** The sheet tests use a 17-sheet map declared in `config.json` before testing. It was read by eye from a photograph during earlier work on this manuscript and has not been verified against a published table. Sheets 5 (columns 16–19) and 14 (44–46) are incomplete here because columns 16 and 46 are missing.

## 6. Held-out agreement

Each column in turn is removed; letter types, PCA, scalings, the cut and the two part centres are fitted on the remaining columns; the removed column's snippets are then placed on the nearer part. The reference part of a column comes only from the training cut's bracket. Agreement is internal consistency with estimated parts, not a historical label.

Column held out (core):

| Variant | Representation | 1 line | 2 | 3 | 5 | 10 lines | Coverage |
|---|---|---|---|---|---|---|---|
| cleaned | stroke width | 73.0% (1075/1472) | 78.9% | 81.4% | 84.5% | 91.0% (922/1013) | 98.0% |
| cleaned | raw shape | 78.1% (1149/1472) | 83.7% | 86.1% | 88.4% | 92.9% (941/1013) | 98.0% |
| cleaned | stroke-normalized | 71.0% (1045/1472) | 76.1% | 78.5% | 83.0% | 90.0% (912/1013) | 98.0% |
| direct | stroke width | 76.7% (1166/1520) | 80.7% | 83.5% | 86.6% | 91.9% (983/1070) | 96.2% |
| direct | raw shape | 80.6% (1250/1550) | 86.5% | 89.2% | 91.8% | 94.1% (1027/1091) | 98.1% |
| direct | stroke-normalized | 74.1% (1170/1580) | 79.6% | 83.5% | 87.1% | 93.4% (1039/1112) | 100% |

- **Ambiguous folds.** Column 29 is ambiguous for all three representations in the cleaned variant and for stroke width in the direct variant; column 30 is ambiguous for stroke width and raw shape in the direct variant. In each case the cut found without the column brackets it. These columns are counted and left out of agreement.
- **Sheet held out (auxiliary).** Agreement is 66–79% for single lines and 84–93% for ten lines, with no ambiguous sheet (full table in `held_out_snippet_metrics.csv`).
- **Columns with low agreement** (raw shape, 5-line snippets, below 60%): 4, 21, 42, 52, 54 in the cleaned variant; 29, 42, 52, 54 in the direct variant.
- **Snippet size.** A single line holds about 28 components (cleaned) or 44 (direct); ten lines about 275 or 447.
- Snippets overlap and lines within a column are dependent, so no binomial confidence interval is attached.
- In 828 audited fits, no held-out component entered any fitted quantity.

Figure: `results/plots/snippet_agreement.png`.

## 7. Direct against cleaned input

- Width and raw shape: the strongest cut is mid-column 29 (cleaned) or at the end of column 29 (direct). The intervals overlap within column 29.
- Stroke-normalized shape: cleaned peaks in column 29; direct has a flat maximum from column 26 to 29 and its bootstrap is split (48% of resamples in column 26, the rest up to column 29).
- F-like values and agreement are higher for the direct variant. It has 65% more components, including text from neighbouring columns, so the two variants' magnitudes are not comparable, and separately fitted score scales are not the same scale.
- Neighbouring-column text in a direct image belongs physically to the adjacent column. Near a change this pulls a column's measurements towards its neighbours and can shift where a cut appears by up to a column.

## 8. What remains uncertain

- **Abrupt or gradual.** The scan finds the best single split whether or not a discrete break exists. Scores rise through columns 28–29; no step-versus-ramp model was fitted in this run.
- **Dependence.** Lines within a column and columns within a sheet are not independent. The permutation null (block exchangeability) and the bootstrap intervals do not model drift along the scroll.
- **Upstream binarisation.** Stroke width in these images is a property of the BiNet output. A change in ink density, contrast or preservation along the scroll could change binarised stroke width without any change in the writing. Stroke-normalized shape reduces but does not remove this, since thick strokes fill small loops before skeletonisation.
- **Manual cleaning.** The cleaned images were edited by the providers, including geometric corrections whose extent per column is not documented.
- **Segmentation.** Checked by eye on a sample, not against annotated lines. Column 54 is at a different image scale. Interlinear text is left out.
- **Scale.** One scale factor per variant assumes columns were imaged at a common scale; column 54 shows this does not hold everywhere.
- **Sheet map.** Not verified; sheet-based results are auxiliary.
- **Missing columns.** 16 and 46 are absent; adjacency across them is marked, not bridged.
- **Method history.** Feature definitions and settings were developed earlier on this same manuscript. This run is a test on another image representation of the same object, not an independent validation, and the analyst was not blind to earlier findings.
- **Not addressed.** Writer identity, number of writers, causes, and transfer to other manuscripts.

## 9. Completed and unavailable analyses

Completed: inventory; segmentation QC; cut curves; column-block permutation tests; two bootstrap schemes; column-held-out trajectories and snippet agreement; sheet-block permutation tests and sheet-held-out agreement (auxiliary); Holm adjustment; consistency checks (16 of 16 passed).

Unavailable: none.

Not part of this run: comparison with any other image source; cross-source transfer.
