"""Text-only Methods revision with detailed specifications preserved in SI."""
import re

def restructure_methods(s):
    old=s.split('## Materials and methods\n\n',1)[1].split('\n\n## Results',1)[0]
    def section(title):
        return old.split('### '+title+'\n\n',1)[1].split('\n\n### ',1)[0]
    source=section('Study design and image sources')
    table=source[source.index('**Table 1.'):source.index('\n\n![')]
    figures=source[source.index('![Original'):]
    zenodo=section('Zenodo as a separately fitted analysis')
    fig1d=zenodo[zenodo.index('!['):].replace('Independent Wikimedia and Zenodo analysis paths','Separately fitted Wikimedia and Zenodo analysis paths').replace('Two sources, independently fitted analyses','Two sources, separately fitted analyses')
    units=section('Component extraction and line units')
    fig2=units[units.index('![Scroll'):]
    new='''### Data and study design

The primary input was the Wikimedia Commons file “Great Isaiah Scroll.jpg” [5], a 12,540 × 3,960-pixel composite depicting 54 columns, with character height approximately 15–20 pixels. A separately fitted analysis used cleaned binary column images from Zenodo record 4469996 [6]. Zenodo includes upstream BiNet binarization and provider cleaning; it represents the same manuscript, and independent photographic acquisition has not been established. The neural-free claim therefore applies to the primary Wikimedia pipeline.

The Zenodo analysis was frozen before numerical comparison; no fitted Wikimedia dictionary, PCA transform, centroid or cut was transferred to it. Columns 16 and 46 were absent from the downloaded Zenodo variants. After disagreement in localization was observed, an exploratory matched-column Wikimedia run removed those columns and refitted learned quantities, reusing verified component measurements and segmentation. Table 1 summarizes the three runs; detailed provenance is retained in S1 and S6 Appendices.

'''+table+'''

The workflow comprises data preparation, statistical analysis and inference (Fig 1). Preparation produces component and line measurements; analysis estimates spatial structure; assessment examines consistency and sensitivity. The primary JPEG analysis is supported by matched-column and cross-source comparisons. Later drift simulations and predictive model comparisons are exploratory validation, while the provisional line correspondence and working-sheet grouping remain supplementary assessments.

'''+figures+'\n\n'+fig1d+'''

### Component and line measurements

Components are connected image objects, not guaranteed individual letters. They retain source coordinates, allowing their measurements to be aggregated into lines and columns and traced back to the image (Fig 2). For Wikimedia, parchment masking, local adaptive thresholding and geometric filtering preceded normalization to 32 × 32-pixel component patches with preserved aspect ratio.

Line detection used smoothed component-derived horizontal profiles, autocorrelation-based pitch estimation and local offsets from overlapping vertical strips. Components were assigned to nearby line centers under distance and support rules; unassigned interlinear material and border-touching components were excluded. Zenodo preparation bypassed composite extraction, parchment masking and thresholding. Its component geometry was adapted using a source-pitch/reference-pitch ratio, without resizing or rebinarizing the source images; component patches were normalized as in Wikimedia. Thresholds, scale settings and fallback rules appear in S1 Appendix.

Lines retain within-column variation and supply the measurement units for spatial scans and snippet evaluation. The earlier whole-column baseline uses a different feature summary, so comparison between resolutions is descriptive. Selected segmentation overlays were inspected, but no reference annotations were obtained; segmentation error and sensitivity to verified corrections remain unquantified (S4 Appendix).

'''+fig2+'''

### Feature representations and unsupervised fitting

Three representations were analyzed separately. Relative width was ink area divided by skeleton-pixel count within a normalized component patch, a dimensionless measure of image appearance. Raw shape used a 128-dimensional HOG descriptor. Stroke-normalized shape applied HOG after skeletonization and fixed-kernel dilation, reducing width variation without guaranteeing invariance to thickness or imaging. Exact descriptor and redraw settings are given in S1 Appendix.

Separate MiniBatchKMeans dictionaries of 30 component types were fitted for raw and normalized shape. Each descriptor was centered on its assigned type centroid and transformed by whitened PCA retaining 80% of residual variance. These types are descriptor clusters without alphabet identities. Residual centering reduces between-centroid differences but is not proven to eliminate spelling or component-frequency effects. Line vectors were means of retained component vectors, weighted in subsequent analysis by component counts. Width followed a separate scalar path, standardized on the fitting material and averaged within lines.

**Unsupervised fitting and declared choices.** No transcription, lexicon, alphabet labels, writer assignments or externally supplied transition boundary supervised feature learning or partition estimation. Thresholds, dictionary sizes and descriptors were chosen during exploratory development on this manuscript, with published findings known. The working sheet map entered only auxiliary assessment. These choices distinguish label-free fitting from an assumption-free procedure.

### Spatial grouping and partition estimation

Component-type clustering supplied the shape representation; it did not assign writers. The descriptive whole-column baseline used 80 component types, transformed and standardized type-frequency vectors, and Ward hierarchical clustering with an explicitly requested two-group display. The line analysis instead estimated one strongest positional split separately for each feature and source.

For each admissible cut in physical sequence, a component-weighted between-part/within-part separation statistic was calculated. Its maximizing cut defined two contiguous positional parts. We call the statistic F-like because inference used permutation rather than an analytical F distribution. The exact formula, edge-margin rule and multi-line sensitivity units appear in S1 Appendix. The scan does not estimate an unrestricted number of parts or distinguish an abrupt step from gradual variation.

### Statistical assessment and cross-source comparison

For each main scan test, 10,000 permutations reordered intact columns and repeated the complete eligible cut search. All constituent line vectors moved together, preserving within-column sequence and dependence. The observed maximum was compared with permutation maxima using p = (K + 1)/(M + 1), where K counts equal-or-larger maxima and M is the number of permutations. This assessment assumes exchangeability of column blocks under the null and is conditional on the fitted representation. Auxiliary permutations used an externally unverified working-sheet grouping (S1 Appendix).

Conditional localization assessment used 1,000 resamples of components within lines or of lines within columns with sampled indices sorted, holding the fitted representation fixed. Each resample reconstructed line summaries where applicable and repeated the scan. These procedures quantify conditional cut variability; they omit uncertainty from preprocessing and representation selection.

Held-out trajectories removed the target column before fitting the representation, standardizations, cut and part centroids. Held-out line vectors were projected onto the difference between training-derived part centroids and summarized by physical column. Cross-source comparisons used descriptive Pearson correlations over shared columns and within outer regions; archived Spearman results provide supplementary summaries. Score scales are model-specific. No independent-column correlation p-values or confidence intervals are claimed.

Partition agreement used pair-counting Jaccard and adjusted Rand index on common columns whose lines all lay on one side of both source-specific cuts. Columns intersected by either cut were excluded. These metrics describe agreement between estimated positional partitions, without treating column pairs as independent replicates. Physical line matching was only partially reviewed, so line-level agreement remains provisional (S2 Appendix). Score and metric formulas are retained in S6 Appendix.

### Exploratory validation and internal consistency

A subsequent validation plan was frozen before its outcome-producing analyses. Preliminary simulations assessed the scan under constant means, smooth drift, steps and combined patterns, with independent or correlated variation. The exercise used matched-Wikimedia line geometry and fixed representations, with 100 replicates and 100 column-block permutations per replicate. The correlated stress setting was not a calibration at the exact feature-specific estimated dependence parameters. Scenario definitions and the limited Monte Carlo scope appear in S4 Appendix.

Predictive comparison fitted constant, linear, natural cubic spline, step and linear-plus-step models using six contiguous held-out blocks with adjacent one-column buffers. Wikimedia representations and both sources’ width standardizations were fitted on training components only. Supplementary Zenodo shape evaluation used globally fitted representations and therefore retained representation leakage. Loss was component-weighted squared error summed over response dimensions, averaged equally across the six folds. Comparisons used the same held-out material within each source and feature; overlapping training sets precluded treating folds as independent replicates for significance or equivalence testing. Fold boundaries, spline correction and cut-interval sensitivity are specified in S4 and S6 Appendices.

Snippet evaluation withheld columns or auxiliary working-sheet groups before fitting. Short line sequences were assigned to the nearest training-derived part centroid and compared with the positional side implied by the training cut. Ambiguous reference cases were excluded and counted in coverage. This measures internal consistency rather than external attribution accuracy; overlapping snippets are dependent. Length settings, score definitions and coverage rules are retained in S1 and S6 Appendices.
'''
    detail='''\n\n## S6 Appendix. Additional data and assessment specifications

### S6.1 Image provenance and preparation

The primary Wikimedia image was downloaded on 5 October 2026, as confirmed by the author, and its identity was recorded by checksum. Columns 16 and 46 have no files in either downloaded Zenodo variant; the provider’s reason for their absence has not been established. The matched Wikimedia run reused verified measurements and segmentation and was not a second clean image-to-results execution. No new multispectral or physical measurements were collected.

For Zenodo, the variant-wide geometric scale ratio was median estimated source pitch divided by the fixed 36-pixel reference pitch. Images were not resized or rebinarized for this adaptation; normalized component patches were generated as in the Wikimedia pipeline.

### S6.2 Held-out scoring and snippet settings

'''+section('Held-out trajectories and snippet agreement')+'''

### S6.3 Cross-source metric definitions

'''+section('Cross-source comparison')+'''

### S6.4 Simulation and predictive comparison specifications

'''+section('Exploratory calibration and predictive model comparison')+'\n'
    s=s.replace('## Materials and methods\n\n'+old,'## Materials and methods\n\n'+new.strip(),1)
    s += detail
    s=s.replace('## Submission declarations to complete','**S6 Appendix. Additional data and assessment specifications.** Image provenance, source adaptation, held-out scores, agreement metrics and exploratory validation settings.\n\n## Submission declarations to complete',1)
    return s
