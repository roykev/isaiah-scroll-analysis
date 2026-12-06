# Layout feature family: report

Run `layout_features_20261008T063718Z`, 8 October 2026. Plan: `layout_analysis_plan.md`, written before any comparison. Frozen inputs unchanged (`evidence/`). Exploratory; no feature had an expected result and none was selected.

## What was measured
From the frozen component tables (original column coordinates; no resizing involved), for 1,548 Wikimedia and 1,502 Zenodo lines on the 52 shared columns: line centre paths (least-squares lines through component centres), adjacent-line separation at 11 shared x positions (1,496 and 1,450 pairs, all available), inter-component gaps after merging overlapping boxes (every gap exported, 1,548 and 1,502 lines with gaps), occupied span over the column text region (2nd–98th percentile of component edges), and left/right endpoints relative to that region. Component-height denominators and counts are exported with every value. No line was sparse or without gaps under the predefined rules; coverage is 100% in both sources. Overlays for columns 1, 13, 26, 28, 29, 40, 52 are in `overlays_private/` (unreviewed).

## Findings
**Trajectories (figure `figures/layout_features_by_column.png`).**
- Line spacing over component height is 2.27 (Wikimedia) and 2.23 (Zenodo) in columns 1–25 and 2.37 / 2.42 in columns 30–54; in pixels 32.0 → 33.2 (Wikimedia) and 76 → 83 (Zenodo). Component height itself does not change (14.2 → 14.0 px; 34.1 → 34.3 px), so the normalised change is a spacing change, not a denominator effect.
- Inter-component gaps over height fall slightly (0.19 → 0.17 in both sources). Occupied span and endpoint dispersion show no systematic trend; right-endpoint dispersion is small everywhere (MAD about 0.01 of the region width), left-endpoint dispersion larger (0.025).

**Cross-source agreement (52 paired columns; Pearson, with the outer regions 1–24 and 31–54 in brackets).** Spacing over height 0.82 (0.77, 0.85); spacing variation 0.53; gap IQR over height 0.76; gap median over height 0.44 (0.40, 0.42); occupied span 0.28; left MAD 0.15; right MAD 0.58 (0.91, 0.50); component height 0.56. Line spacing is the one layout measure the two sources agree on well, and they agree within the outer regions too, so this is not only the between-half contrast.

**Normalisation.** Gap profiles under the height denominator correlate at 0.90 with the pitch denominator and 0.92 with raw pixels; the choice of denominator does not drive the gap results.

**Single-split scan (descriptive, no p-values; `tables/single_split_scan_summary.csv`).** On the five-feature layout vector the strongest split falls after column 9 (Wikimedia) and in column 7 (Zenodo): near the start of the admissible range, not in the central region. Per feature: spacing alone splits at column 45 (Wikimedia) and 29 (Zenodo); gaps at 33 and 11; occupied span at 7 and 10; endpoints at 9 and 9. The sources do not agree on a split location for any layout feature except that both put the strongest split of the combined vector near the beginning of the scroll, where the scan is least constrained.

**Relation to width and shape (Wikimedia, per column).** Spacing over height correlates 0.40 with width and 0.22 with the raw-shape score; gap median over height −0.25 and −0.52; occupied span and endpoint dispersion below 0.2 in absolute value.

## Does the extension add information?
- Line spacing is a reproducible measurement across the two image sources and increases by about 4–8% from the first to the second half, with narrower inter-component gaps; this is a layout difference that width and shape do not measure.
- It does not produce a central split under the single-split model, and its spatial pattern is not the same as the width or shape pattern. The combined layout vector's strongest split near column 7–9 is unstable across features and sources and should be read as absence of a single dominant layout break rather than as a second break.
- Agreement with width/shape on the broad halves is partial (spacing) and does not add independent evidence for a writer change: wider line spacing and narrower gaps are as consistent with ruling, page preparation or preservation as with writing practice.

## Limitations
- Column text region depends on each source's cropping (automatic column cut in Wikimedia; the providers' cleaning in Zenodo); occupied span and endpoints are therefore not comparable in absolute terms across sources, and distances to the region are not parchment margins.
- Centre paths are straight-line fits; curved lines are approximated.
- Adjacent-line pairs share lines and are dependent; column dispersions are single values per column; no inference was attempted.
- The Zenodo cleaned images were geometrically corrected by the providers, which can alter spacing.
- The literature definitions were not verified against the primary sources here; these measures are our adaptation.
- No held-out scoring and no permutation testing were done in this first extension.
