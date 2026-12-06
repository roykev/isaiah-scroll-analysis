from pathlib import Path
import zipfile,io,re,json,shutil,base64,subprocess
import pandas as pd,numpy as np,matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from PIL import Image
from docx import Document
from docx.shared import Inches,Pt
from docx.oxml import OxmlElement
from docx.text.paragraph import Paragraph
P=Path('/workspace/scratch/1814579f301b/deliverables/plos_submission_20261008'); R=P.parents[1]
backup=R/'article_before_gradient';backup.mkdir(exist_ok=True)
for p in P.glob('*'):
 if p.suffix in ['.md','.docx','.html']:shutil.copy2(p,backup/p.name)
for n in [4,5]:
 for p in (P/'figures').glob(f'Fig{n}.*'):shutil.copy2(p,backup/p.name)
frames={}
for stem in ['position_free_trend_v003_20261009T070505Z','position_free_units_v002_20261009T061328Z']:
 z=zipfile.ZipFile(R/'upload'/f'{stem}_review.zip')
 for n in z.namelist():
  if '/tables/' in n and n.endswith('.csv'):
   b=z.read(n); name=Path(n).name;(P/'tables'/name).write_bytes(b);frames[name]=pd.read_csv(io.BytesIO(b))
# Shift artwork before adding new Fig 4.
for n in [5,4]:
 for p in list((P/'figures').glob(f'Fig{n}.*')):p.rename(p.with_name(p.name.replace(f'Fig{n}',f'Fig{n+1}')))
d=frames['trend_curves.csv'];ctx=frames['pc_column_context.csv']
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':11,'axes.spines.top':False,'axes.spines.right':False,'svg.fonttype':'none'})
fig,axes=plt.subplots(2,2,figsize=(12.6,7.6),sharex=True)
for i,(source,label) in enumerate([('wikimedia_matched','Wikimedia photograph'),('zenodo_cleaned','Zenodo cleaned')]):
 for j,(fam,title) in enumerate([('shape_raw','Raw shape'),('shape_stroke_normalized','Stroke-normalized shape')]):
  ax=axes[j,i];g=d[(d.source==source)&(d.family==fam)&(d.window==10)].sort_values('position');pc=int(g.axis.iloc[0][2:]);c=ctx[(ctx.source==source)&(ctx.family==fam)&(ctx.window==10)&(ctx.pc==pc)].iloc[0]
  ax.scatter(g.position,g.score,c=g.physical_column,cmap='viridis',vmin=1,vmax=54,s=13,alpha=.6,edgecolors='none',zorder=2)
  means=g.groupby('physical_column').score.mean();ax.scatter(means.index+.5,means,s=22,facecolors='white',edgecolors='#233c43',linewidth=.8,zorder=4)
  for _,sg in g.groupby((g.physical_column.diff().fillna(0)>1).cumsum()):ax.plot(sg.position,sg.lowess_0_3,color='#143b43',lw=2.3,zorder=3)
  for col in [16,46]:ax.axvspan(col,col+1,color='#e6e8e9',zorder=0)
  ax.axhline(0,color='#cccccc',lw=.6);ax.grid(axis='y',alpha=.15);ax.set_xlim(1,55);ax.set_xticks([1,10,20,30,40,54]);ax.set_ylabel(f'{title}\nPC{pc} score');ax.set_title(f'{label}  ·  PC{pc}',loc='left',fontsize=12,weight='bold');ax.text(.98,.04,f'Descriptive Spearman ρ = {c.spearman_with_column:.2f}',transform=ax.transAxes,ha='right',fontsize=9,color='#526168')
  if j==1:ax.set_xlabel('Physical column (1–54)')
fig.legend(handles=[Line2D([],[],marker='o',ls='',color='#458881',markersize=5,label='Multi-line unit'),Line2D([],[],marker='o',ls='',markerfacecolor='white',color='#233c43',markersize=5,label='Column mean'),Line2D([],[],color='#143b43',lw=2.3,label='Descriptive LOWESS')],loc='lower center',ncol=3,frameon=False,bbox_to_anchor=(.5,.015))
fig.subplots_adjust(left=.1,right=.98,top=.94,bottom=.14,hspace=.3,wspace=.28)
for ext in ['png','svg']:fig.savefig(P/f'figures/Fig4.{ext}',dpi=300)
plt.close(fig);Image.open(P/'figures/Fig4.png').convert('RGB').save(P/'figures/Fig4.tif',compression='tiff_lzw',dpi=(300,300))
# Existing paragraphs are replaced exactly, without changing tables or numeric results.
oldmain=(P/'manuscript.md').read_text(); replacements={}
def replace(old,new):
 assert old in oldmain,old[:70];replacements[old]=new
oldabs=oldmain.split('## Abstract\n\n')[1].split('\n\n## Introduction')[0]
replace(oldabs,'How much manuscript structure can be recovered from publicly available images using established, inexpensive methods? We evaluate a minimalist workflow for spatial profiling of the Great Isaiah Scroll. The primary analysis uses a modest-resolution public photograph, classical image processing and unsupervised feature learning, without transcription, lexicon, alphabet labels, writer assignments, neural models or additional physical measurements. Connected components are summarized into text-line units and analyzed through relative stroke width, raw shape and stroke-normalized shape. Position-free principal component fitting followed by spatial visualization reveals broad variation across the scroll without requiring an initial division into parts. These exploratory profiles include an early-to-central rise and source-dependent behavior toward the end; they do not establish a gradual rather than abrupt transition. Separately fitted analyses of the photograph and a previously binarized representation show broad agreement in held-out column-axis scores, with descriptive correlations of approximately 0.81–0.87, while their strongest single splits differ in location. Broad profiles persist across most tested parameter configurations. Fully refitted spatial evaluation supports projected-shape prediction consistently in the cleaned representation and unevenly in the photograph; width prediction improves in both. The results show how accessible imagery, inspectable classical measurements and rigorous assessment can provide an informative first-stage profile, distinguish shared organization from representation-sensitive detail and guide further investigation. Historical causes and generalization to other manuscripts remain unresolved.')
replace('We first describe broad spatial organization and compare separately fitted representations of the same manuscript. We then evaluate parameter sensitivity and predictive performance under spatial holdouts, and use simulations to examine interpretation of the ordered scan. This design tests whether a simple workflow provides an informative overall profile while distinguishing reproducible measurements, source-sensitive localization and questions that remain open.','We first describe spatial organization using representations fitted without position or part labels. We then use single-split scans to summarize that variation and compare separately fitted representations of the same manuscript. Parameter sensitivity, spatial holdouts and dependence simulations assess different aspects of the evidence. This design distinguishes descriptive spatial profiles, reproducible prediction and source-sensitive localization without requiring the manuscript to form two discrete groups.')
replace('### Broad organization and representation-sensitive localization','### Broad spatial organization from columns to multi-line units')
replace('The whole-column baseline provided an initial descriptive view of spatial organization. Line-level measurements retained that broad organization while resolving differences within columns and between feature families. Relative width and shape need not reach their strongest single-split separation at the same position (Fig 3).','The whole-column baseline provided an initial descriptive view of spatial organization (Fig 3). Line and multi-line representations then exposed how the measured appearance varies along the scroll, before summarizing that variation with a single split.')
replace('The observed profiles and predictive gains support broad spatial organization. They do not distinguish a discrete transition from gradual variation. Dependence-sensitive permutation assessments and conditional localization analyses are reported in S3 Appendix; their results do not establish an exact physical or historical boundary.','The descriptive PCA profiles and training-only predictive gains provide complementary evidence: the former show the shape of observed variation, whereas the latter assess prediction of unseen spatial blocks on predefined targets. Neither the smoothed profiles nor the maximizing cuts establish a discrete transition or gradual change. Dependence-sensitive permutation assessments and conditional localization analyses are reported in S3 Appendix; their results do not establish an exact physical or historical boundary.')
replace('This study demonstrates a useful scope for accessible computational manuscript analysis. A public photograph, conventional image features and classical unsupervised fitting reveal broad spatial organization. Comparison with a separately processed representation preserves much of that organization while identifying a source-sensitive central region. These results support an initial analytical workflow that helps determine where more specialized investigation may be worthwhile.','This study demonstrates a useful scope for accessible computational manuscript analysis. A public photograph, conventional image features and classical unsupervised fitting reveal broad spatial organization. The descriptive PCA profiles show that this organization can be examined without first dividing the scroll into two parts. Comparison with a separately processed representation identifies both a shared early-to-central pattern and differences in central localization and later-column behavior. The resulting spatial profile directs attention to regions where specialized investigation may be worthwhile.')
replace('Classical, label-free measurements can recover useful broad spatial structure from publicly available images of the Great Isaiah Scroll. The workflow makes associated visual features inspectable, identifies representation-sensitive localization and supports training-only prediction, most consistently for width in both sources and projected shape in the cleaned representation.','Classical, label-free measurements recover useful broad spatial structure from publicly available images of the Great Isaiah Scroll. Descriptive profiles make variation across the scroll visible without requiring an initial two-part partition; single-split scans provide a compact summary of that variation. Cross-source comparison exposes shared organization and source-sensitive detail, while training-only prediction is most consistent for width in both sources and projected shape in the cleaned representation.')
replace('Numerical results are provided in S1 Table in the Supporting Information.','')
methods_heading='### Position-free representations and descriptive spatial profiles'
methods=['An exploratory analysis formed non-overlapping units of nominally 1, 5 or 10 consecutive lines within each physical column. Each unit was represented by the component-weighted mean of the 128-dimensional component-type residuals. Mean-centered, unwhitened PCA was fitted separately for each source, shape family and unit size. This analysis differs from the whitened representation used in the ordered scans and predictive evaluation. No position, cut or part label entered dictionary or PCA fitting.','Spatial position was introduced after fitting for visualization. Among the first three PCs, the axis with the largest absolute Spearman correlation with column number was selected for each display; signs were oriented consistently. Local-linear LOWESS summarized scores along the scroll. Axis selection and smoothing therefore use position and are descriptive, not held-out evidence or tests of a gradual transition. All units contributed to these fits. The complete first-three-PC displays, aggregation rules and bandwidth details are described in S7 Appendix.']
results=['The first three PCs of multi-line residual means show spatial ordering in the displayed scores. At nominal ten-line resolution, the selected axes describe lower values in the earlier columns and higher values across much of the central and later material (Fig 4). Both Wikimedia shape profiles return toward lower values near the end; this return is weaker in normalized Zenodo shape and absent from its raw-shape profile. The pattern therefore contains more spatial detail than a two-part summary.','The relevant direction is not always PC1: the displayed ten-line axes are PC1 for Wikimedia raw shape and PC2 for the other three source–feature combinations. These are separately fitted coordinate systems, not a shared axis. Aggregation concentrates more variance in the first three PCs, from 11.5–16.6% for single lines to 30.7–36.5% for nominal ten-line units across the four combinations. This is an effect of the changed unit representation, not independent validation or a measured proportion of historical information recovered.','The projected displays do not establish two discrete groups, but neither do they rule out group structure outside the displayed dimensions. Their smooth summaries describe observed spatial variation; distinguishing an abrupt change from drift remains a separate model-comparison question.']
cap='Fig 4. Spatial profiles from position-free shape representations. Panels show raw and stroke-normalized shape for the matched Wikimedia photograph and cleaned Zenodo representation. Points are non-overlapping, nominal ten-line units; open circles are unweighted means of unit scores within each column. PCA is mean-centered and unwhitened, fitted separately to each source and feature family. The displayed PC is selected post hoc from PC1–PC3 by absolute Spearman correlation with physical column; the reported correlations are descriptive. The dark curve is the exported local-linear LOWESS summary (fraction 0.30), not a fitted transition model or confidence band. Gray gaps mark absent Columns 16 and 46; the drawn curves are interrupted across them. Position within each column follows the first line of the unit. Column means are centered within their column for display. Units share column and neighboring-column influences and are not independent observations. All data participate in these descriptive fits; predictive assessment is presented separately.'
si='''## S7 Appendix. Descriptive multi-line PCA profiles

The position-free unit analysis (position_free_units_v002_20261009T061328Z) and subsequent display analysis (position_free_trend_v003_20261009T070505Z) supply Fig 4. Component dictionaries are fitted on all available components separately by source and shape family. Unit vectors are component-weighted means of 128-dimensional type-centroid residuals. Mean-centered PCA uses full SVD with ten retained components and no whitening. Each source, family and unit size has a separate fit; axes across fits are not directly interchangeable.

Units do not cross physical column boundaries. Nominal five- and ten-line windows are non-overlapping. A final remainder shorter than half a window is merged into the preceding unit; this rule was introduced after the first execution and recorded as a plan deviation. The resulting five-line units contain 3–7 lines; ten-line units contain 6–14 lines in Wikimedia and 6–12 in Zenodo. Wikimedia has 1,548, 312 and 156 units at nominal sizes 1, 5 and 10; Zenodo has 1,502, 302 and 155.

PC signs are oriented after fitting using their Pearson correlation with physical column. For the spatial curve display, the first-three-PC axis with the largest absolute Spearman correlation with column is selected separately for each source, family and window. This is explicitly position-informed display selection. LOWESS uses a local-linear tricube fit with two robust reweighting iterations; fraction 0.30 is the primary display and 0.15 an alternative. It is a descriptive smoother fitted to all units, not a test of transition form. Fig 4 uses the frozen exported curves, with no new smoothing or model fitting.

The first three PCs explain the following cumulative fractions of unit-vector variance:

| Source and representation | Single line | Nominal five lines | Nominal ten lines |
|---|---:|---:|---:|
| Wikimedia raw shape | 12.4% | 23.5% | 31.9% |
| Wikimedia normalized shape | 15.2% | 23.5% | 30.7% |
| Zenodo raw shape | 11.5% | 25.3% | 33.9% |
| Zenodo normalized shape | 16.6% | 28.1% | 36.5% |

These percentages describe different aggregation levels, not accuracy or statistical power. Between-column variance fractions can increase mechanically when averaging reduces within-column variation. No uncertainty intervals, cluster-number inference, held-out tests or causal attribution are supplied by these descriptive runs. Neither a continuous underlying distribution nor the absence of discrete groups is established by the projections.

S2 File includes unit_scores.csv, pca_explained_variance.csv, pc_column_context.csv and trend_curves.csv. The four complete first-three-PC displays and the original two-bandwidth curve display are supplied as additional descriptive figure files in the submission package. The main text uses table-derived variance values and makes no causal claim about the end-of-scroll profile.

'''
# Patch existing DOCX paragraphs before renumbering.
for stem in ['manuscript','illustrated_manuscript']:
 doc=Document(P/f'{stem}.docx')
 for p in doc.paragraphs:
  for old,new in replacements.items():
   if p.text==old.lstrip('# '):
    if new:p.clear();p.add_run(new.lstrip('# '))
    else:p._p.getparent().remove(p._p)
    break
 def before(anchor,text,style=None):
  p=anchor.insert_paragraph_before(text,style=(next(x for x in doc.styles if x.style_id=='Heading2') if style else None));p.paragraph_format.widow_control=True;return p
 anchor=next(p for p in doc.paragraphs if p.text=='Cross-source assessment and parameter sensitivity')
 before(anchor,methods_heading[4:],'Heading 2')
 for s in methods:before(anchor,s)
 # Renumber existing references and captions in runs, preserving styling.
 for p in doc.paragraphs:
  for run in p.runs:
   if re.search(r'Fig ([45])\b',run.text):run.text=re.sub(r'Fig ([45])\b',lambda m:'Fig '+str(int(m[1])+1),run.text)
 anchor=next(p for p in doc.paragraphs if p.text.startswith('Table 2.'))
 for s in results:before(anchor,s)
 if stem=='illustrated_manuscript':
  p=before(anchor,'');p.add_run().add_picture(str(P/'figures/Fig4.png'),width=Inches(6.65));p.paragraph_format.keep_with_next=True;p.paragraph_format.line_spacing=1
 p=before(anchor,cap);p.paragraph_format.keep_together=True;p.paragraph_format.space_after=Pt(12)
 before(anchor,'Single-split summaries localize a source-sensitive central region','Heading 2')
 for p in doc.paragraphs:
  if p.text.startswith('S1 File.'):
   p.add_run(' S7 Appendix documents the descriptive multi-line PCA profiles.')
 doc.save(P/f'{stem}.docx')
# Markdown, with artwork inserted in the reading version.
for stem in ['manuscript','illustrated_manuscript']:
 s=(P/f'{stem}.md').read_text()
 for old,new in replacements.items():s=s.replace(old,new)
 s=re.sub(r'Fig ([45])\b',lambda m:'Fig '+str(int(m[1])+1),s)
 s=re.sub(r'figures/Fig([45])\.',lambda m:'figures/Fig'+str(int(m[1])+1)+'.',s)
 s=s.replace('### Cross-source assessment and parameter sensitivity',methods_heading+'\n\n'+'\n\n'.join(methods)+'\n\n### Cross-source assessment and parameter sensitivity')
 block='\n\n'.join(results)+'\n\n'+('![](figures/Fig4.png)\n\n' if stem=='illustrated_manuscript' else '')+'**'+cap.split('. ',1)[0]+'. '+cap.split('. ',1)[1].split('. Panels')[0]+'.** Panels'+cap.split('. Panels',1)[1]+'\n\n### Single-split summaries localize a source-sensitive central region\n\n'
 s=s.replace('**Table 2.',block+'**Table 2.')
 s=s.replace('Includes supplementary figures S1–S6.','Includes supplementary figures S1–S6 and S7 Appendix on descriptive multi-line PCA profiles.')
 (P/f'{stem}.md').write_text(s)
# Append SI before supplementary figure captions, preserving all previous sections and equations.
s=(P/'supporting_information.md').read_text();pos=s.index('![](figures/S1_Fig.png)');s=s[:pos]+si+s[pos:];(P/'supporting_information.md').write_text(s)
doc=Document(P/'supporting_information.docx');anchor=next(p for p in doc.paragraphs if p._p.xpath('.//w:drawing'))
# Convert only the new section, then move its blocks into the existing document.
import tempfile
with tempfile.TemporaryDirectory() as td:
 a=Path(td)/'part.md';a.write_text(si);b=Path(td)/'part.docx';subprocess.run(['pandoc',str(a),'-o',str(b)],check=True)
 part=Document(b)
 from copy import deepcopy
 for child in list(part.element.body):
  if child.tag.endswith('sectPr'):continue
  anchor._p.addprevious(deepcopy(child))
doc.save(P/'supporting_information.docx')
# Extra descriptive displays retained separately, not duplicated in the main article.
for stem in ['position_free_trend_v003_20261009T070505Z','position_free_units_v002_20261009T061328Z']:
 z=zipfile.ZipFile(R/'upload'/f'{stem}_review.zip')
 for n in z.namelist():
  if '/figures/' in n and n.endswith('.png'):(P/'figures'/('descriptive_'+Path(n).name)).write_bytes(z.read(n))
# Self-contained HTML with existing typography.
oldhtml=(P/'illustrated_manuscript.html').read_text();css=re.search(r'<style[^>]*>(.*?)</style>',oldhtml,re.S).group(1)
body=subprocess.check_output(['pandoc',str(P/'illustrated_manuscript.md'),'-t','html5','--mathml'],text=True)
for n in range(1,7):body=body.replace(f'figures/Fig{n}.png','data:image/png;base64,'+base64.b64encode((P/f'figures/Fig{n}.png').read_bytes()).decode())
(P/'illustrated_manuscript.html').write_text('<!doctype html><html lang="en" dir="ltr"><meta charset="utf-8"><title>Minimalist spatial profiling of the Great Isaiah Scroll</title><style>'+css+'</style><body>'+body+'</body></html>')
assert len((P/'manuscript.md').read_text().split('## Abstract')[1].split('## Introduction')[0].split())<300
print('Refocused all texts, preserved earlier results, added Fig4; existing figures renumbered 5 and 6.')
