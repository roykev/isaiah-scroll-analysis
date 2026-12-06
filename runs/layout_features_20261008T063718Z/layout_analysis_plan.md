# Layout analysis plan (written before any comparison was computed; 8 October 2026)

Exploratory extension. No feature has an expected result; no feature or parameter is chosen for reproducing a split. Width and shape analyses are untouched.

## Inputs
Frozen component tables of the matched Wikimedia run and the Zenodo cleaned run: positions x, y, w, h in **original column coordinates** (Wikimedia crop pixels; Zenodo PBM pixels), line membership, column. Descriptor resizing (to a 32-pixel patch) is applied only to the HOG input and is never used here; the exported boxes are unresized, so no reversal is needed. Components used: the retained components of each run (inside a text line, not touching the crop border). Column universe: the 52 shared physical columns; gaps at 16 and 46 kept. Line IDs are source-specific and are never matched across sources.

## Definitions
- **Line centre path**: least-squares straight line through the component centres (cx, cy) of the line, fitted in original coordinates; for lines with fewer than 3 components the path is the horizontal line through the median cy. The segmentation's line centres are not used as paths.
- **Local component height**: median h of the retained components of the line (adjacent-line pairs: median over both lines). Exported with every normalised value.
- **A. Line spacing**: for each pair of consecutive lines within a column (by line order), evaluate both paths at 11 equally spaced x positions inside the overlap of their x ranges; separation = path(lower) − path(upper). Retain median separation (px), median separation / local component height, and spatial variation = (90th − 10th percentile of the 11 separations) / median. Pairs with no x overlap: unavailable. No pair crosses a column boundary or a missing line.
- **B. Inter-component gaps**: per line, project boxes to [x, x+w], merge overlapping intervals, take positive gaps between consecutive merged intervals (exterior spaces excluded). Retain every gap (px and / local component height), per-line median and IQR. The gaps are "inter-component gaps"; no linguistic meaning.
- **C. Occupied span**: (max right − min left of the line's components) / width of the column text region. Text region = [2nd percentile of all retained component left edges, 98th percentile of right edges] of the column, in that source. In the Wikimedia crops the region is bounded by the automatic column cut; in the Zenodo images by the providers' cleaning; distances to crop edges are not margins. Foreground occupancy (ink pixels) is a different quantity and is not computed.
- **D. Endpoint alignment**: left = (line left − region left) / region width; right = (region right − line right) / region width. Column dispersion = median absolute deviation, separately for left and right.

## Quality rules (predefined)
- Sparse line: fewer than 5 retained components → values exported, flagged `sparse`, excluded from column summaries.
- Clipped line: any component of the line in the run's border-touching set → flagged `clipped` (components touching the border were already excluded from the retained set, so this flag records lines that lost components).
- Unavailable values stay empty; nothing is imputed.
- Coverage per source and column: lines measured, pairs measured, gaps measured.

## Aggregation and evaluation
- Column summaries: median over non-sparse lines (spacing, gap median, occupied span) and MAD of endpoints. Dispersion values are column-level and are not duplicated across lines.
- Cross-source: Pearson and Spearman over paired physical columns (N reported), whole scroll and within the outer regions 1–24 and 31–54.
- Normalisation sensitivity: column profiles under the component-height denominator against the line-pitch denominator (column median raw spacing); correlation reported.
- Ordered single-split scan: existing statistic, margin rule and units on the per-line vector (normalised spacing of the pair below the line, line gap median normalised, occupied span, left, right), standardised on all lines (descriptive; no held-out scoring in this first extension); full curve and location reported; no permutation p-values.
- Overlays: fixed sample columns 1, 13, 26, 28, 29, 40, 52, both sources; unreviewed, not validation.

## Literature
Definitions are our adaptation of layout measures used in writer identification (line spacing, inter-component distances, occupied width, margins). The listed papers were not read in full here; their protocols are supervised writer identification and are not claimed to match this unsupervised evaluation.
