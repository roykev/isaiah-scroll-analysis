# Trend of the position-correlated PC along the scroll (v003)

Run `position_free_trend_v003_20261009T070505Z`; reads only the unit tables of v002 (`evidence/input_manifest.csv`). Descriptive: all units fitted, the axis is chosen post hoc (the most position-correlated of PC1–PC3 in v002), the smoother is a local-linear LOWESS implemented in `code/pf_trend.py` (statsmodels not installed; plan deviation 1). No confidence bands, no test: units of the same column and neighbouring columns are not independent, and the axis was selected for its correlation with position, so any statistic computed here would be optimistic. Figure `figures/trend_by_column.png`; curves `tables/trend_curves.csv`.

## Shape of the trend (units of 10 lines; LOWESS frac 0.3; column-mean level in units of the unit-score SD)

| segment (columns) | Wikimedia raw (PC1) | Wikimedia stroke-norm (PC2) | Zenodo raw (PC2) | Zenodo stroke-norm (PC2) |
|---|---|---|---|---|
| 1–6 | −1.27 | −0.61 | −0.59 | −0.92 |
| 7–19 | −0.52 | −0.62 | −0.56 | −0.73 |
| 20–27 | +0.05 | +0.35 | −0.50 | 0.00 |
| 28–33 | +0.61 | +0.85 | +0.40 | +0.82 |
| 34–45 | +0.89 | +0.52 | +0.70 | +0.70 |
| 47–54 | −0.23 | −0.33 | +0.55 | +0.15 |

- In all four cases the curve is **low and flat over columns 7–19, rises over roughly columns 20–33, and is high over 34–45**. The rise is spread over 10–15 columns in Wikimedia (both families) and in Zenodo stroke-normalised; in Zenodo raw it is more compressed (columns 27–31). The linear fit (red) captures only the general direction; the LOWESS at frac 0.15 (thin) agrees with frac 0.3 in every panel, so the shape is not a bandwidth artefact.
- Two edge features: the **first columns (1–6) are the lowest** point in three of four cases (Wikimedia raw column 1 is 1.3 SD below the mean), and the **last columns (47–54) fall back** toward or below the mean in both Wikimedia families and, weakly, in Zenodo stroke-normalised; Zenodo raw stays high. The end-of-scroll drop is consistent with the known condition of the last columns (damage, corrections) and with the matched-column exclusions.
- Within the plateaus the column means scatter by ±0.5 SD column to column, most visibly in Zenodo (the per-photograph effect of v001/v002).

## Reading
This is the same positional signal that stage 3 describes as "a broad change along the scroll, form unresolved", now seen on an axis that was found without position: a gradual ramp centred around columns 25–30 that takes a dozen columns to complete, rather than a step. It is a gradient in both photographs and both feature families, with edge effects at the start and end of the scroll. Because the axis and the smoother were chosen with the data in hand and nothing is held out, the figure describes, it does not validate; the held-out question — whether this ramp predicts held-out units with the dictionary and PCA refitted per fold, and whether a smooth or a step model does better there — is the one already set up in the stage-3 chain and is not re-run here.
