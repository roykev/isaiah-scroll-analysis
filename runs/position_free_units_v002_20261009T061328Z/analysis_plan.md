# Plan: position-free multi-line units, first three PCs coloured by column (v002, frozen before execution, 2026-10-09 06:13 UTC)

Parent: `position_free_clustering_v001_20261008T185132Z` (same inputs, same verified dictionaries and 128-dimensional residuals; hashes in `evidence/input_manifest.csv`). Descriptive and exploratory; no clustering, no test, no target outcome. No manuscript edits; no frozen run modified.

1. Units: consecutive lines of the same physical column grouped in reading order into non-overlapping windows of 1 (reference), 5 and 10 lines (`scroll_lines.make_units` key: column, line // window; the last unit of a column may be shorter; unit sizes exported). Both sources, both families.
2. Unit vector: mean of the 128-dimensional centroid residuals over all components of the unit (component-weighted; the unit analogue of the v001 line vector). Positions are not inputs.
3. PCA per source, family and window: mean-centred, no standardisation, no whitening, full SVD, 10 components; explained variance exported; the first three PCs are the plotted coordinates.
4. Figures, one per source and family: rows = window 1 / 5 / 10; panels = 3-D scatter of PC1–PC3 and the three 2-D projections; each point one unit, coloured on a continuous scale by physical column 1–54 (viridis; 16 and 46 absent), joined only after fitting. Signs of PCs are arbitrary; the sign of each PC is set post hoc so that its correlation with column number is non-negative (display only, stated in the caption).
5. Tables: unit scores (PC1–PC10, column, first/last line, components, lines), explained variance, and per window the Spearman correlation of each of the first three PCs with column number and the between-column share of each PC's variance (η²), as descriptive context only.
6. Provenance as v001: timings, GNU time, console log, integrity after, manifest.sha256, review ZIP with SHA-256.

## Deviations
1. 2026-10-09T06:16Z, after a first complete execution (kept as `evidence/console_log_first_execution.txt`): remainder units of 1–2 lines (7–16 components) at the ends of columns dominated the PCA and the plots (PC radii 3–5× the cloud). Rule added: when the last unit of a column would have fewer than half the window's lines, its lines join the previous unit of that column (a remainder of at least half the window stays its own unit; units of 5 then have 3–7 lines, units of 10 have 6–14; exact sizes exported). A first unit of a column is never shorter than the window unless the column itself is. No other change.
