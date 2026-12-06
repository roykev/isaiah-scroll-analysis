from pathlib import Path
import re,subprocess,base64,html,fitz,os
from lxml import etree
from reportlab.platypus import SimpleDocTemplate,Paragraph,Spacer,Image as RLImage,Table,TableStyle,PageBreak,KeepTogether
from reportlab.lib.styles import getSampleStyleSheet,ParagraphStyle
from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.utils import ImageReader
from docx import Document
from docx.shared import Pt,Inches
ROOT=Path('/workspace/scratch/1814579f301b');O=ROOT/'deliverables/illustrated_article';P=ROOT/'deliverables/plos_initial_draft'
# Preserve each figure body; remove preview-page headings/footers only.
v=fitz.open(ROOT/'deliverables/journal_visual_preview/isaiah_visual_review.pdf')
for i,p in (enumerate(v) if os.environ.get("PRESERVE_ARTICLE_FIGURES") != "1" else []):
 r=p.rect;clip=fitz.Rect(0,r.height*.115,r.width,r.height*.945)
 tmp=O/f'visual_{i+1:02}.tmp';tmp.write_bytes(p.get_pixmap(matrix=fitz.Matrix(1.8,1.8),clip=clip,alpha=False).tobytes('png'));tmp.replace(O/f'visual_{i+1:02}.png')
s=(P/'manuscript.md').read_text()
s=s.replace('**Roy Varshavsky¹***','**Roy Varshavsky¹,²***').replace('¹ SASI – Sapir Applied Scientific Institute, [AUTHOR TO CONFIRM: official institutional name, city and country]','¹ Nous Technologies LTD\n\n² SASI – Sapir Applied Scientific Institute')
s=re.sub(r'\*\*Initial manuscript draft —.*?\n\n','**Illustrated initial draft — 6 October 2026.** Main article followed by Supporting Information. Bracketed author fields remain to be completed. All graphics use existing imagery and archived outputs; no new experiments.\n\n',s,count=1,flags=re.S)
# caption paragraph -> actual illustration and declarative caption
replacements={
1:('''![Original public composite and analytical column axis](visual_01.png)

![Three-phase workflow: data preparation, statistical analysis and inference](visual_15.png)

![Wikimedia and Zenodo source examples](visual_03.png)

**Fig 1. Public imagery, computational workflow and source comparison.** Top: original Wikimedia composite and a reordered analytical strip running from Column 1 to 54 left to right. Middle: Phase A organizes image preparation and its visible column, line and component outputs; Phase B builds unsupervised representations, estimates structure and assesses support and stability; Phase C interprets the broad pattern, associated features and source-sensitive regions. Figure references connect the steps to their illustrations. The preparation row depicts a spatial hierarchy; components are computationally extracted before line assignment. Bottom: corresponding Columns 25, 29 and 30 from Wikimedia and Zenodo cleaned images. Characters remain unmirrored; equal column spacing is schematic. Paired source images are displayed at separate scales and are not pixel-registered. Zenodo imagery includes upstream neural binarization and cleaning (Reference 6); reproduction permissions require confirmation before publication.'''),
2:('''![Scroll-to-column zoom with linked line-segmentation detail](visual_14.png)

**Fig 2. From column images to line-level measurements.** Arrows link the selected location in the scroll strip to the upright, unmirrored Column 29 crop, its detected lines, and an enlarged region containing line paths and component boxes. The analytical scroll axis runs 1–54 left to right; text inside the crops is not reversed. The overlay makes the measurement units inspectable. Components have no supplied alphabet identities, and the illustration does not establish segmentation accuracy against annotated ground truth.'''),
3:('''![Matched-source trajectories with linked local insets](visual_05.png)

![Scan curves and conditional cut-location resampling](visual_06.png)

**Fig 3. Broad structure, source-sensitive localization and conditional variability.** Top: matched Wikimedia and Zenodo cleaned trajectories, with linked insets repeating the same values for Columns 25–30. Scores use source- and fold-specific centroid scaling. Missing Columns 16 and 46 remain gaps. Bottom: full-Wikimedia scan curves normalized to each feature’s own maximum, and conditional cut-location resampling distributions. The resampling plots hold representations fixed and group cut locations by column. Shading marks an inspection region, not a confidence interval. These panels assess pattern persistence and localization under different conditions; they do not identify a historical cause.'''),
4:('''![Snippet agreement and unstable reference fold](visual_07.png)

**Fig 4. Snippet agreement and instability of the estimated reference partition.** Raw-shape agreement increases with snippet length in column-held-out and auxiliary working-sheet-held-out evaluation. Lower panels show the fold withholding Columns 23–25 and the training-cut change between full and matched Wikimedia runs. The outcome is agreement with training-derived positional parts, not writer-identification accuracy. Overlapping snippets are dependent, and the working sheet map remains an auxiliary assumption.''')}
for n,rep in replacements.items():s=re.sub(r'\*\*Fig '+str(n)+r'\.\*?.*?(?=\n\n)',lambda m:rep,s,count=1,flags=re.S)
# Add component examples and foreground whole-column evidence in Results.
s=s.replace('For each shape representation, MiniBatchKMeans formed 30 component types.', 'For each shape representation, MiniBatchKMeans formed 30 component types. Fig 2B illustrates actual input components entering this step. Component types are clusters in descriptor space, not named alphabet characters. The displayed examples are input samples rather than verified representatives of the 30 fitted clusters; those representatives require the frozen assignment export.')
# Existing result figures move after the new Results panels.
s=s.replace('Fig 3','Fig 6').replace('Fig 4','Fig 7')
needle='### Width and shape representations'
s=s.replace(needle, """![Examples of components entering the dictionary](visual_10.png)

**Fig 2B. Component examples entering the dictionary.** Thirty illustrative patches from Columns 1, 10, 20, 29, 40 and 50, reconstructed using the archived extraction function. Within each column, five positions were selected at evenly spaced indices in component order sorted by y and x. Source column, component index and bounding box are recorded in the accompanying provenance table. Thirty displayed patches do not imply one representative of each of the 30 learned types. No alphabet annotation is supplied.

"""+needle)
needle='### Manuscript findings: broad spatial separation and associated features'
intro="""### Whole-column analysis: scores, correlation and assignment stability

The initial whole-column analysis provides a coarse overview before line-level localization. Fig 3 reproduces the column-profile correlation matrix, the co-clustering stability panels and the principal-component score plot from the supplied presentation. The correlation matrix displays relationships among column signatures; the stability panels show how often pairs retain a common assignment under component-type omission and subsampling. The principal-component plot displays the dominant direction of column variation, with the original cluster assignments encoded by color.

These panels expose broad structure and its sensitivity to the baseline’s perturbations. Co-clustering frequencies measure assignment stability rather than held-out prediction or correlation. The baseline uses 80 component types and an explicit two-group Ward display, whereas the line model uses 30 component types and residual descriptors. Their agreement is therefore assessed descriptively; a controlled resolution-only comparison was not performed. Numerical values and labels in the presentation panels are retained as supplied, without treating them as newly audited v4 results.

![Whole-column correlation, co-clustering stability and scores](visual_11.png)

**Fig 3. Whole-column analysis from the presentation.** (A) Correlation of column profiles. (B) Pairwise co-clustering stability under type omission and subsampling. (C) Principal-component scores along the scroll, colored by the original cluster assignments. The analytical column order is left to right. The stability panels are assignment-agreement summaries, not a held-out correlation matrix; the baseline grouping does not establish writer identities.

### Three feature families and their spatial profiles

Relative stroke width measures ink area per skeleton length in size-normalized component patches. Its trajectory represents variation in apparent boldness. Raw shape uses HOG descriptors from the normalized patches and retains sensitivity to both geometry and stroke appearance. Stroke-normalized shape applies HOG after skeletonization and fixed-kernel redraw, reducing one source of width variation while retaining potential image-processing effects. Fig 4 shows all three families and their column-level summaries side by side with illustrative component representations.

All three families show broad spatial structure, but their strongest cuts differ (Table 2). Width localizes its change within Column 29 in both sources. Shape has earlier strongest cuts in Wikimedia and later cuts within Column 29 in cleaned Zenodo. Thus, the feature comparison identifies what agrees and what depends on representation; it does not assign a historical cause to any feature.

![Three features and their whole-scroll profiles](visual_12.png)

**Fig 4. Relative width, raw shape and stroke-normalized shape.** The left panels illustrate the input and normalization using the same Column 29 component. The right panels plot the archived matched-Wikimedia and cleaned-Zenodo column summaries. Width is dimensionless and patch-relative; shape scores use source-specific fitted axes. The panels are complementary measurements and must not be interpreted as sharing a common numerical scale.

### Assignment strips summarize the estimated parts

Fig 5 places the independently estimated partitions directly on the scroll axis. Width assigns the same homogeneous columns to the same parts, with the cuts differing inside Column 29. For raw and normalized shape, Columns 26–28 fall into different parts across sources; Column 29 is mixed in Zenodo. Missing comparison columns and mixed columns are shown explicitly. The strips provide the primary visual summary of the partitions, while trajectories and matrices show the measurements and relationships behind them.

![Assignment strips for all three feature families](visual_13.png)

**Fig 5. Estimated positional parts across image sources.** Each feature has a Wikimedia matched row and a Zenodo cleaned row on the same Column 1–54 axis. Colors identify estimated positional parts, not writers. Purple denotes a column intersected by the cut; hatching denotes Columns 16 and 46 excluded from the matched comparison. Red markers locate cuts by source-specific line fraction within a column, not registered physical height. The different shape boundaries and the within-Column-29 width discrepancy are directly visible.

"""
s=s.replace(needle,intro+needle)

# Make the cumulative information gain explicit, without inventing discoveries.
s=s.replace('### Study design and image sources', """### Analytical progression

The workflow has three phases (Fig 1): A, data preparation; B, statistical analysis; and C, inference. Phase A creates localized and inspectable measurements, Phase B estimates and assesses their structure, and Phase C identifies the findings and limitations supported by those results. Component extraction and line segmentation create inspectable measurement units. Whole-column profiles summarize large-scale relationships; stability perturbations examine persistence of the baseline grouping. Line-level scans then add spatial resolution within columns. Separating width, raw shape and normalized shape identifies which measurements carry the pattern. Independent source analyses test persistence across image representations, and resampling and held-out analyses expose the conditions under which conclusions remain stable. These steps answer complementary questions; no step alone establishes historical writer identity.

### Study design and image sources""")
s=s.replace('### Whole-column analysis: scores, correlation and assignment stability','### Whole-column analysis reveals the broad organization')
s=s.replace('### Three feature families and their spatial profiles','### Feature separation identifies the measurements associated with the pattern')
s=s.replace('### Where column and line analyses agree and differ','### Line analysis adds within-column localization')
s=s.replace('### Where image sources agree and differ','### Cross-source comparison separates shared structure from source-sensitive detail')
s=s.replace('### Held-out agreement and a fold-specific instability','### Held-out evaluation reveals snippet consistency and reference instability')
progression="""### What each stage adds to the evidence

Table 4 summarizes the cumulative contribution of the methodological steps. Their value lies in narrowing the next research question: first where structure appears, then which measurements carry it, where its localization changes, and which assumptions limit interpretation.

**Table 4. Information contributed by successive analytical stages.**

| Stage | Additional information | Observed evidence in this study | Interpretation boundary |
|---|---|---|---|
| Component and line extraction | Visible, localized measurement units | Component patches, line paths and source coordinates | Creates measurements; does not validate alphabet identities or segmentation accuracy |
| Whole-column profiles and scores | Broad spatial organization | Correlation matrix, PC1 scores and original group assignments | Baseline uses an explicit two-group display |
| Co-clustering stability | Persistence of pair assignments under perturbation | PPT type-omission and subsampling matrices | Stability under these perturbations is not writer ground truth |
| Line-level scans | Localization within a column | Zenodo maxima occur inside Column 29 | More units do not imply more independent observations |
| Width versus raw and normalized shape | Which measured appearance features carry the division | All three show structure; strongest cut locations differ | Association does not identify pen, ink, preservation or writer as cause |
| Independent image-source fits | Shared pattern versus representation sensitivity | Broad correlated trajectories; different shape cut locations | Same manuscript; acquisition and preprocessing effects are not isolated |
| Maximum-statistic block permutations | Unusual ordered separation under the specified null | Main column-block tests have zero exceedances in 10,000 shuffles | Does not prove a discrete historical break or account for all exploratory selection |
| Conditional cut resampling | Sensitivity of localization to resampling | Distributions concentrated in the central region, with feature-dependent spread | Conditional on fixed preprocessing and representations |
| Held-out snippets and fold inspection | Internal consistency and dependence on the fitted reference | Agreement rises with length; withholding Columns 23–25 can reverse their reference side | Not external attribution accuracy |
| Partition-agreement strips | A direct spatial map of cross-source assignment disagreement | Shape differs in Columns 26–28; width differs within Column 29 | Standardizes the cut discrepancy rather than supplying independent causal evidence |

"""
s=s.replace('## Discussion',progression+'## Discussion',1)

# Keep snippet evaluation secondary: move detailed table and figure to Supporting Information.
start=s.index('### Held-out evaluation reveals snippet consistency and reference instability')
end=s.index('### Computational feasibility',start)
snippet_section=s[start:end]
s=s[:start]+"""### Held-out internal consistency

Held-out snippet agreement generally increased with snippet length. Its interpretation nevertheless depended on stable training-derived reference parts: withholding Columns 23–25 shifted the raw-shape training cut and reversed their reference side in the matched-run comparison. These results support inspecting reference stability alongside pooled agreement. Detailed values, denominators and the affected-fold visualization are provided in S3 Table and S4 Fig in Supporting Information.

"""+s[end:]
s=s.replace('Table 4 summarizes','Table 3 summarizes').replace('**Table 4. Information','**Table 3. Information')
snippet_section=snippet_section.replace('### Held-out evaluation reveals snippet consistency and reference instability','## S3 Table and S4 Fig. Held-out snippet evaluation').replace('Table 3','S3 Table').replace('Fig 7','S4 Fig')

# Abstract foregrounds the finding; implementation specifications stay in the supplement.
a=s.index('## Abstract');b=s.index('## Introduction',a)
s=s[:a]+"""## Abstract

Can public manuscript images and simple algorithms recover a useful part of the structure revealed by more elaborate computational investigations? Guided by Occam’s razor, we evaluate a fully unsupervised analysis of the Great Isaiah Scroll that combines classical machine learning with rigorous statistical assessment. The primary workflow uses an ordinary public photograph of limited resolution, requires no transcription, lexicon, alphabet or writer labels, and runs in minutes on a consumer CPU without neural models or additional physical measurements. Internal statistical assessments and cross-source consistency measures evaluate the results without external writer or boundary ground truth. The analysis recovers a broad spatial division corresponding approximately to a principal pattern reported in earlier computational research. Independently fitted analysis of a second, previously binarized image representation supports the broad pattern, with column-score correlations of approximately 0.81–0.87, while differing in the precise location of the strongest division. Separate visual measurements make the pattern inspectable and identify where agreement persists, where localization is source-sensitive, and where further investigation is needed. This case demonstrates the value of methodological minimalism as a first stage of manuscript research: accessible data and established methods can provide an informative overall picture while exposing its limits. Writer attribution, historical causes and generalization to other manuscripts remain outside the demonstrated result.

"""+s[b:]
a=s.index('### Computational feasibility');b=s.index('### What each stage adds',a)
s=s[:a]+"""### Computational feasibility

The primary workflow completed a clean image-to-results run in minutes on a consumer desktop CPU. Regenerated crops and numerical outputs matched the preceding archived run. Exact timing, hardware, threading, memory use, reproduction checks and the author-reported initial development interval are documented in S1 Appendix. These observations establish practical feasibility in the recorded environment, rather than a benchmark advantage over earlier systems.

"""+s[b:]

# Publication refinements: linked locations, three-region examples, evidence panels and Zenodo design.
s=s.replace('**Fig 2B. Component examples entering the dictionary.** Thirty illustrative patches', '**Fig 2B. Component examples entering the dictionary.** Arrows link each group of patches to its actual source column on the scroll strip. Thirty illustrative patches')
s=s.replace('**Fig 3. Whole-column analysis from the presentation.** (A) Correlation of column profiles. (B) Pairwise co-clustering stability under type omission and subsampling. (C) Principal-component scores along the scroll, colored by the original cluster assignments.', '**Fig 3. Whole-column analysis from the presentation.** (A) Correlation of column profiles. (B) Principal-component scores colored by the original cluster assignments. The matrix columns, PCA bar centers and scroll strip share the same Column 1–54 horizontal coordinates. (C) Pairwise co-clustering stability under type omission and subsampling. The original raster plot areas are aligned for display; numerical data have not been reconstructed from their colors.')
s=s.replace('The left panels illustrate the input and normalization using the same Column 29 component.', 'The left panels show illustrative early (Column 1), middle (Column 29) and late (Column 50) components, with the same three specimens used across feature rows. Patch-relative widths are shown for those specimens, and the normalized row shows their skeleton-redrawn versions. The specimens are not matched alphabet classes or representative regional averages.')
s=s.replace('Fig 4 shows all three families and their column-level summaries side by side with illustrative component representations.', 'Fig 4 shows all three families and their column-level summaries beside traceable early, middle and late component examples. These examples demonstrate the operations on visible forms without treating different specimens as matched characters.')
zenodo="""### Zenodo as a separately fitted analysis

The cleaned Zenodo images form a complete second analysis of the same manuscript, with their own component and line extraction, feature fitting, ordered scans, permutations, conditional resampling and held-out evaluation. The source-specific preparation bypasses the JPEG parchment and ink-thresholding stages and estimates its own reference-scale adaptation. No fitted Wikimedia dictionary, PCA transform, centroid or cut is transferred to Zenodo. Published writer assignments and the literature boundary are not used as target labels.

The shared downstream architecture permits comparison, but upstream differences remain: the Zenodo images have provider binarization and cleaning, while Wikimedia retains photographic background and tone. Fig 1D makes the two computational paths explicit. Results are first obtained within each source and then compared on common physical columns. This provides a test of persistence across representations of one manuscript, not replication on a second manuscript or proof of independently acquired photography.

![Independent Wikimedia and Zenodo analysis paths](visual_18.png)

**Fig 1D. Two sources, independently fitted analyses.** Wikimedia and Zenodo cleaned inputs pass through source-appropriate preparation and independent model fitting and assessment. The frozen results are compared afterwards. Wikimedia’s matched-column sensitivity addresses unequal column availability; it does not transfer learned models between sources. Zenodo source: Reference 6, DOI 10.5281/zenodo.4469996.

"""
s=s.replace('### Component extraction and line units',zenodo+'### Component extraction and line units',1)
stat="""The paired panels in Fig 6B distinguish strength of ordered separation from uncertainty in localization. Permutation histograms show maximum scan statistics after column-block shuffling, with the observed maximum marked in red. Bootstrap histograms show how the selected cut changes under component-within-line resampling, with the observed cut marked at its line-fraction position. A concentration of bootstrap cuts is evidence about conditional localization stability; the tail position in the permutation distribution provides the corresponding null assessment.

![Permutation maxima and conditional bootstrap cut distributions with observed markers](visual_16.png)

**Fig 6B. Statistical signal and conditional localization.** Left: full-Wikimedia column-block permutation maxima, with the actual observed statistic marked for each feature. All three have zero exceedances in 10,000 permutations under this null. Right: 1,000 conditional component-within-line bootstrap cut locations, aggregated by column, with the observed cut marked in red. Within each column cell, the marker uses the line fraction. The auxiliary sheet-grouping result for normalized shape is weaker (raw p approximately 0.0108). Conditional localization and permutation significance answer different questions; neither determines historical cause.

"""
s=s.replace('### Methodological findings: statistical support and sensitivity\n\n','### Methodological findings: statistical support and sensitivity\n\n'+stat,1)
source="""Fig 6C aligns the three feature trajectories with their source-specific assignment strips and enlarged views of Columns 25–30. The full-length curves show shared structure; the strips locate different positional assignments; the insets expose the local discrepancy without hiding it inside an overall correlation coefficient. The inset values repeat the whole-scroll trajectories and are not a separate experiment.

![Source trajectories, assignment strips and local comparison insets](visual_17.png)

**Fig 6C. Cross-source agreement and local differences.** Matched Wikimedia and cleaned Zenodo trajectories are shown for width, raw shape and normalized shape. Miniature W/Z strips below each full-length plot retain the same column coordinate and show the estimated parts; purple indicates a mixed column and white gaps indicate excluded Columns 16 and 46. Linked local panels repeat Columns 25–30. Scores use each model’s own axes, so the comparison concerns spatial patterns and assignments rather than equality in a shared physical unit.

"""
s=s.replace('### Cross-source comparison separates shared structure from source-sensitive detail\n\n','### Cross-source comparison separates shared structure from source-sensitive detail\n\n'+source,1)

# check replacement matched each figure exactly
for n in [1,3,5,6,14,15]:assert f'visual_{n:02}.png' in s, n
supp=(P/'supporting_information.md').read_text();supp=supp.replace('# Supporting information','# Supporting Information',1)
supp=supp.replace('### S2.4 Local agreement and its interpretation','''![Provisional global and local partition agreement](visual_08.png)

**S3 Fig. Provisional line-level agreement.** Incident-pair Jaccard and local assignment-disagreement fractions along the scroll. Gaps indicate no accepted line matches. The current mapping includes both reviewed matches and pairs accepted by an equal-count rule; see the coverage and provenance discussion below.

### S2.4 Local agreement and its interpretation''')
supp+='\n\n'+snippet_section
# Character-shape examples belong in main Results; retain the supplied PPT panel unchanged.
(O/'visual_09.png').write_bytes((ROOT/'ppt_inspect/image6.png').read_bytes())
shape_section="""### Component-shape examples connect the features to visible forms

The paired shape averages in Fig 4B make the abstract descriptors visually inspectable. Each displayed example places the average patch from Columns 1–27 above the corresponding average from Columns 28–54, followed by a difference image. This presentation allows readers to inspect the spatial pattern of differences in stroke appearance and component geometry, alongside the width and shape trajectories. It provides a visual link between the measurements and the manuscript images.

These examples come from the supplied exploratory presentation and use its fixed division at Columns 27/28. They are illustrative group averages, rather than individual letter specimens or identified alphabet classes. Their selection and original statistic labels are retained as historical output; they are not used here as an additional significance test or independent evidence for the current scan boundary.

![Paired component-shape averages and difference images from the supplied presentation](visual_09.png)

**Fig 4B. Visual examples of component-shape differences between two scroll regions.** Original presentation panel, preserved as supplied. Top row: average patches from Columns 1–27. Middle row: average patches from Columns 28–54. Bottom row: displayed differences between those averages. These examples illustrate the appearance represented by the shape features. They are not representatives of the fitted 30-type line dictionary, and the fixed regional comparison is distinct from the scan-estimated partition. The displayed selection statistics have not been re-audited for this draft.

"""
s=s.replace('### Assignment strips summarize the estimated parts',shape_section+'### Assignment strips summarize the estimated parts',1)
combined=s+'\n\n---\n\n'+supp
from review_text import revise
combined=revise(combined)
from integrate_combined_fig6 import revise as combine_fig6
combined=combine_fig6(combined)
from integrate_unified import revise as unify_figures
combined=unify_figures(combined)
from article_validation_update import revise_validation
combined=revise_validation(combined)
from minimalist_reframe import reframe, TITLE
combined=reframe(combined)
from results_restructure import restructure
combined=restructure(combined)
from methods_restructure import restructure_methods
combined=restructure_methods(combined)
from editorial_consolidation import consolidate
combined=consolidate(combined)
from integrate_figure_revision import revise
combined=revise(combined)
from integrate_combined_fig6 import revise as combine_fig6
combined=combine_fig6(combined)
from integrate_unified import revise as unify_figures
combined=unify_figures(combined)
if os.environ.get('PRESERVE_ARTICLE_FIGURES') != '1':
 subprocess.run(['python3',str(O/'review_visuals.py')],check=True)
(O/'illustrated_article.md').write_text(combined)
subprocess.run(['pandoc',str(O/'illustrated_article.md'),'--resource-path',str(O),'-o',str(O/'illustrated_article.docx')],check=True)
subprocess.run(['pandoc',str(O/'illustrated_article.md'),'-t','html5','--mathml','-o',str(O/'body.html')],check=True)
body=(O/'body.html').read_text()
for i in range(1,19):
 name=f'visual_{i:02}.png';data=base64.b64encode((O/name).read_bytes()).decode();body=body.replace('src="'+name+'"','src="data:image/png;base64,'+data+'"')
css='''html{scroll-behavior:smooth}*{box-sizing:border-box}body{margin:0;background:#eef2f1;color:#20363e;font:18px/1.75 Georgia,"Times New Roman",serif}article{max-width:1120px;margin:35px auto;background:white;padding:65px 95px;box-shadow:0 2px 25px #1635410a}h1{font-size:37px;line-height:1.22;font-weight:normal;color:#173743;margin:25px 0}h2{font:700 24px/1.3 system-ui;color:#173743;margin-top:52px;border-bottom:1px solid #dae3e1;padding-bottom:10px}h3{font:600 19px/1.4 system-ui;color:#137f88;margin-top:30px}p{text-align:left;margin:16px 0}figure{margin:28px -45px 8px}img{display:block;width:100%;height:auto}figcaption{font:12px/1.4 system-ui;color:#627782;margin:8px 15px}table{border-collapse:collapse;width:100%;font:13px/1.45 system-ui;margin:25px 0}th{background:#e8f0ee;color:#173743;text-align:left}td,th{padding:9px 8px;border-bottom:1px solid #dce4e2}a{color:#137f88}nav{position:sticky;top:0;background:#173743;padding:10px 20px;z-index:10;font:13px/1.6 system-ui;text-align:center}nav a{color:#fff;text-decoration:none;margin:0 12px}hr{border:0;border-top:3px solid #137f88;margin:60px 0}code{font-size:13px;overflow-wrap:anywhere}math{font-size:90%}section{scroll-margin-top:70px}@media(max-width:800px){article{margin:0;padding:28px 20px}h1{font-size:29px}figure{margin:20px -8px}table{font-size:11px}nav a{margin:0 5px}}@media print{nav{display:none}body{background:white}article{box-shadow:none;margin:0;padding:0;max-width:none}h2,h3{break-after:avoid}figure,table{break-inside:avoid}}'''
nav='<nav><a href="#abstract">Abstract</a><a href="#introduction">Introduction</a><a href="#materials-and-methods">Methods</a><a href="#results">Results</a><a href="#discussion">Discussion</a><a href="#supporting-information">Supporting Information</a></nav>'
(O/'illustrated_article.html').write_text('<!DOCTYPE html><html lang="en" dir="ltr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Minimalist unsupervised profiling of the Great Isaiah Scroll</title><style>'+css+'</style></head><body>'+nav+'<article>'+body+'</article></body></html>')
# Format editable document as a reading copy with inline graphics.
d=Document(O/'illustrated_article.docx')
for st in ['Normal','Body Text']:
 if st in d.styles:d.styles[st].font.name='Times New Roman';d.styles[st].font.size=Pt(11);d.styles[st].paragraph_format.line_spacing=1.25
for sh in d.inline_shapes:
 ratio=sh.height/sh.width;sh.width=Inches(6.2);sh.height=int(sh.width*ratio)
# Keep compact numerical tables together; avoid an isolated repeated header.
for table in d.tables:
 if len(table.rows) <= 7:
  for row in table.rows[:-1]:
   for cell in row.cells:
    for para in cell.paragraphs: para.paragraph_format.keep_with_next=True
d.save(O/'illustrated_article.docx')
# Continuous article PDF: text and figures flow together, no gallery page framing.
styles=getSampleStyleSheet();styles.add(ParagraphStyle(name='BodyA',fontName='Times-Roman',fontSize=10.5,leading=14.5,spaceAfter=8,textColor=colors.HexColor('#20363e')))
styles.add(ParagraphStyle(name='TitleA',fontName='Times-Bold',fontSize=22,leading=26,spaceAfter=16,textColor=colors.HexColor('#173743')))
styles.add(ParagraphStyle(name='H2A',fontName='Helvetica-Bold',fontSize=14,leading=18,spaceBefore=19,spaceAfter=9,keepWithNext=True,textColor=colors.HexColor('#173743')))
styles.add(ParagraphStyle(name='H3A',fontName='Helvetica-Bold',fontSize=11,leading=14,spaceBefore=13,spaceAfter=7,keepWithNext=True,textColor=colors.HexColor('#137f88')))
styles.add(ParagraphStyle(name='CellA',fontName='Helvetica',fontSize=7.5,leading=10,spaceAfter=2))
def clean(t):
 return html.escape(t).replace('\n',' ').replace('ᵃ','a').replace('→','&#8594;')
def inline(el):
 out=html.escape(el.text or '')
 for ch in el:
  tag=etree.QName(ch).localname
  text=inline(ch)
  if tag in ['strong','b']:out+='<b>'+text+'</b>'
  elif tag in ['em','i']:out+='<i>'+text+'</i>'
  elif tag=='br':out+='<br/>'
  else:out+=text
  out+=html.escape(ch.tail or '')
 return out
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
formula = r"$F^{*}(c)=\frac{\frac{W_A W_B}{W_A+W_B}\Vert\mu_A-\mu_B\Vert^2}{\frac{1}{N-2}\left(\sum_{i\in A}w_i\Vert z_i-\mu_A\Vert^2+\sum_{i\in B}w_i\Vert z_i-\mu_B\Vert^2\right)}$"
ff=plt.figure(figsize=(9,1.3));ff.text(.02,.4,formula,fontsize=17);ff.savefig(O/'scan_equation.png',dpi=200,bbox_inches='tight');plt.close(ff)
root=etree.HTML((O/'body.html').read_text());story=[];W=475
for el in root.find('body'):
 tag=etree.QName(el).localname
 if tag in ['h1','h2','h3','h4']:
  if tag=='h1' and 'Supporting' in ''.join(el.itertext()):story.append(PageBreak())
  sty='TitleA' if tag=='h1' else ('H2A' if tag=='h2' else 'H3A');story.append(Paragraph(inline(el),styles[sty]))
 elif tag=='figure':
  img=el.find('.//img');p=O/img.get('src');iw,ih=ImageReader(str(p)).getSize();story.append(Spacer(1,10));story.append(RLImage(str(p),width=W,height=W*ih/iw));story.append(Spacer(1,7))
 elif el.find('.//math') is not None:
  fp=O/'scan_equation.png';iw,ih=ImageReader(str(fp)).getSize();story.extend([Spacer(1,8),RLImage(str(fp),width=W,height=W*ih/iw),Spacer(1,8)])
 elif tag=='table':
  rows=el.findall('.//tr');data=[[Paragraph(inline(c),styles['CellA']) for c in r if etree.QName(c).localname in ['th','td']] for r in rows]
  if data:
   n=max(map(len,data));widths=[W/n]*n
   tb=Table(data,colWidths=widths,repeatRows=1,hAlign='LEFT');tb.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#e8f0ee')),('LINEBELOW',(0,0),(-1,-1),.3,colors.HexColor('#dce4e2')),('VALIGN',(0,0),(-1,-1),'TOP'),('LEFTPADDING',(0,0),(-1,-1),5),('RIGHTPADDING',(0,0),(-1,-1),5),('TOPPADDING',(0,0),(-1,-1),5),('BOTTOMPADDING',(0,0),(-1,-1),5)]));story.extend([Spacer(1,8),tb,Spacer(1,10)])
 elif tag in ['ol','ul']:
  for i,li in enumerate(el.findall('li')):story.append(Paragraph((str(i+1)+'. ' if tag=='ol' else '• ')+inline(li),styles['BodyA']))
 elif tag=='hr':story.append(Spacer(1,18))
 else:
  txt=inline(el)
  if txt.strip():story.append(Paragraph(txt,styles['BodyA']))
def footer(c,d):
 c.setFont('Helvetica',8);c.setFillColor(colors.HexColor('#627782'));c.drawString(60,29,'Illustrated research draft · updated 7 October 2026');c.drawRightString(535,29,str(d.page))
doc=SimpleDocTemplate(str(O/'illustrated_article.pdf'),pagesize=(595,842),leftMargin=60,rightMargin=60,topMargin=50,bottomMargin=48,title='Minimalist unsupervised profiling of the Great Isaiah Scroll',author='Roy Varshavsky')
doc.build(story,onFirstPage=footer,onLaterPages=footer)
print('Complete article created; PDF pages:',len(fitz.open(O/'illustrated_article.pdf')))
