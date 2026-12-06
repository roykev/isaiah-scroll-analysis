from pathlib import Path
import re, shutil, csv, json, hashlib, subprocess, base64

root=Path('/workspace/scratch/1814579f301b')
old=root/'deliverables/plos_submission_20261008'
out=root/'deliverables/manuscript_revision_20261011'
out.mkdir(exist_ok=True)
s=(old/'manuscript.md').read_text()

def section(start,end,text):
    global s
    a=s.index(start); b=s.index(end,a)
    s=s[:a]+text.strip()+'\n\n'+s[b:]

section('## Abstract','## Introduction', '''## Abstract

Public manuscript images offer an accessible starting point for computational investigation. We assess how much spatial structure classical unsupervised methods can recover from a modest-resolution photograph of the Great Isaiah Scroll. The primary workflow combines conventional image processing, component clustering and principal component analysis, without transcription, lexicon, alphabet labels, writer assignments, neural models or additional physical measurements. Relative stroke width, raw shape and stroke-normalized shape are summarized at column, line and multi-line scales. Representations fitted without position labels reveal broad spatial variation when mapped onto the scroll. Separately fitted analysis of a published, neurally binarized and cleaned image set supports the broad pattern: descriptive correlations between corresponding column-score profiles range from 0.81 to 0.87, while single-split localization differs between representations. Spatial holdouts, with all learned transformations fitted on training material, support width prediction in both sources. Projected-shape prediction is more consistent in the cleaned images and varies across held-out regions in the photograph. The combination of visual examples, spatial profiles and rigorous assessment identifies shared structure, source-sensitive regions and features associated with the observed variation. Image-appearance effects remain entangled with manuscript variation, and the analyses do not distinguish an abrupt from a gradual change. This case demonstrates an informative first-stage approach to manuscript profiling using accessible imagery and inspectable classical methods, providing focused questions for subsequent specialist investigation.
''')

section('## Introduction','## Materials and methods','''## Introduction

Digitized historical manuscripts create opportunities for computational investigation even when specialized imaging and annotated training collections are unavailable. An ordinary photograph may preserve enough visual information to reveal large-scale organization and identify regions that merit closer examination. The practical question is how far established, inexpensive methods can take an investigation before additional data or more complex models become necessary.

The Great Isaiah Scroll (1QIsaᵃ) offers a relevant case. Popović, Dhali and Schomaker combined neural image binarization, handwriting descriptors and statistical analysis to support a two-scribe interpretation associated with the central division of the scroll [1]. Tobing and Bours subsequently investigated column-based writer identification through unsupervised clustering and cross-dataset evaluation [2]. These studies motivate a complementary question: can accessible imagery and classical, label-free measurements provide a useful spatial profile, and show which aspects depend on image representation and analytical choices?

Our approach combines component geometry, histograms of oriented gradients, clustering, principal component analysis and spatial summaries. The primary image-to-results pipeline operates on one public JPEG using a consumer CPU, with no neural networks, deep learning or additional physical measurements. No transcription, lexicon, alphabet labels or writer assignments enter feature fitting. The contribution is an evaluated workflow for accessible spatial profiling: it connects visible image measurements to broad organization, assesses prediction in withheld regions, and identifies agreement and differences between image representations.

Text-line segmentation is established in historical document analysis, including learning-free approaches [3]. Here, lines provide an intermediate measurement unit between noisy individual components and whole columns. They enable within-column localization and aggregation over short stretches of text. Their increased number improves descriptive resolution; rigorous statistical assessment must still account for grouping and spatial dependence.

We examine the scroll through three complementary views. Representations fitted without position or part labels describe variation before any division is imposed. Ordered single-split scans summarize that variation in a readily inspectable form. Spatial holdouts, source comparison and parameter sensitivity assess how the measured patterns persist under changes in data and analysis. Published interpretations provide context for the resulting profiles, rather than external writer or boundary ground truth.
''')

s=s.replace('A sensitivity study refitted 14 configurations per source, varying dictionary size, filtering, patch size, threshold settings where applicable, and random initialization.','The archived sensitivity study evaluated 15 configurations for Wikimedia and 12 for Zenodo, refitting the learned quantities and varying dictionary size, filtering, patch size, threshold settings where applicable, and random initialization.')
s=s.replace('Predictive evaluation used internal image-derived response variables; no external writer annotations served as targets.','Feature learning was unsupervised. The subsequent predictive assessment regressed internal, image-derived measurements on position; it used no external writer or boundary labels. These are distinct analytical tasks within the workflow.')
s=s.replace('The primary summary here is the ratio of pooled held-out loss to pooled constant-model loss, with per-fold results reported alongside it.','We summarize prediction by the ratio of pooled held-out loss to pooled constant-model loss, with per-fold results reported alongside it. The scalar width and training-derived shape axes are the main displayed responses; the shape-axis analysis was introduced during exploratory development and is not a prospectively designated primary endpoint.')
s=s.replace('The positional predictors were constant, linear, natural cubic spline, step and linear-plus-step models. Spline knots were determined from training positions.','The positional predictors were constant, linear, natural cubic spline, step and linear-plus-step models. The natural cubic spline used four degrees of freedom with training-tercile knots. Fig 6 compares step, linear and spline models; complete targets and model variants are reported in Supporting Information.')

section('### Broad spatial organization from columns to multi-line units','### Single-split summaries', '''### Broad spatial organization from columns to multi-line units

The whole-column analysis provided an initial overview of organization across the scroll (Fig 3). The line representation then supplied local measurements, while aggregation over several lines made their broad spatial variation easier to see.

**Fig 3. Whole-column descriptive organization.** Correlation and principal-component panels from the whole-column baseline. Its 80-type frequency representation differs from the 30-type residual line representation. Physical column order supplies the common spatial reference. The comparison illustrates complementary descriptions rather than isolating the effect of resolution alone.

At nominal ten-line resolution, the displayed shape axes show lower scores in the earlier columns and higher scores across much of the central and later material (Fig 4). Both Wikimedia profiles return toward lower values near the end; this return is weaker in normalized Zenodo shape and absent from its raw-shape profile. The profiles therefore expose variation beyond the central division highlighted by a two-part summary.

The selected ten-line axes are PC1 for Wikimedia raw shape and PC2 for the other three source–feature combinations. They are separately fitted coordinate systems. Across the four combinations, aggregation increases the fraction of unit-vector variance captured by the first three PCs from 11.5–16.6% for single lines to 30.7–36.5% for nominal ten-line units. This describes concentration of variation after averaging, rather than a gain in independent sample size.

The tested position-free single-line clusterings provided limited evidence for two well-separated groups: silhouettes ranged approximately from 0.02 to 0.25, and agreement with scan-derived parts was low (maximum ARI approximately 0.16). These results favor presenting the features as spatial profiles. Neither the clustering nor the smoothed profiles determine whether the underlying change is abrupt or gradual; full clustering details are in S7 Appendix.

**Fig 4. Spatial profiles from position-free shape representations.** Panels show raw and stroke-normalized shape for Wikimedia matched and Zenodo cleaned. Points are non-overlapping, nominal ten-line units; open circles are unweighted means of unit scores within each column. Mean-centered, unwhitened PCA is fitted separately to each source and feature family without position labels. The displayed PC is subsequently selected from PC1–PC3 by absolute Spearman correlation with physical column. Correlations and LOWESS curves (fraction 0.30) are descriptive. Gray gaps mark absent Columns 16 and 46. Unit position follows its first line, and column means are displayed at column centers. All units contribute to these fits; held-out predictive evaluation is presented separately in Fig 6.

''')

s=s.replace('### Single-split summaries localize a source-sensitive central region','### Feature measurements and single-split spatial summaries')
anchor='**Table 2. Strongest one-line scan cuts.**'
s=s.replace(anchor,'''Relative width, raw shape and stroke-normalized shape provide parallel views of the measured appearance. Component examples connect each representation to visible image material; trajectories show its variation along the scroll, and assignment strips summarize the maximizing single-split partitions (Fig 5).

'''+anchor)
s=s.replace('The sources therefore identify a broadly central region but differ in precise shape localization.','The ordered scans identify a broadly central region, with source-sensitive shape localization.')
s=s.replace('The small-patch result establishes a practical sensitivity of the normalization procedure and is retained rather than excluded from the robustness assessment.','The small-patch configuration also changed Wikimedia width localization within Column 28. These outcomes identify patch resolution as a practical sensitivity; their mechanism was not tested. Complete configuration-specific results are retained in Supporting Information.')

section('### Training-only prediction reveals stable and spatially uneven structure','## Discussion', '''### Held-out prediction supports spatial structure across model forms

Position predicted relative width in withheld regions of both image sources (Fig 6). Step, linear and spline models reduced pooled prediction error by approximately 20–23% in Wikimedia and 22–31% in Zenodo relative to a constant. Step and linear models improved width prediction in all six folds in each source; the Wikimedia spline improved in five.

Projected-shape prediction was more consistent in the cleaned representation. In Zenodo, the step model reduced pooled error by 30.5% for raw shape and 23.3% for normalized shape, with improvement in all six folds. Linear and spline models also improved pooled error on both shape targets. In Wikimedia, pooled gains ranged from 4.2% to 15.5% for raw shape and 1.0% to 11.3% for normalized shape, with performance varying across held-out regions. The normalized-shape step and spline models improved in three of six folds. Fig 6 displays every fold alongside the pooled result.

**Fig 6. Predictive structure across spatial holdouts and model forms.** Rows show relative width and the training-derived axes for raw and stroke-normalized shape; columns show the image sources. Step, linear and natural cubic spline models predict the same held-out measurements within each panel. Circles are the six fold-specific loss ratios; diamonds are ratios of pooled component-weighted losses. **Lower is better:** values below one improve on the constant-model reference. Side labels report **percentage reduction in pooled prediction error**, calculated as 100(1 − R), and the number of folds improved. A ratio of 0.772 corresponds to 22.8% lower error; higher reduction percentages indicate larger gains. All learned transformations are fitted on training material. Shape axes are derived from training-part separation and represent specific prediction targets. Folds share training material; counts are descriptive, not independent significance tests. Numerical results and all additional targets are in S1 Table and S2 Appendix.

Full-vector shape losses remained close to the constant-model losses, while some lower-dimensional targets captured clearer predictive structure. Results also varied across PCA targets: Zenodo normalized-shape PCA-1 had a pooled ratio of 1.023 and improved in two folds, whereas the predefined PCA-3/5/10 targets improved in all six. These comparisons show that the visibility of spatial structure depends on the response representation; the targets are not interchangeable measures of total shape information.

The held-out step-model losses were unchanged across the evaluated positions within each selected training-cut interval. This supports numerical stability of those prediction results. The evidence does not select a unique transition form: step, linear and spline models all capture predictive structure, and the descriptive step-versus-ramp analysis gives similar fits. Conditional cut variability and dependence simulations are reported in S3 and S7 Appendices.

### Image appearance and spatial variation overlap

Background brightness and contrast were associated with the Wikimedia measurements. Across matched columns, their correlations with width were approximately 0.70 and 0.73; contrast correlated approximately 0.86 with the raw-shape score. Substantial associations remained within the provisionally identified middle composite strip.

An auxiliary column-level analysis found that appearance-only and linear-position models each predicted width better than a constant. Adding a positional step to the appearance model improved four folds but increased pooled error. Thus, the current evidence establishes informative spatial structure without separating its contribution from acquisition and processing effects. These column-level models use different aggregation and weighting from Fig 6 and are reported separately in S4 Appendix. No corresponding appearance-adjusted shape prediction was performed.

''')

section('## Discussion','## References', '''## Discussion

### Accessible spatial profiling as a research contribution

The Great Isaiah Scroll contains spatially organized visual information that can be recovered with classical methods from a modest public photograph. Column summaries provide an overview; line and multi-line representations expose local variation; and feature-specific trajectories show how width and shape contribute to that organization. Separately fitted analysis of the cleaned image set supports a shared broad pattern while identifying source-sensitive detail. Together, these outputs provide an informative first-stage investigation and a focused basis for further research.

Methodological minimalism is the design principle: begin with measurements adequate to the question and introduce complexity where the evidence shows a need. In the spirit of Occam’s razor, the workflow favors an economical analytical account while leaving historical explanations open. Its value is demonstrated by the spatial information recovered, the inspectability of its measurements and its documented performance. The study does not assign a numerical fraction of the information captured by more elaborate methods or establish performance equivalence to a writer-identification system.

The primary workflow requires no textual recognition, alphabet labels or manuscript-specific linguistic annotations. The resulting accessibility concerns inputs and feature fitting. Generic document-analysis choices and statistical expertise remain important, particularly when separating exploratory description from held-out assessment. This combination makes a practical entry point for researchers working with available images before commissioning additional data collection.

### Feature-level interpretation and cross-source evidence

The three feature families connect numerical profiles to visible image properties. Relative width records stroke appearance; raw HOG describes orientation structure; skeleton redraw changes sensitivity to stroke thickness. Examples from the beginning, middle and end make these measurements inspectable. The method therefore explains which measured properties accompany spatial variation and where they occur.

Cross-source agreement and disagreement contribute different information. Broad profile agreement supports a shared description of organization. Differences around Columns 25–30 and in later-column behavior identify regions where representation matters. Assignment strips make that sensitivity immediately visible. These comparisons guide inspection without requiring a single preferred boundary.

The prediction results further define the method’s practical scope. Width predicts held-out measurements consistently in both sources. Shape-axis prediction is stronger and more consistent in Zenodo, whose upstream preparation includes neural binarization and cleaning; shape gains in the ordinary photograph vary across spatial folds. The primary photograph thus supports useful profiling, while the comparison shows that representation quality and processing can materially affect predictive consistency.

### Rigorous assessment with limited data

Rigorous methodology helps extract a clear evidential account from limited inputs. Spatial holdouts test prediction beyond the fitted regions. Repeated representation fitting keeps held-out components outside learned dictionaries and transformations. Sensitivity analyses identify settings that preserve the pattern and settings that change it. These checks support an assessment of what the workflow recovers without treating every line as an independent observation.

Calibration also identified substantial sensitivity of the shape permutation scan to serial dependence. Those results qualify the archived permutation probabilities and are retained in Supporting Information. The main case rests on spatial profiles, cross-source comparison and held-out prediction. None alone determines whether the underlying variation follows a step, a gradual trend or a more complex process.

### Scope and research priorities

Appearance remains entangled with manuscript variation. Brightness, contrast, thresholding, preservation and writing can affect the same measurements; skeleton normalization and binarization do not isolate their historical causes. The present analyses therefore support feature-level interpretation without attributing the pattern to a writer, pen or ink. A focused next analysis could test whether position improves held-out prediction beyond measured appearance, followed by matched-location inspection using documented acquisition histories.

The study is exploratory and concerns one manuscript. Development occurred with the published central division known; parameter sensitivity does not replace a prospective test. The sources were fitted separately, but independent photographic acquisition has not been documented. The position-free PCA displays use all available material, with position-informed axis selection after fitting; their role is descriptive. Predictive models instead use training-only representations, although the choice to inspect a between-part response axis arose during exploratory development.

Segmentation validation is the immediate measurement priority. A predefined sample reviewed without feature scores or partition displays could quantify missed, split, merged and false lines, then assess their effects on the profiles. Specialist collaboration could also connect the regions and component examples to philological or palaeographical questions. Auxiliary sheet-based analyses require verification of the working sheet map before stronger codicological interpretation.

General usefulness should be tested on additional manuscripts and acquisition conditions selected before viewing model outcomes. Such evaluation could assess transfer across scripts and layouts, and whether detached segments can be associated with their source. The current absence of linguistic labels makes these directions plausible; their performance remains to be measured.

## Conclusions

Public imagery and classical unsupervised feature learning provide an informative spatial profile of the Great Isaiah Scroll. The workflow exposes broad variation without requiring an initial division into two parts, connects that variation to inspectable width and shape measurements, and identifies where separately fitted image representations agree or differ. Spatial holdouts support width prediction in both sources and more consistent projected-shape prediction in the cleaned representation.

The contribution is an accessible first-stage method that turns available images into explicit, testable research questions. It directs attention to shared spatial patterns and source-sensitive regions while keeping transition form and historical interpretation open to further evidence.

''')

# Make regional agreement an explicit outcome, using already computed evidence.
s=s.replace('The combination of visual examples, spatial profiles and rigorous assessment identifies shared structure, source-sensitive regions and features associated with the observed variation.', 'The combination of visual examples, spatial profiles and rigorous assessment distinguishes regions with consistent broad assignments from regions with mixed evidence, and identifies the features associated with those differences.')
s=s.replace('The contribution is an evaluated workflow for accessible spatial profiling: it connects visible image measurements to broad organization, assesses prediction in withheld regions, and identifies agreement and differences between image representations.', 'The contribution is an evaluated workflow for accessible spatial profiling: it connects visible image measurements to broad organization, assesses prediction in withheld regions, and distinguishes areas of cross-source agreement from areas requiring closer investigation. This regional assessment is useful even when the historical cause or exact form of the variation remains unresolved.')
marker='Most tested parameter settings preserved profiles close to baseline'
idx=s.index(marker)
s=s[:idx]+'''The assignment strips provide a regional assessment of comparative stability. Among shared columns, Columns 1–25 and 30–54 retain their respective earlier- and later-part assignments across the sources and all three feature families. Shape assignments disagree in Columns 26–28, while Column 29 contains source- and feature-dependent within-column divisions. This identifies the central material as a priority for matched-location review. Because these assignments follow global single-split fits, their agreement describes stable broad membership rather than independent confirmation at every column or uniform agreement in local shape detail.

'''+s[idx:]
s=s.replace('These comparisons guide inspection without requiring a single preferred boundary.', 'The spatial distribution of agreement is itself an analytical outcome. Regions with consistent broad assignments support a more stable overall description; regions with mixed source or feature evidence identify where additional inspection can be most informative. We use comparative stability in this operational sense, rather than as a calibrated local probability. It can guide inspection without requiring a single preferred boundary or two discrete shape classes.')
s=s.replace('The contribution is an accessible first-stage method that turns available images into explicit, testable research questions.', 'The contribution is an accessible first-stage method that turns available images into explicit, testable research questions and distinguishes regions of more consistent evidence from regions of uncertainty.')
s=s.replace('Shading denotes an inspection region, not a confidence interval.', 'Agreement of the strips identifies consistent broad assignments; differing assignments flag source-sensitive regions. These are comparisons of global partitions, not local confidence probabilities. Shading denotes an inspection region, not a confidence interval.')

# Preserve bibliography and figure numbering; administrative decisions remain outside the prose draft.
(out/'manuscript.md').write_text(s)
shutil.copytree(old/'figures',out/'figures',dirs_exist_ok=True)
shutil.copy2(root/'deliverables/visuals_20261008/fig04_unified_spatial_profiles.png',out/'figures/Fig5.png')
(out/'figures/Fig5.svg').unlink(missing_ok=True)
from PIL import Image
Image.open(out/'figures/Fig5.png').save(out/'figures/Fig5.tif',compression='tiff_lzw')
for ext in ['png','svg','tif']:
    shutil.copy2(root/f'deliverables/fig6_model_comparison_v001/Fig6.{ext}',out/f'figures/Fig6.{ext}')
ill=re.sub(r'(?m)^\*\*Fig ([1-6])\.',lambda m:f'![](figures/Fig{m[1]}.png)\n\n'+m[0],s)
(out/'illustrated_manuscript.md').write_text(ill)

# Synchronize supplementary methods, tables and evidence scope.
si=(old/'supporting_information.md').read_text()
ta=si.index('**S1 Table.');tb=si.index('For fold f,',ta)
rows=list(csv.DictReader(open(root/'deliverables/fig6_model_comparison_v001/figure_summary.csv')))
# Use audited table schema rather than a formatting export.
ev=root/'review_manuscript_evidence/manuscript_evidence_v001_20261011T065820Z'
rows=list(csv.DictReader(open(ev/'tables/fig6_data.csv')))
table='''**S1 Table. Positional-model prediction relative to a constant.** Ratios pool component-weighted held-out squared losses over six folds. Lower ratios indicate better prediction; percentage reduction is 100(1 − R). Fold counts are descriptive.

| Source | Response | Model | Pooled ratio | Error reduction | Folds improved |
|---|---|---|---:|---:|---:|
'''
for r in rows:
    source={'wikimedia_matched':'Wikimedia','zenodo_cleaned':'Zenodo'}[r['source']]
    target={'stroke_width':'Width','shape_raw':'Raw-shape axis','shape_stroke_normalized':'Normalized-shape axis'}[r['feature']]
    model={'smooth':'Spline','linear':'Linear','step':'Step'}[r['model']]
    table+=f"| {source} | {target} | {model} | {float(r['pooled_R']):.3f} | {float(r['error_reduction_pct']):.1f}% | {r['folds_improved']}/6 |\n"
si=si[:ta]+table+'\n'+si[tb:]
oldphoto='Photographic diagnostics examined background brightness, contrast and a sharpness proxy in the Wikimedia composite. Their associations with width and shape do not identify photography as the cause. Appearance-plus-position regressions cannot distinguish imaging, preservation and writing effects with these observations. Perturbation experiments were proposed but not performed.'
newphoto='''Photographic diagnostics measured background brightness, contrast (background minus ink mean) and a Laplacian-variance sharpness proxy in the matched Wikimedia columns. The response was component-weighted column-mean width. Six spatial folds with a one-column buffer matched the predictive evaluation's geographic blocks, but model fitting and held-out loss gave equal weight to columns. Covariate standardization and step selection used training material only.

The pooled loss ratio was 0.423 for appearance-only versus constant and 0.294 for linear position versus constant. Both improved all six folds. Adding a training-selected step to appearance produced a pooled ratio of 1.352 relative to appearance alone, improving four folds and deteriorating sharply in the central holdout. These are column-weighted comparisons and must not be merged with the component-weighted line-level results in S1 Table. Appearance plus linear or spline position was not evaluated, nor was appearance-adjusted shape prediction.

Composite strips were provisionally assigned as Columns 1–22, 23–37 and 38–54 by an image-geometry heuristic. These indicators were not included in predictive models, and their assignment requires visual verification. Appearance associations do not identify photography as a cause; the measured covariates can reflect acquisition, preservation and manuscript properties. No residualization or causal imaging intervention was performed.'''
assert oldphoto in si;si=si.replace(oldphoto,newphoto)
si=si.replace('The archived whole-column baseline uses different features from the line model and explicitly displays two groups. It is supplementary descriptive context rather than proof that line resolution independently discovers two classes.','The whole-column baseline uses different features from the line model and explicitly displays two groups. Its overview is retained in main Fig 3; its stability display is supplementary. It does not establish that line resolution independently discovers two classes.')
si=si.replace('Auxiliary working-sheet permutations remain conditional on an externally unverified grouping and are not promoted to primary evidence.','Auxiliary working-sheet permutations use visually inferred first-column positions (1, 4, 8, 12, 16, 20, 23, 26, 28, 31, 34, 37, 40, 44, 47, 50, 53). This map lacks verification against an authoritative published source. These permutations remain conditional on that working grouping and are not promoted to primary evidence.')
add='''### Single-line clustering and descriptive step–ramp comparison

The position-free single-line clustering analysis examined k = 2, with k = 3 and 4 as secondary variants, using PC3/5/10 and the original whitened representation. Across the evaluated two-group solutions, silhouette values ranged approximately from 0.02 to 0.25 and the maximum ARI with the positional scan partition was approximately 0.16. The resampling assessment was conditional on fitted component dictionaries. These results do not establish unimodality and are not numerical clustering results for five- or ten-line units.

An exploratory step–ramp comparison used the full-data ten-line PCA responses. Whole-column step candidates were defined by membership on either side of an observed physical-column boundary; missing columns retained their physical numbering. Corrected best boundaries were 19|20 for both Wikimedia shape responses and 26|27 for both Zenodo responses. Ramp-to-step residual-sum-of-squares ratios were 0.932, 1.005, 0.985 and 0.956 for Wikimedia raw, Wikimedia normalized, Zenodo raw and Zenodo normalized shape, respectively. Other step boundaries fitted within approximately 1–4% of the best residual error. These in-sample summaries are separate from both the original residual-vector scans and training-only prediction.

Ramp-width bootstrap intervals were conditional on the selected representation and ramp family. The candidate ramp grid did not contain a zero-width step, and these intervals do not test or reject a step. Local contrast and slope tests likewise do not prove smoothness when their null is not rejected. Auxiliary association tests using working-sheet blocks inherit the unverified sheet map and block-dependence assumptions.

### Parameter sensitivity inventory

The archived sweep contains 15 Wikimedia and 12 Zenodo configurations, rather than an identical grid for both sources. Most yielded profiles close to baseline. The 24-pixel patch configuration uses a 16-pixel inner extent, compared with the baseline 32-pixel canvas and 24-pixel inner extent. Its normalized Zenodo cut moved to Column 8 and its profile correlation with baseline fell to approximately 0.47. Wikimedia width localization also changed within Column 28. A configuration marked as completed in the execution table is not thereby statistically or substantively stable. The cause of these sensitivities was not experimentally isolated.

'''
pos=si.index('## References');si=si[:pos]+add+si[pos:]
(out/'supporting_information.md').write_text(si)

# Preserve established LTR visual styling and embed all figures for a portable HTML reading copy.
prior=(old/'illustrated_manuscript.html').read_text()
css=re.search(r'<style>(.*?)</style>',prior,re.S).group(1)
css+='\nfigcaption,.caption{font:15px/1.5 Arial,sans-serif;color:#435e61} p:has(>strong:first-child){break-inside:avoid} '
for name in ['illustrated_manuscript','supporting_information']:
    html=subprocess.run(['pandoc',str(out/f'{name}.md'),'-f','markdown','-t','html5','--mathml'],check=True,capture_output=True,text=True).stdout
    def emb(m):
        f=out/m[1]
        if not f.is_file(): raise FileNotFoundError(f)
        return 'src="data:image/png;base64,'+base64.b64encode(f.read_bytes()).decode()+'"'
    html=re.sub(r'src="(figures/[^\"]+)"',emb,html)
    (out/f'{name}.html').write_text('<!doctype html><html lang="en" dir="ltr"><head><meta charset="utf-8"><title>Minimalist spatial profiling of the Great Isaiah Scroll</title><style>'+css+'</style></head><body>'+html+'</body></html>')

shutil.copy2(old/'author_declarations.md',out/'author_declarations.md')
shutil.copy2(ev/'tables/fig6_data.csv',out/'fig6_model_comparison.csv')
shutil.copy2(ev/'tables/supp_predictive_all_targets.csv',out/'supp_predictive_all_targets.csv')
shutil.copy2(ev/'tables/appearance_audit_derived_ratios.csv',out/'appearance_audit_derived_ratios.csv')
print('Written',out)
print('Main words:',len(s.split()),'abstract:',len(s.split('## Abstract')[1].split('## Introduction')[0].split()))
