"""Text-only Results restructuring; preserve archived results and image assets."""
import re

def restructure(s):
    old=s.split('## Results\n\n',1)[1].split('\n\n## Discussion',1)[0]
    def section(title):
        return old.split('### '+title+'\n\n',1)[1].split('\n\n### ',1)[0]
    def figure(file, caption_prefix):
        img=re.search(r'!\[[^\n]*\]\('+re.escape(file)+r'\)',old).group()
        cap=next(x for x in old.split('\n\n') if x.startswith('**'+caption_prefix))
        return img+'\n\n'+cap
    cuts=section('Primary finding of broad spatial separation')
    table2=cuts[cuts.index('**Table 2.'):cuts.index('\n\nThe separately fitted')]
    validation=section('Exploratory validation of transition interpretation')
    table3=validation[validation.index('**Table 4.'):validation.index('\n\nAll pure-step')].replace('**Table 4.','**Table 3.',1)
    fig3=figure('visual_11.png','Fig 3.')
    fig4=figure('visual_12.png','Fig 4.')
    fig4b=figure('visual_09.png','Fig 4B.')
    fig5=figure('visual_13.png','Fig 5.')
    fig6=figure('visual_17.png','Fig 6C.').replace('**Fig 6C.','**Fig 6.',1)
    fig6=fig6.replace('**Fig 6. Cross-source agreement and local differences.** Matched Wikimedia and cleaned Zenodo trajectories are shown for width, raw shape and normalized shape.','**Fig 6. Cross-source agreement and local differences.** Matched Wikimedia and cleaned Zenodo trajectories are shown for width, raw shape and normalized shape. Each column is held out when fitting its representation, cut and part centroids; its line scores are then projected onto the fitted centroid-difference axis and summarized by column.',1)
    fig7=figure('visual_16.png','Fig 6B.').replace('**Fig 6B.','**Fig 7.',1)
    fig7=fig7.replace(' The auxiliary sheet-grouping result for normalized shape is weaker (raw p approximately 0.0108).','')
    result='''### Whole-column profiles reveal broad spatial organization

Whole-column profiles provided an initial overview of spatial variation (Fig 3). The correlation matrix and principal-component scores showed broad organization, while perturbation analyses assessed stability of the baseline grouping. That baseline used 80 component types and an explicitly requested two-group Ward display; it did not estimate the number of writers. The subsequent line model used a different, 30-type residual representation, so agreement between resolutions is descriptive rather than a controlled resolution-only comparison. Detailed baseline interpretation is retained in S5 Appendix.

'''+fig3+'''

### Line-level features resolve spatial variation and estimated partitions

The three representations exposed different aspects of image appearance (Fig 4). Relative width described ink area per skeleton length in normalized patches; raw HOG retained geometry and stroke appearance; HOG after skeletonization and redraw reduced width variation without ensuring thickness invariance. All three showed broad spatial structure. Line-level measurements additionally located variation within columns, including all three Zenodo scan maxima inside Column 29. This increase in descriptive resolution does not establish an increase in statistical power over a column-only analysis.

'''+fig4+'''

Illustrative component-shape averages connect these measurements to visible forms (Fig 4B). They compare fixed regions, Columns 1–27 and 28–54, and therefore do not independently validate the scan-estimated boundary. Their provenance and interpretation are detailed in S5 Appendix.

'''+fig4b+'''

The full Wikimedia scans placed their strongest divisions between the end of Column 25 and the beginning of Column 29, depending on the representation (Table 2). Matched Wikimedia shape cuts fell before Column 26, whereas cleaned-Zenodo shape cuts fell inside Column 29. Width cuts occurred within Column 29 in both sources, at different source-specific lines.

'''+table2+'''

Assignment strips summarize these differences directly (Fig 5). Each source and feature supplies one cut maximizing its ordered separation statistic; lines on either side define the estimated positional parts. These assignments are distinct from thresholding held-out scores or clustering lines into writer classes. Width agrees on the homogeneous columns, while shape assigns Columns 26–28 to opposite parts across sources.

'''+fig5+'''

### Cross-source agreement preserves broad structure but localizes disagreement

Across the 52 shared columns, matched-Wikimedia and cleaned-Zenodo column scores had descriptive Pearson correlations of approximately 0.83 for width, 0.87 for raw shape and 0.81 for normalized shape (Fig 6). Agreement was weaker within the outer regions: matched raw-shape correlations were approximately 0.50 in Columns 1–24 and 0.67 in Columns 31–54. Whole-scroll correlation therefore primarily supports the broad pattern, rather than uniformly strong local correspondence.

'''+fig6+'''

The near-zero Wikimedia raw-shape scores in Columns 26–28 were not reproduced in Zenodo, where those columns remained on the earlier-part side of the fitted score axis. A source-invariant three-column transition zone is therefore unsupported. Removing Columns 16 and 46 from Wikimedia did not resolve the discrepancy: width and normalized-shape cuts were unchanged, and the raw-shape maximum moved along a nearly flat peak to the boundary before Column 26. Detailed full-versus-matched comparisons appear in S5 Appendix.

Column 29 intersected at least one source cut for each representation and was excluded from the primary partition comparison. Across the remaining 51 columns, width assignments agreed throughout (Jaccard = ARI = 1). Both shape representations differed in Columns 26–28 (Jaccard = 0.794; ARI = 0.774). These measures summarize the agreement of scan-derived partitions; they provide no independent writer ground truth. Provisional line correspondence further localizes disagreement within Column 29, but incomplete review limits that interpretation (S2 Appendix; S3 Fig).

### Statistical assessment supports ordered separation under a specified null

In the full Wikimedia run, each feature had zero equal-or-larger maxima in 10,000 intact-column permutations, giving p = 1/10,001, approximately 0.0001 (Fig 7). This is the Monte Carlo resolution of the procedure. The cleaned-Zenodo column-block tests likewise had no exceedances. Support was sensitive to the grouping preserved by the null; the auxiliary working-sheet result was weaker for normalized shape. Exact grouping results, test families and multiplicity adjustments are reported in S1 Appendix.

'''+fig7+'''

Conditional bootstrap distributions describe how the strongest cut varies when measurements are resampled with the fitted representation held fixed. They reveal feature-dependent localization in the central region but do not establish a source-invariant physical boundary. Permutation and bootstrap results answer different questions: unusual ordered separation under block reordering and variability under conditional resampling. Column reordering disrupts smooth spatial trends as well as abrupt changes, making the calibration below essential to interpretation. Additional scan curves and resampling details appear in S5 Appendix.

### Exploratory validation limits transition interpretation

Preliminary simulations showed the limits of the permutation assessment. At nominal 0.05, constant-mean independent-line scenarios produced rejection proportions of 4% for width and 7% for each shape representation across 100 replicates. Under the correlated stress setting, these increased to 25%, 99% and 97%, respectively. Smooth drift without a discrete step also frequently produced rejection. These results do not establish calibration at the empirically estimated feature-specific dependence parameters, which were not directly simulated (S4 Appendix).

Corrected held-out model comparison showed the clearest predictive improvement for width (Table 3). Relative to a constant, the step model reduced mean fold loss by approximately 23% in matched Wikimedia and 31% in Zenodo; gradual models also improved prediction. For Wikimedia raw and normalized shape, the step-model reductions were only 0.26% and 0.39%. These are descriptive comparisons under the evaluated loss, and establish neither a unique transition form nor an absence of shape structure. Full losses, fold rankings and the supplementary Zenodo shape limitation are reported in S4 and S5 Appendices.

'''+table3+'''

Held-out snippet agreement generally increased with snippet length, but withholding Columns 23–25 shifted the fitted reference partition in one raw-shape comparison. This illustrates why pooled internal agreement should be considered alongside reference stability (S3 Table; S4 Fig). The primary image-to-results workflow completed in minutes on a consumer desktop CPU; runtime, hardware and reproducibility details are reported in S1 Appendix.
'''
    # Preserve secondary evidence in full rather than deleting it during condensation.
    stage=section('What each stage adds to the evidence').replace('Table 3','S7 Table')
    supporting='''\n\n## S5 Appendix. Detailed baseline and spatial comparisons

### S5.1 Whole-column baseline and component illustrations

'''+section('Whole-column analysis reveals the broad organization').split('\n\n![',1)[0]+'''\n\n'''+section('Component-shape examples connect the features to visible forms').split('\n\n![',1)[0]+'''

### S5.2 Source comparisons and column availability

'''+cuts.split('\n\nThe separately fitted',1)[1].split('\n\nFig 6 connects',1)[0].join(['The separately fitted',''])+'''\n\n'''+section('Cross-source robustness and local differences').split('Across the 52 shared columns,',1)[1].split('\n\nColumn 29 was mixed',1)[0].join(['Across the 52 shared columns,',''])+'''

### S5.3 Scan curves and conditional resampling

'''+cuts.split('Fig 6 connects three computations.',1)[1].split('\n\n![',1)[0].join(['The following displays connect three computations.',''])+'''

![Matched-source trajectories with linked local insets](visual_05.png)

![Scan curves and conditional cut-location resampling](visual_06.png)

**S5 Fig. Source trajectories, scan curves and conditional resampling.** Source trajectories repeat archived matched-column scores; linked insets enlarge Columns 25–30. Full-Wikimedia scan curves are divided by each feature’s own maximum for display, not converted into probabilities. Resampling panels show the percentage of 1,000 selected cuts in each column, with the representation fixed. Sorted line-within-column resampling is not a moving-block bootstrap. Shading denotes the inspection region rather than a confidence interval. These views provide additional detail for main Figs 6 and 7.

### S5.4 Information contributed by successive analytical stages

'''+stage+'''

### S5.5 Predictive model rankings and cut-interval sensitivity

'''+validation.split('\n\nCorrected held-out',1)[1].split('\n\n**Table 4.',1)[0].join(['Corrected held-out','']).replace('(Table 4)','(Table 3)')+'\n\n'+validation.split('\n\nAll pure-step',1)[1].join(['All pure-step',''])+'\n'
    s=s.replace('## Results\n\n'+old, '## Results\n\n'+result.strip(),1)
    s += supporting
    marker='## Submission declarations to complete'
    captions='''**S5 Fig. Source trajectories, scan curves and conditional resampling.** Additional views of archived trajectories and scan maxima, with conditional localization distributions.

**S5 Appendix. Detailed baseline and spatial comparisons.** Baseline interpretation, component illustrations, source comparisons, scan displays and predictive model rankings.

**S7 Table. Information contributed by successive analytical stages.** Stage-by-stage evidence and interpretation boundaries.

'''
    s=s.replace(marker,captions+marker,1)
    return s
