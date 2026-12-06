"""Incorporate reviewed validation tables; no new experiments or re-fitting."""
from pathlib import Path
import pandas as pd
ROOT=Path('/workspace/scratch/1814579f301b')
def revise_validation(s):
 s=s.replace('Illustrated initial draft — 6 October 2026.','Illustrated initial draft — updated 7 October 2026.')
 s=s.replace('All graphics use existing imagery and archived outputs; no new experiments.','Graphics use existing imagery and archived outputs. This revision incorporates the subsequent exploratory validation runs described below; no new experiments were executed during manuscript editing.')
 # Abstract: preserve emphasis while distinguishing the observed pattern from transition form.
 s=s.replace('The analysis recovers a broad spatial division corresponding approximately to a principal pattern reported in earlier computational research.','The analysis recovers broad spatial variation corresponding approximately to a principal pattern reported in earlier computational research.')
 s=s.replace('Separate visual measurements make the pattern inspectable and identify where agreement persists, where localization is source-sensitive, and where further investigation is needed.','Exploratory validation shows that smooth drift can also produce small permutation p-values. Held-out width prediction improves over a constant model, while shape-model gains are small. Separate visual measurements expose cross-source agreement and source-sensitive localization, without establishing a unique transition form.')
 # Methods: new work was prospectively specified follow-up, and incomplete audit is explicit.
 anchor='## Results'
 methods='''### Exploratory calibration and predictive model comparison

A subsequent validation plan was frozen before its outcome-producing analyses. The simulation exercise used the matched-Wikimedia line geometry and fixed feature representations: 21 scenarios for each of three features, with 100 replicates and 100 column-block permutations per replicate. Scenarios included constant means, linear and nonlinear drift, steps at several positions, and drift plus a step, under independent lines, independent column offsets or a correlated stress setting. The stress setting used column and within-column lag correlations of 0.5 and 0.3. No scenario used the exact feature-specific estimated lag correlations. This was preliminary conditional calibration; it did not assess preprocessing or establish validity over all plausible dependence structures.

A separate predictive comparison fitted constant, linear, natural cubic spline, step and linear-plus-step models. Six contiguous held-out blocks covered Columns 1–9, 10–18, 19–27, 28–36, 37–45 and 47–54, with adjacent one-column buffers and the original missing columns retained as gaps. Wikimedia component representations and both sources’ width standardizations were fitted using training components only. Zenodo shape used its frozen globally fitted representation and was retained as supplementary evaluation with representation leakage. Each fold loss was component-weighted squared error summed over response dimensions; the reported summary is the unweighted mean of six fold losses. Within-feature paired comparisons use the same held-out material. Training sets overlap, so folds were not treated as independent replicates for significance or equivalence testing.

The original smooth-model implementation deviated from the plan by using a truncated-power basis without natural boundary constraints. A separately frozen correction replaced it with the planned four-dimensional natural cubic spline, with training-range boundary knots, two interior training-position terciles and linear extrapolation. Only smooth-model losses changed. Training-selected cuts were also exported as intervals between adjacent retained training positions; midpoint predictions were supplemented by evaluations at five threshold positions. These sampled extrema do not establish bounds over every possible threshold. Detailed results and verification scope appear in S4 Appendix.

Segmentation audit materials were prepared for 58 source–column combinations spanning 30 distinct physical columns, including random, localization-targeted and image-quality-targeted selections. No human reference annotations were obtained. Consequently, segmentation error rates and sensitivity to verified corrections remain unmeasured; the audit tooling does not constitute segmentation validation.

'''
 s=s.replace(anchor,methods+anchor,1)
 s=s.replace('This controls the search over cuts conditional on the fixed representation and specified null; it does not account for all exploratory feature selection.','Under the declared exchangeability assumption, this addresses the search over cuts conditional on the fixed representation. It does not account for all exploratory feature selection or distinguish a step from drift.')
 s=s.replace('The small permutation p-values therefore describe unusual ordered separation under that null, not a gain in power established merely by increasing the number of units.','The small permutation p-values therefore describe unusual ordered separation under that null, not a gain in power established merely by increasing the number of units. The preliminary calibration below shows why this must not be read as a test of a localized transition against smooth drift.')
 s=s.replace('Conditional localization and permutation significance answer different questions; neither determines historical cause.','Conditional localization and permutation significance answer different questions; neither determines historical cause. Column reordering also disrupts smooth spatial trends, so a small p-value does not distinguish such trends from a step.')
 # New main Results at the end of existing Results, retaining table order.
 result='''### Validation distinguishes spatial structure from transition form

Preliminary simulations exposed the scope of the original permutation null. At nominal 0.05, constant-mean independent-line scenarios produced rejection rates of 4% for width and 7% for each shape representation across 100 replicates. Independent-column-offset scenarios produced rates of 5%, 4% and 8%, respectively. Under the correlated stress setting, the corresponding rates increased to 25%, 99% and 97%. Smooth drift without a discrete step also frequently produced rejection. Thus a small p-value under column reordering cannot, by itself, establish a localized transition. Calibration at the empirically estimated feature-specific dependence parameters was not performed. The scenario grid and Monte Carlo scope are reported in S4 Appendix.

Corrected held-out comparison provided complementary evidence (Table 4). Width prediction improved over the constant model in both sources: approximately 23% for the Wikimedia step model and 31% for the Zenodo step model, with substantial improvements also obtained by gradual models. The step had lower loss than linear drift in three of six Wikimedia width folds and all six Zenodo width folds, but lower loss than the natural spline in three of six folds in each source. These rankings favour particular models descriptively without establishing a unique transition form.

For Wikimedia raw and normalized shape, the step reduced mean loss relative to the constant by only 0.26% and 0.39%, respectively. Step losses were lower than spline losses in five of six raw-shape folds and all six normalized-shape folds. These pairwise rankings coexist with a small predictive gain over a constant under the total-vector squared-error objective. They do not establish model equivalence, absence of shape structure, or a statistically confirmed discrete change. Supplementary Zenodo shape comparisons share the globally fitted-representation limitation.

**Table 4. Corrected held-out model comparison for training-only representations.** Entries are percentage reductions in mean fold loss relative to the constant model; positive values indicate improvement and negative values indicate increased loss. All models use the same six evaluation folds within each source and feature. These are descriptive comparisons, not significance tests.

| Source | Feature | Linear | Natural spline | Step | Linear + step |
|---|---|---:|---:|---:|---:|
'''
 summary=pd.read_csv(ROOT/'upload/b4_summary(1).csv')
 for src,feat,label in [('wikimedia_matched','stroke_width','Width'),('wikimedia_matched','shape_raw','Raw shape'),('wikimedia_matched','shape_stroke_normalized','Normalized shape'),('zenodo_cleaned','stroke_width','Width')]:
  d=summary[(summary.source==src)&(summary.feature==feat)].set_index('model')
  vals=[-100*d.loc[m,'relative_difference_vs_constant'] for m in ['linear','smooth','step','linear_plus_step']]
  result+='| '+('Wikimedia matched' if src=='wikimedia_matched' else 'Zenodo cleaned')+' | '+label+' | '+' | '.join(f'{v:.2f}%' for v in vals)+' |\n'
 result+='''
All pure-step fits selected narrow intervals within training columns, with no held-out lines inside those intervals. One supplementary Zenodo normalized-shape linear-plus-step fit, withholding Columns 19–27, instead spanned an excluded interval containing all 269 held-out lines. Its sampled-threshold loss range was 1.571472–1.618614, compared with midpoint loss 1.588836. This exception affects that model’s interpretation and is not attributed to the pure-step fits.

'''
 s=s.replace('## Discussion',result+'## Discussion',1)
 s=s.replace('For methodological research, priorities are verified line registration, annotation-based segmentation evaluation, calibration under smooth drift and multiple changes, and evaluation on additional manuscripts.','For methodological research, priorities are verified line registration, annotation-based segmentation evaluation, extension of the preliminary drift/dependence calibration, calibrated comparison of transition forms, and evaluation on additional manuscripts.')
 s=s.replace('The scan imposes a single candidate division and does not infer the number of writers.','The scan imposes a single candidate division and does not infer the number of writers. Preliminary simulations show that smooth drift can produce strong single-split results and that correlated-column stress scenarios can substantially elevate rejection rates. Corrected predictive comparison does not establish a unique transition form. No reference segmentation annotations were obtained, leaving segmentation errors and their downstream effects unquantified.')
 s=s.replace('In the Great Isaiah Scroll, this combination recovered a broad spatial division across two image representations and identified where boundary localization was source-sensitive.','In the Great Isaiah Scroll, this combination recovered broad spatial variation across two image representations and identified where the strongest single-split localization was source-sensitive. Exploratory validation supports predictive structure most clearly for width, while limiting interpretation of small permutation p-values and precise transition form.')
 s+='''

## S4 Appendix. Follow-up validation and corrected model comparison

### S4.1 Provenance and review scope

The preliminary validation run is `required_validation_20261006T204044Z`; the corrected B4 run is `required_validation_b4_20261006T210729Z`. These are exploratory follow-ups to the original frozen analyses. The corrected run preserves the previous folds, features, loss definition and seed, while replacing the non-natural smooth basis and improving identity checks, labels and exports. It is not a new image-to-results run. No new fitting was performed during this manuscript revision.

The supplied B2 replicate table contains 6,300 unique records: 21 scenarios × 3 features × 100 replicates, with no reported failures. Rejection proportions, exported binomial intervals and localization quantiles were independently recomputed from these records. B2 generator code was not available for this review. The corrected B4 fold summaries and paired rankings were recomputed from supplied tables; all six corrected files matched their supplied checksum manifest. The verification JSON files report successful spline and component-identity checks, but the corrected implementation and prediction arrays were not available for independent implementation review. Table consistency and file identity do not establish algorithmic correctness.

### S4.2 Preliminary simulation scope

The B2 representation dimensions were 1 for width, 71 for raw shape and 37 for normalized shape. The plan lists 72 for raw shape; this discrepancy requires reconciliation with the generator and frozen representation. The single nonzero signal-amplitude level was one residual standard deviation along a seeded direction. Steps were placed after Columns 12, 27 and 42; other patterns were constant, linear drift, nonlinear drift and linear drift plus a step. Geometry and weights came from matched Wikimedia only. No corresponding Zenodo simulation grid was run.

Each replicate used 100 permutations, giving minimum attainable p = 1/101. The resulting 0.01 rejection proportions lie at this coarse resolution and do not establish precise calibration at that level. The exercise is preliminary and does not meet the larger 500-replicate/999-permutation target originally proposed. Independent column offsets are not automatically a violation of whole-block exchangeability; their validity depends on the generator and block geometry. The correlated setting used 0.5 column and 0.3 within-column lag correlation, rather than the estimated feature-specific lag parameters.

**S5 Table. Constant-mean simulation rejection proportions at nominal 0.05.** Each cell summarizes 100 replicates. Values describe the simulated settings, not probabilities that the observed manuscript contains a historical change.

| Dependence setting | Width | Raw shape | Normalized shape |
|---|---:|---:|---:|
| Independent | 0.04 | 0.07 | 0.07 |
| Independent column offsets | 0.05 | 0.04 | 0.08 |
| Correlated stress setting | 0.25 | 0.99 | 0.97 |

### S4.3 Corrected B4 numerical results

**S6 Table. Mean component-weighted held-out loss, averaged equally over six folds.** Losses are comparable among models within a source and feature; their raw scale is not shared across sources or feature families. Zenodo shape uses globally fitted representations and remains supplementary.

| Source | Feature | Constant | Linear | Natural spline | Step | Linear + step |
|---|---|---:|---:|---:|---:|---:|
'''
 for (src,feat),g in summary.groupby(['source','feature']):
  d=g.set_index('model');s+='| '+src+' | '+feat+' | '+' | '.join(f"{d.loc[m,'mean_loss']:.6f}" for m in ['constant','linear','smooth','step','linear_plus_step'])+' |\n'
 s+='''
### S4.4 Cut intervals and annotation limitations

Of the 72 fits across the two step-containing families, 71 do not span excluded material. All 36 pure-step intervals are within training columns, approximately 0.030–0.033 column units wide. The sole exception is Zenodo normalized shape with a linear-plus-step model and held-out Columns 19–27: interval 17.983871–29.016667, containing 269 held-out lines. Across five evaluated threshold positions its loss ranges from 1.571472 to 1.618614 (range 0.047141); the midpoint gives 1.588836. These sampled values are not an exhaustive interval bound, and held-out loss must not be used to select the threshold.

The segmentation sampling table contains 18 randomly selected shared columns, six targeted columns (25–30), two Wikimedia-only coverage columns and five quality-extreme selections covering four additional distinct columns. Column 52 is selected for both sources. The annotation template contains 58 source–column entries, all unreviewed. Automated proposals, equal line counts and informal visual checks are not substituted for human reference annotations. No accuracy or corrected-segmentation robustness estimate is reported.
'''
 s=s.replace('with column-score correlations of approximately 0.81–0.87','with descriptive Pearson column-score correlations of approximately 0.81–0.87')
 s=s.replace('Cross-source trajectories were compared at shared physical columns using descriptive correlations.','Cross-source trajectories were compared at shared physical columns using descriptive Pearson correlations; Spearman correlations are retained in the archived comparison outputs. No independent-column correlation p-values or confidence intervals are asserted.')
 s=s.replace('score correlations were approximately','Pearson score correlations were approximately').replace('Matched-Wikimedia correlations were approximately','Matched-Wikimedia Pearson correlations were approximately').replace('Wikimedia score correlations were 1.000','Wikimedia Pearson score correlations were 1.000')
 s=s.replace('It included 52 columns, excluding 16 and 46.','It included 52 columns: Columns 16 and 46 have no image files in either downloaded variant. The provider’s reason for their absence has not been established.')
 s=s.replace('width, raw shape and geometry retained after stroke normalization','width, raw shape and appearance after stroke normalization')
 s=s.replace('The auxiliary sheet grouping requires external verification.','The auxiliary sheet grouping requires external verification. Under the proposed map, a part indicator whose boundary coincides with a sheet boundary is absorbed by unrestricted sheet fixed effects; no transition magnitude adjusted for sheets is claimed.')
 return s
