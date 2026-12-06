# Figure 6: matched-target comparison of positional models

Version v001. This is a figure/table revision from frozen stage-3 outputs, not a new fitting experiment. The exploratory v004 coordinate correction does not enter this figure.

## Inputs and verification

Read stage3_v001_s3_fold_losses.csv and stage3_v001_s3_summary.csv. The exported model name smooth is displayed as Spline. Step pooled values were also checked against cut_interval_sensitivity_summary.csv. All 18 source–feature–model combinations have the same six folds and matching held-out component and line counts within their comparison. Pooled ratios were recomputed from component-weighted losses and match supplied summary values within export precision. No models, axes or hyperparameters were refitted.

## Pooled ratios

| Source | Response | Step | Linear | Spline |
|---|---|---:|---:|---:|
| wikimedia_matched | Relative stroke width | 0.772 | 0.776 | 0.801 |
| wikimedia_matched | Raw shape · training-derived axis | 0.906 | 0.958 | 0.845 |
| wikimedia_matched | Stroke-normalized shape · training-derived axis | 0.893 | 0.990 | 0.887 |
| zenodo_cleaned | Relative stroke width | 0.687 | 0.782 | 0.708 |
| zenodo_cleaned | Raw shape · training-derived axis | 0.695 | 0.849 | 0.756 |
| zenodo_cleaned | Stroke-normalized shape · training-derived axis | 0.767 | 0.855 | 0.831 |

## Suggested Results paragraph

Predictive performance depended on source, response and model form (Fig 6). In Wikimedia, pooled width loss ratios were similar for step and linear models (0.772 and 0.776), with 0.801 for the spline. On the training-derived shape axes, the spline had lower pooled loss than the step model for raw shape (0.845 versus 0.906) and a slightly lower ratio for normalized shape (0.887 versus 0.893). In Zenodo, the step model had the lowest pooled loss among these three models for all displayed responses. Fold-level gains remained uneven, particularly for Wikimedia shape. These descriptive predictive comparisons support spatial structure without establishing whether its underlying form is abrupt or gradual.

## Editorial scope

The figure keeps the previously displayed width and projected-axis targets for continuity; it does not newly designate them as prospectively chosen primary endpoints. Other predefined PCA targets and full-vector losses remain reportable. A separate display of all models removes the earlier visual emphasis on the step model but does not constitute a calibrated step-versus-drift test.

## Use

Replace the existing Fig 6 artwork and caption with these assets when integrating the next article revision. The article files themselves have not been changed in this isolated figure revision. Run python render.py from any directory to regenerate the assets using the bundled inputs.

**Fig 6. Predictive structure across spatial holdouts and model forms.** Rows show scalar relative width and the training-derived axes for raw and stroke-normalized shape; columns show the two image representations. For each response, step, linear and natural cubic spline models are evaluated on the same six held-out spatial blocks against the same constant-model reference. Circles show fold-specific loss ratios and diamonds the ratio of pooled component-weighted losses. Lower loss ratios indicate better predictive performance; values below one outperform the constant-model baseline. The right-hand labels report the percentage reduction in pooled prediction error, calculated as 100(1 − R), and the number of folds with a ratio below one. For example, a ratio of 0.772 corresponds to a 22.8% reduction in prediction error. Higher error-reduction percentages indicate larger improvements; negative percentages would indicate increased error. Fold offsets are fixed across rows and models; they do not encode uncertainty. All learned transformations used for this predictive evaluation are fitted on training material. The shape axis is derived from training-part separation, so it is a task-specific response rather than a neutral measure of all shape information. Folds share training material; their counts are descriptive and are not independent significance tests. These comparisons do not establish a unique historical transition form. Full-vector and predefined PCA-target results remain in the Supporting Information.
