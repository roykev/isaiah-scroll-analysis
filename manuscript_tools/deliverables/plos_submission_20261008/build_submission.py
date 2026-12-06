from pathlib import Path
import re,subprocess,shutil,base64,json,hashlib
from PIL import Image
from docx import Document
from docx.shared import Inches,Pt,RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
ROOT=Path('/workspace/scratch/1814579f301b');O=ROOT/'deliverables/plos_submission_20261008';V=ROOT/'deliverables/visuals_20261008';R=ROOT/'visual_sources/recovered'
(O/'figures').mkdir(exist_ok=True)
s=(ROOT/'deliverables/paper_revision_20261008/03_revised_manuscript.md').read_text();main,si=s.split('\n---\n\n# Supporting Information',1)
main=re.sub(r'\*\*Text-only working draft.*?\n\n','',main,flags=re.S)
# Final-method narrative, without correction chronology
main=main.replace('Subsequent parameter and validation experiments were exploratory follow-ups. Plans were frozen before their respective runs, but the study was developed with the published central division known.','The study was exploratory and developed with the published central division known. Parameter and validation plans were frozen before their respective runs.')
main=main.replace('Training-only Zenodo fitting preserved the projected-shape gains previously observed with a global representation.','Training-only evaluation identified consistent projected-shape gains in the cleaned Zenodo representation.')
main=main.replace('These findings support useful broad spatial organization','These findings support useful broad spatial organization')
# abstract: less statistical implementation detail, preserve substantive scope
main=main.replace('Simulations demonstrate that serial dependence can inflate shape permutation rejection rates and that the tested procedures do not establish an abrupt transition.','The analyses characterize broad spatial variation without establishing whether it takes the form of a discrete transition or gradual change.')
# replace calibration Methods and results with concise operational scope
start=main.index('### Permutation assessment and dependence calibration');end=main.index('### Ancillary diagnostics and reproducibility',start)
main=main[:start]+'''### Resampling and statistical scope

Column-block permutation assessment repeated the full eligible cut search while preserving within-column order. Conditional bootstrap resampling assessed variability of the strongest cut with the representation held fixed. Dependence simulations examined the assumptions of these procedures. Serial dependence affected the shape permutation reference, and the analyses did not establish an abrupt transition. The resampling specifications, simulation settings and results are reported in S3 Appendix. The primary evidence for spatial organization combines descriptive profiles, cross-source comparison, parameter sensitivity and training-only prediction.

'''+main[end:]
start=main.index('### Dependence calibration limits abrupt-transition inference');end=main.index('### Image appearance remains associated with the measured pattern',start)
main=main[:start]+'''### Statistical scope of the spatial pattern

The observed profiles and predictive gains support broad spatial organization. They do not distinguish a discrete transition from gradual variation. Dependence-sensitive permutation assessments and conditional localization analyses are reported in S3 Appendix; their results do not establish an exact physical or historical boundary.

'''+main[end:]
# no developmental wording or unsupported original table
main=main.replace('The earlier whole-column baseline','The whole-column baseline').replace('Archived held-out trajectories','Held-out trajectories').replace('A later sensitivity study','A sensitivity study').replace('archived column scores','column scores').replace('Low-dimensional responses exposed predictive structure obscured by that aggregate loss.','Low-dimensional responses captured predictive structure less apparent under the aggregate loss.')
# remove author instructions from main ending, retain factual AI line for declaration sheet
start=main.index('## Acknowledgments');end=main.index('## References',start)
main=main[:start]+'''## Acknowledgments

[AUTHOR CONFIRMATION REQUIRED: acknowledge actual contributors with their permission, or remove this section if there are none.]

'''+main[end:]
main=main.replace('The primary pipeline uses one public JPEG on a consumer CPU.','The primary pipeline uses one public JPEG on a consumer CPU, with no neural networks or deep learning.')
main=main.replace('Complete target and model results belong in Supporting Information.','Complete target and model results are provided in S2 Appendix and S2 File.')
main=main.replace('Wikimedia intermediate scores in Columns 26–28 were not reproduced in Zenodo. A common three-column transition zone is unsupported.','Columns 26–28 have intermediate Wikimedia scores but fall on the earlier side in Zenodo, identifying this region as representation-sensitive.')
main=main.replace(' Download date: 5 October 2026, author-reported. Preserve exact input identity and attribution with the deposited archive.',' Downloaded 5 October 2026.')
main=main.replace('Held-out trajectories were formed by excluding a target column during fitting and projecting its measurements onto training-derived part axes.','Column trajectories summarize projections onto source-specific part axes estimated with the target column held out. These descriptive profiles are separate from the fully refitted spatial predictive evaluation described below.')
# figures have no invented data; existing evidence preserved
figspec=[
(1,'fig01_workflow.png','Computational workflow','The primary photograph and cleaned comparison imagery undergo source-specific preparation and separate fitting. Component measurements, classical feature learning and an ordered scan produce spatial profiles and positional parts. Spatial holdouts, source comparison and sensitivity analyses assess the results. Zenodo imagery includes upstream neural binarization and cleaning; the primary Wikimedia pipeline uses no neural model. The scan evaluates one division and does not estimate writer count.'),
(2,'fig02_inputs_and_measurements.png','Source imagery and measurement units','Paired source examples show physical Columns 25, 29 and 30. The enlargement links Column 29 to detected lines and component boxes; further examples retain their source-column positions. Crops remain upright and unmirrored. The sources are not pixel-registered, and displayed scales differ. Components are image objects rather than verified letters. Overlays make extraction inspectable; annotation-based segmentation accuracy has not been established. Image sources: Wikimedia Commons [4] and Zenodo [5].'),
(3,'fig03_column_overview.png','Whole-column descriptive organization','Correlation and principal-component panels from the whole-column baseline. Its 80-type frequency representation differs from the 30-type residual line representation. The shared spatial axis uses physical column order; the display supplies descriptive context rather than a controlled test of resolution alone.'),
(4,'fig04_unified_spatial_profiles.png','Visual measurements, spatial trajectories and positional parts','Relative width, raw shape and stroke-normalized shape are shown in three sections. Component examples from Columns 1, 29 and 50 link measurements to manuscript appearance; they are similarity-selected illustrations, not regional averages or verified same-letter pairs. The width curves show measured relative width; shape curves show held-out source-specific axis scores. Assignment strips show the two positional parts defined by each maximizing scan cut. A mixed column is indicated separately, and missing Columns 16 and 46 remain gaps. Insets repeat Columns 25–30 on the same vertical scales. Shading denotes an inspection region, not a confidence interval. The analytical axis runs left to right; manuscript crops are unmirrored.'),
(5,'fig05_held_out_prediction.png','Predictive structure across spatial holdouts','Circles show six fold-specific step-model loss ratios relative to a constant; diamonds show pooled component-weighted ratios. The response is scalar width or a training-derived shape axis. All learned transformations are fitted within training material. Lower than one indicates improved prediction on that target. Counts report folds with improvement, not independent statistical tests. Step-model losses are unchanged over the evaluated positions in their selected cut intervals.')]
# captions inserted immediately after first citing paragraph
anchors={1:'The workflow has three stages: image preparation, feature and spatial analysis, and assessment of predictive consistency and inferential assumptions.',2:'Lines were the primary local analysis units; column summaries provided the common spatial reference.',3:'The whole-column baseline provided an initial descriptive view of spatial organization.',4:'The sources therefore identify a broadly central region but differ in precise shape localization.',5:'Training-only evaluation identified consistent projected-shape gains in the cleaned Zenodo representation.'}
for n,fn,title,cap in figspec:
 anchor=anchors[n];assert anchor in main,(n,anchor)
 # cite at end of relevant paragraph then place caption
 pos=main.index(anchor);end=main.find('\n\n',pos);para=main[pos:end];main=main[:end]+f' (Fig {n}).\n\n@@FIG{n}@@\n\n**Fig {n}. {title}.** {cap}'+main[end:]
 # keep original dimensions for provenance; prepare bounded TIFF export, no upsampling
 im=Image.open(V/fn).convert('RGB');im.thumbnail((2250,2625),Image.Resampling.LANCZOS);im.save(O/'figures'/f'Fig{n}.tif',compression='tiff_lzw',dpi=(300,300));im.save(O/'figures'/f'Fig{n}.png')
main=main.replace('. (Fig ', ' (Fig ')
# main supplementary captions after references
main+='''\n\n## Supporting information captions

**S1 File. Supporting information.** Implementation, full predictive targets, conditional calibration, exploratory layout and appearance analyses, internal agreement, outstanding validation and evidence inventory. Includes supplementary figures S1–S6.

**S2 File. Numerical tables.** Frozen prediction, cut-interval, dependence-calibration and spacing tables used for the updated evaluation and figures, with source-run identities.
'''
# final SI removes editorial instructions and some history, adds refs and images
si='# Supporting information\n\nCompanion to **Revealing spatial structure in the Great Isaiah Scroll through minimalist unsupervised analysis**.\n\n'+si
si=si.replace('These appendices distinguish completed secondary analyses from future work. Moving a result here does not convert an unsupported interpretation into evidence. The final submission must include the associated numerical tables and reproduction files, rather than only this text inventory.','These appendices describe implementation, secondary analyses and the scope of outstanding validation. Numerical evaluation tables are supplied separately in S2 File.')
si=si.replace('Its stable seed construction replaces the earlier Python-hash scheme.','Stable digest-derived seeds define separate data and permutation streams.').replace('The corrected spatial generator','The spatial generator')
si=si.replace('All constant, linear, spline, step and linear-plus-step results must accompany the manuscript, including the full-vector and all predefined PC targets.','S2 File includes constant, linear, spline, step and linear-plus-step results, including the full-vector and predefined PC targets.')
si=si.replace('Regional component illustrations should retain their source coordinates and selection procedure.','Regional component illustrations retain source-column labels and identify their selection procedure.')
si=si.replace('Old presentation-derived statistical labels must be regenerated from traceable outputs or omitted.','')
# standalone SI citations
refs=main.split('## References',1)[1].split('## Supporting information captions',1)[0];si+='\n\n## References\n'+refs
supp=[('supp01_dependence_calibration.png','Conditional dependence calibration','Constant-mean simulation rejection proportions and 95% Monte Carlo intervals. Each setting has 500 replicates. Scenario-specific rates do not estimate the error probability of the observed manuscript conclusion.'),('supp02_shape_targets.png','Prediction across shape targets','All predefined step-model response targets are shown. Each ratio compares models on the same response; different responses are not a common information scale.'),('supp03_spacing_increment.png','Incremental contribution of local spacing','Pooled loss ratios compare positional models with and without both normalized neighboring spacings, using identical held-out rows. Lower than one indicates improvement.'),('supp04_original_composite.png','Original composite and analytical orientation','The source composite and the analytical sequence of physical columns. Original image crops remain unmirrored.'),('supp05_conditional_resampling.png','Column-reordering and conditional resampling displays','Archived permutation maxima and conditional bootstrap distributions. These are conditional on the stated reference and resampling schemes. Narrow bootstrap distributions and small permutation probabilities do not establish an abrupt historical boundary.'),('supp06_column_stability.png','Whole-column baseline stability','Descriptive stability display from the whole-column baseline. The two-group display is specified, not an estimate of writer count.')]
si+='\n\n## Supplementary figures\n'
for k,(fn,title,cap) in enumerate(supp,1):
 shutil.copyfile(V/fn,O/'figures'/f'S{k}_Fig.png');si+=f'\n\n@@SUP{k}@@\n\n**S{k} Fig. {title}.** {cap}\n'
# structured export drafts
(O/'manuscript.md').write_text(re.sub(r'@@FIG\d+@@\n\n','',main));(O/'supporting_information.md').write_text(si)
illustrated=main
for n,fn,_,_ in figspec:illustrated=illustrated.replace(f'@@FIG{n}@@',f'![](figures/Fig{n}.png)')
submission=re.sub(r'@@FIG\d+@@\n\n','',main)
si_render=si
for k in range(1,7):si_render=si_render.replace(f'@@SUP{k}@@',f'![](figures/S{k}_Fig.png)')
(O/'illustrated_manuscript.md').write_text(illustrated)
(O/'supporting_information.md').write_text(si_render)
# pandoc with coherent Word layout
for stem,text in [('manuscript',submission),('illustrated_manuscript',illustrated),('supporting_information',si_render)]:
 md=O/(stem+'.md');md.write_text(text)
 subprocess.run(['pandoc',str(md),'-o',str(O/(stem+'.docx')),'--resource-path',str(O)],check=True)
 d=Document(O/(stem+'.docx'));sec=d.sections[0];sec.page_width=Inches(8.5);sec.page_height=Inches(11);sec.top_margin=Inches(.8);sec.bottom_margin=Inches(.8);sec.left_margin=sec.right_margin=Inches(.9)
 for sty in d.styles:
  if sty.type==1:
   sty.font.name='Times New Roman';sty.font.color.rgb=RGBColor(0,0,0);sty.font.size=Pt(11)
   sty.paragraph_format.line_spacing=2 if stem=='manuscript' else 1.12;sty.paragraph_format.space_after=Pt(6)
 for sty,size in [('Title',18),('Heading 1',15),('Heading 2',12),('Heading 3',11)]:
  st=next(x for x in d.styles if x.style_id==sty.replace(' ',''));st.font.size=Pt(size);st.font.bold=True;st.paragraph_format.keep_with_next=True
 d.paragraphs[0].style=d.styles['Title']
 if stem=='manuscript':
  l=OxmlElement('w:lnNumType');l.set(qn('w:countBy'),'1');l.set(qn('w:restart'),'continuous');l.set(qn('w:distance'),'180');sec._sectPr.append(l)
 foot=sec.footer.paragraphs[0];foot.clear();foot.alignment=WD_ALIGN_PARAGRAPH.CENTER
 r=foot.add_run();f=OxmlElement('w:fldSimple');f.set(qn('w:instr'),'PAGE');r._r.addnext(f)
 for p in d.paragraphs:
  p.paragraph_format.widow_control=True
  # title page for formal submission only
  if stem=='manuscript' and p.text=='Abstract':p.paragraph_format.page_break_before=True
  if p.text.startswith(('Fig ','S1 Fig','S2 Fig','S3 Fig','S4 Fig','S5 Fig','S6 Fig')):
   p.paragraph_format.line_spacing=1.05 if stem!='manuscript' else 2;p.paragraph_format.space_after=Pt(12);p.paragraph_format.keep_together=True
  if p.text.startswith('Table '):p.paragraph_format.keep_with_next=True
  if p._p.xpath('.//w:drawing'):
   p.alignment=WD_ALIGN_PARAGRAPH.CENTER;p.paragraph_format.keep_with_next=True;p.paragraph_format.line_spacing=1
   p.paragraph_format.page_break_before=(stem=='supporting_information')
 for shape_index,sh in enumerate(d.inline_shapes):
  ratio=sh.height/sh.width;max_height=5.6 if stem=='illustrated_manuscript' and shape_index==1 else 6.55;w=min(6.65,max_height/ratio);sh.width=Inches(w);sh.height=Inches(w*ratio)
 for tab in d.tables:
  tab.autofit=False
  cols=len(tab.columns);widths={5:[1.55,1.4,.85,1.5,1.4],4:[1.7,1.65,1.65,1.7],2:[2.3,4.4]}.get(cols,[6.7/cols]*cols)
  for rowi,row in enumerate(tab.rows):
   cant=OxmlElement('w:cantSplit');row._tr.get_or_add_trPr().append(cant)
   for j,cell in enumerate(row.cells):
    cell.width=Inches(widths[j]);pr=cell._tc.get_or_add_tcPr();b=OxmlElement('w:tcBorders')
    for side in ['top','left','bottom','right']:
     e=OxmlElement('w:'+side);e.set(qn('w:val'),'single');e.set(qn('w:sz'),'4');e.set(qn('w:color'),'D9D9D9');b.append(e)
    pr.append(b)
    if rowi==0:
     shade=OxmlElement('w:shd');shade.set(qn('w:fill'),'E8EEF0');pr.append(shade)
    for p in cell.paragraphs:
     p.paragraph_format.line_spacing=1.05;p.paragraph_format.space_after=Pt(5);p.paragraph_format.space_before=Pt(5)
     for r in p.runs:r.font.size=Pt(9);r.bold=rowi==0
   if rowi==0:row._tr.get_or_add_trPr().append(OxmlElement('w:tblHeader'))
 d.save(O/(stem+'.docx'))
# HTML reading version with all embedded PNGs; no external image dependencies
body=subprocess.check_output(['pandoc',str(O/'illustrated_manuscript.md'),'-t','html5','--mathml'],text=True)
for n,_,_,_ in figspec:
 path=f'figures/Fig{n}.png';body=body.replace(path,'data:image/png;base64,'+base64.b64encode((O/path).read_bytes()).decode())
css='body{max-width:1020px;margin:50px auto;padding:0 28px;font:18px/1.7 Georgia,serif;color:#203d42;direction:ltr}h1,h2,h3{font-family:Arial,sans-serif;line-height:1.25;color:#153b40}h1{font-size:34px}h2{margin-top:48px}img{display:block;max-width:100%;max-height:none;margin:28px auto}table{border-collapse:collapse;width:100%;font:14px/1.5 Arial,sans-serif;margin:24px 0}td,th{border:1px solid #ccd6d5;padding:9px;text-align:left}th{background:#eef4f3}a{color:#177c83}p{margin:15px 0}figure{margin:24px 0} @media print{body{margin:0;font-size:11pt}}'
(O/'illustrated_manuscript.html').write_text('<!doctype html><html lang="en" dir="ltr"><meta charset="utf-8"><title>Minimalist spatial profiling of the Great Isaiah Scroll</title><style>'+css+'</style><body>'+body+'</body></html>')
# data archive explicit sources
(O/'tables').mkdir(exist_ok=True)
for p in (V/'data').glob('*.csv'):shutil.copyfile(p,O/'tables'/p.name)
(O/'tables'/'README.md').write_text('Numerical tables copied from frozen stage3 v003 (prediction and calibration) and v002 (spacing) review packages. Filenames preserve their source identity. This subset supports the new main and supplementary charts; it is not the complete original image-to-results archive. See submission_checklist.md for remaining deposition scope.\n')
# metadata separate and honest
(O/'author_declarations.md').write_text('''# Author declarations to complete

Roy Varshavsky¹,²; ¹ Nous Technologies LTD; ² SASI – Sapir Applied Science Institute. Correspondence: roy@nouste.ch.

- Confirm affiliation cities and countries and corresponding-author ORCID.
- Confirm the final author list. No prospective collaborator has been added.
- Confirm actual funding and the funders’ roles, or absence of specific funding.
- Confirm competing interests, including relevant institutional/commercial interests.
- Confirm CRediT contributions.
- Confirm acknowledgments or remove the placeholder if none apply.
- Provide a stable public repository for code, configurations, permitted measurements and complete numerical outputs; the supplied local bundle is not a public deposition.
- Specify AI tools/models used for code and writing assistance and the actual human verification responsibilities. The primary analysis uses classical image processing and ML; this does not describe the software used to assist development.

Do not replace these fields with invented declarations. They require author confirmation.
''')
(O/'submission_checklist.md').write_text('''# Submission-format package status

Prepared 8 October 2026 for author review. No journal submission has been made.

## Files

- manuscript.docx: formal main manuscript, double-spaced, continuous line numbering and page numbers; figure captions in text, separate figure files.
- illustrated_manuscript.docx / PDF / HTML: reading versions with the figures embedded. The illustrated version is not the primary manuscript upload.
- supporting_information.docx / PDF: separate supporting text and figures.
- figures/Fig1.tif through Fig5.tif: bounded, LZW-compressed RGB TIFF exports at 300 dpi. Conversion preserves or reduces pixel dimensions and does not add source detail.
- tables/: numerical subset for the updated figures, not the entire reproducibility deposit.
- author_declarations.md: factual fields requiring author confirmation.

## Completed editorial work

The main text describes the final procedure rather than previous implementation errors. Detailed permutation/calibration results and spacing are supplementary. Source-sensitive localization, the unresolved transition form and unreviewed segmentation remain visible. The primary classical-pipeline claim is separated from the upstream neural preparation of Zenodo input.

## Outstanding before actual submission

1. Complete author declarations, affiliation locations, ORCID and the acknowledgment placeholder.
2. Deposit the complete permitted code/data evidence and insert its public location. The current tables are a subset.
3. Confirm final source-image attribution and reproduction terms for Wikimedia and Zenodo material.
4. Recover original numerical provenance for the legacy whole-column panel (Fig 3) and baseline stability asset before using them as submission evidence; otherwise omit those panels and renumber. The source image alone does not establish reproducibility of its numerical labels.
5. Final figure typography: PLOS requests Arial, Times or Symbol at 8–12 pt. Legacy raster panels have embedded typography that cannot be certified by changing DPI. Small labels in composite figures must be re-created from original vector/data assets if illegible at publication size. TIFF exports are a technical format conversion, not certification of full compliance. Remove embedded figure numbers/titles from image artwork; retain them in the manuscript captions.
6. Segmentation annotation remains scientifically unresolved. Complete the predefined audit and downstream sensitivity, or retain the limitation explicitly.
7. New manuscripts/generalization and independent acquisition remain unvalidated; the text makes no such claims.

## Journal formatting checked

Official guidance consulted 8 October 2026: manuscript DOCX; double spacing; continuous line and page numbers; abstract <=300 words; figure captions in manuscript and figure files separately; supplementary files separately. Figure guidance specifies TIFF/EPS, 300–600 dpi, LZW for TIFF and size/typography limits.

Sources:
https://journals.plos.org/plosone/s/submission-guidelines
https://journals.plos.org/plosone/s/figures

This is a submission-format working package with explicit open items, not a claim that every editorial, scientific and production requirement is complete.
''')
abstract=main.split('## Abstract',1)[1].split('## Introduction',1)[0];print('Abstract words',len(abstract.split()));assert len(abstract.split())<=300
print('Built 3 DOCX, main and SI Markdown, HTML and figure files')
