# Step coordinate correction v001

Scope: correct only S4's between-column step candidates from position_free_local_trend_v004. This follow-up was specified after reviewing the original outputs and identifying a coordinate error; it is not a prospective confirmation.

Inputs: frozen v002 unit scores and v004 transition_fits.csv. Use the same four source/shape combinations, ten-line units, selected axes, equal-unit squared loss, and within-column coordinates. Do not refit dictionaries, PCA, permutation tests or bootstrap.

Coordinate convention: column c occupies [c,c+1). At the boundary between present columns L and R, assign units using physical_column >= R. Use R as the right-column coordinate convention; retain L/R labels and whether there is a missing-column gap. Do not infer where in a missing gap a change occurred.

Reproduce the old step RSS, constant and linear RSS, and the exported best ramp's RSS at its fixed endpoints. Then enumerate all whole-column step partitions and retain the minimum; record ties. Verify that no candidate splits a physical column. Report all outcomes, with no target cut or preferred model.

Recompute ramp/step loss ratios using the unchanged ramp fits. Their previously exported bootstrap intervals remain conditional on a fixed selected axis and within-column sampling; they are not a test of a step null. No bootstrap is rerun because this correction does not alter the ramp calculation. No claim of gradual change, writer count or causal image effects follows.

Save code, input copies and hashes, UTC timestamps, environment, CPU description, elapsed/CPU time, memory, consistency checks, full candidate table and comparison report. Preserve all source files and frozen runs. Review package contains these small files only.
