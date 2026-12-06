# Corrected between-column step comparison

This targeted correction uses the original ten-line PCA scores and axes. It changes only the step candidate partitions. All 16 checks reproducing original RSS quantities passed; all source inputs are unchanged.

| Source | Shape | Corrected boundary | Original ramp/step | Corrected ramp/step |
|---|---|---|---:|---:|
| wikimedia_matched | shape_raw | 19\|20 | 0.929567 | 0.931768 |
| wikimedia_matched | shape_stroke_normalized | 19\|20 | 0.988818 | 1.004929 |
| zenodo_cleaned | shape_raw | 26\|27 | 0.995706 | 0.984605 |
| zenodo_cleaned | shape_stroke_normalized | 26\|27 | 0.975617 | 0.956440 |

A ratio below one means lower in-sample squared error for the ramp. It does not account for model flexibility or establish predictive superiority. Correcting the coordinates changes the numerical comparisons but does not settle transition form.

For Wikimedia normalized shape, the corrected step has slightly lower residual error than the existing ramp. The other three existing ramps retain lower residual error. The ramp has two searched endpoints; the step has one searched boundary.

No new uncertainty intervals or p-values were computed. Earlier ramp-width intervals are conditional summaries from a ramp-only search with minimum width one, fixed axes and within-column resampling. They cannot reject a discrete-step null.

The correction is confined to the exploratory v004 S4 analysis. It does not change earlier stage-3 training-only prediction, clustering, cross-source correlations, or v004 permutation statistics. Sheet-map provenance remains unresolved in the supplied review evidence.

Proposed article wording: “On the selected descriptive PCA axes, corrected between-column step fits and flat–ramp–flat fits yielded similar in-sample residual errors. Ramp-to-step ratios ranged from approximately 0.932 to 1.005. These comparisons did not establish transition form.”

Reproduction: run code/correct_step.py with --unit-archive pointing to the v002 review ZIP, --fit-table to the frozen v004 transition_fits.csv, and --out to a new directory. The bundled inputs additionally permit direct inspection of every reported number.
