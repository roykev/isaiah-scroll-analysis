# Plan: trend of the unit PC scores along the scroll (v003, frozen before execution, 2026-10-09)
Parent: `position_free_units_v002_20261009T061328Z` (reads only its `tables/unit_scores.csv` and `tables/pc_column_context.csv`; no refitting). Descriptive; no test, no model selection, no target.
1. For each source and family, units of 10 lines (also 5 as a check): the axis is the PC among PC1–PC3 with the largest |Spearman| with column in v002 (`pc_column_context.csv`), named in the panel; sign as in v002 (oriented so correlation with column ≥ 0).
2. x = unit position = column + (first_line − 1) / lines_in_column, in column units (1–54, gaps kept). Points = units; column means drawn as larger markers.
3. Smoother: LOWESS (statsmodels, frac 0.3, 2 robustifying iterations) through the unit scores; a linear least-squares line for comparison. Both descriptive; no confidence bands (units are not independent). A second LOWESS with frac 0.15 is drawn thinly to show sensitivity to the bandwidth.
4. Exports: the smoothed curves at the unit positions and the column means (`tables/trend_curves.csv`), the figure `figures/trend_by_column.png`, manifest, review ZIP.

## Deviations
1. 2026-10-09T07:05Z, before any output: statsmodels is not installed in the environment and was not installed (no environment change); the LOWESS smoother is implemented in `code/pf_trend.py` (local linear, tricube weights, bisquare robustifying iterations, Cleveland 1979; frac 0.3 and 0.15, 2 iterations). Same definition as planned.
