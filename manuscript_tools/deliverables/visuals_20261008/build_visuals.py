from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
from PIL import Image
import pandas as pd, numpy as np, zipfile, io, shutil, base64, html, hashlib, json
ROOT=Path('/workspace/scratch/1814579f301b'); OUT=ROOT/'deliverables/visuals_20261008'; SRC=ROOT/'visual_sources/recovered'
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':11,'axes.spines.top':False,'axes.spines.right':False,'axes.labelcolor':'#264348','text.color':'#18363c','axes.titleweight':'bold','savefig.facecolor':'white'})
TEAL='#177c83';GOLD='#ba743c';GRAY='#647477';INK='#18363c'
def table(ver,suffix):
 z=zipfile.ZipFile(next((ROOT/'upload').glob('*'+ver+'*zip')));n=next(n for n in z.namelist() if n.endswith(suffix));raw=z.read(n); dest=OUT/'data'/Path(suffix).name;dest.parent.mkdir(exist_ok=True);dest.write_bytes(raw);return pd.read_csv(io.BytesIO(raw))
def save(fig,name):
 fig.savefig(OUT/(name+'.png'),dpi=190,bbox_inches='tight');fig.savefig(OUT/(name+'.svg'),bbox_inches='tight');plt.close(fig)
def box(ax,x,y,w,h,title,body,color=TEAL):
 ax.add_patch(FancyBboxPatch((x,y),w,h,boxstyle='round,pad=0.012,rounding_size=0.014',fc='#f0f6f5',ec='#cadbd9',lw=1))
 ax.text(x+.018,y+h-.045,title,fontsize=12,weight='bold',color=color,va='top')
 ax.text(x+.018,y+h-.103,body,fontsize=10.3,va='top',linespacing=1.55)
def arrow(ax,a,b):ax.annotate('',xy=b,xytext=a,arrowprops={'arrowstyle':'-|>','color':GRAY,'lw':1.4})
# 1 explicit workflow, no historical corrections
fig=plt.figure(figsize=(14,11));ax=fig.add_axes([.04,.04,.92,.90]);ax.set_xlim(0,1);ax.set_ylim(0,1);ax.axis('off')
fig.text(.055,.97,'1  |  Accessible images → inspectable spatial profiles',fontsize=22,weight='bold')
ax.text(0,.98,'A   DATA PREPARATION',weight='bold',color=TEAL,fontsize=13)
box(ax,.01,.765,.285,.16,'Public photograph','Wikimedia composite\n54 columns; primary workflow')
box(ax,.36,.765,.285,.16,'Cleaned representation','Zenodo record 4469996\n52 columns; provider preprocessing',GOLD)
box(ax,.715,.765,.275,.16,'Measured units','Column crops → line units\nComponents and coordinates')
ax.plot([.15,.15,.85],[.765,.748,.748],color=GRAY,lw=1.2);arrow(ax,(.85,.748),(.85,.765));arrow(ax,(.65,.84),(.70,.84))
ax.text(.02,.735,'Source-specific preparation • separately fitted representations • same manuscript',fontsize=10,color=GRAY)
ax.text(0,.685,'B   CLASSICAL REPRESENTATION & SPATIAL ANALYSIS',weight='bold',color=TEAL,fontsize=13)
box(ax,.01,.455,.285,.18,'Three measurements','Relative stroke width\nRaw HOG shape\nSkeleton-normalized HOG')
box(ax,.36,.455,.285,.18,'Unsupervised fitting','30 component types → residuals\nPCA → line / column summaries\nNo alphabet or writer labels')
box(ax,.715,.455,.275,.18,'Spatial profile','Ordered single-split scan\nTrajectories and positional parts\nPhysical axis: Columns 1–54')
arrow(ax,(.30,.54),(.35,.54));arrow(ax,(.65,.54),(.70,.54))
ax.text(0,.385,'C   ASSESSMENT & RESEARCH QUESTIONS',weight='bold',color=TEAL,fontsize=13)
box(ax,.01,.135,.285,.19,'Predictive evaluation','Spatial holdouts and buffers\nTraining-only transformations\nFold-level and pooled losses')
box(ax,.36,.135,.285,.19,'Consistency & sensitivity','Cross-source comparison\nParameter sensitivity\nResampling and null calibration')
box(ax,.715,.135,.275,.19,'Research output','Broad spatial organization\nAssociated visual measurements\nRegions for closer investigation')
arrow(ax,(.30,.225),(.35,.225));arrow(ax,(.65,.225),(.70,.225))
ax.text(.01,.06,'Primary pipeline: conventional image processing + classical ML; no neural networks or deep learning.',fontsize=11,weight='bold')
ax.text(.01,.025,'Zenodo input includes upstream neural binarization and cleaning. A single split does not estimate writer count.',fontsize=10,color=GRAY)
save(fig,'fig01_workflow')
# Real-evidence figures reused without changing pixel content
shutil.copyfile(SRC/'visual_22.png',OUT/'fig04_unified_spatial_profiles.png')
shutil.copyfile(SRC/'visual_11.png',OUT/'fig03_column_overview.png')
# fig02: source and measurement examples combined, retaining original orientation
fig=plt.figure(figsize=(14,19));fig.text(.04,.975,'2  |  From public imagery to measured components',fontsize=22,weight='bold')
for rect,img,title in [([.03,.635,.94,.32],'visual_03.png','A  Paired source examples'),([.03,.305,.94,.32],'visual_14.png','B  Column → line → component'),([.12,.02,.76,.275],'visual_10.png','C  Component inputs at known positions')]:
 a=fig.add_axes(rect);a.imshow(Image.open(SRC/img));a.axis('off');a.set_title(title,loc='left',fontsize=14,pad=8)
save(fig,'fig02_inputs_and_measurements')
# predictive rows points and diamond, same x scale
fold=table('v003','cut_interval/cut_interval_sensitivity_by_fold.csv');summ=table('v003','cut_interval/cut_interval_sensitivity_summary.csv')
features=['stroke_width','shape_raw','shape_stroke_normalized'];labels=['Relative width','Raw-shape axis','Normalized-shape axis'];sources=['wikimedia_matched','zenodo_cleaned'];sn=['Wikimedia photograph','Zenodo cleaned'];colors=[TEAL,GOLD]
fig,axes=plt.subplots(1,2,figsize=(14,6.7),sharex=True,sharey=True)
for ax,source,name,col in zip(axes,sources,sn,colors):
 for i,(f,label) in enumerate(zip(features,labels)):
  target='full_vector' if f=='stroke_width' else 'projected_axis';g=fold[(fold.source==source)&(fold.feature==f)&(fold.model=='step')&(fold.target==target)].sort_values('fold',key=lambda x:x.str.split('-').str[0].astype(int));ss=summ[(summ.source==source)&(summ.feature==f)&(summ.model=='step')&(summ.target==target)].iloc[0];y=2-i
  ax.axhspan(y-.39,y+.39,color='#f3f7f6',zorder=0)
  for offset,(_,row) in zip(np.linspace(-.24,.24,6),g.iterrows()):ax.scatter(row.ratio_midpoint,y+offset,s=42,c=col,alpha=.5,edgecolors='white',linewidths=.5)
  ax.scatter(ss.pooled_ratio_midpoint,y,marker='D',s=105,color=col,edgecolors=INK,zorder=4)
  ax.text(2.0,y,f'{ss.pooled_ratio_midpoint:.3f}\n{int(ss.folds_improvement_persists)}/6 folds',ha='right',va='center',fontsize=10,color=col,weight='bold')
 ax.axvline(1,color=GRAY,ls='--',lw=1);ax.set_title(name,color=col,loc='left',pad=18);ax.set_xlim(0,2.1);ax.set_ylim(-.55,2.55);ax.set_yticks([2,1,0],labels);ax.set_xlabel('Held-out loss / constant-model loss');ax.grid(axis='x',alpha=.15)
fig.suptitle('5  |  Predictive structure, evaluated on held-out regions',fontsize=21,weight='bold',x=.035,ha='left',y=.98)
fig.text(.035,.015,'Circles: six spatial folds. Diamonds: pooled component-weighted ratios. Lower than 1 is better.\nAll representations are fitted on training material only. Fold counts denote improvement, not independent statistical tests.',fontsize=10,color=GRAY)
fig.subplots_adjust(left=.16,right=.97,bottom=.20,top=.82,wspace=.22);save(fig,'fig05_held_out_prediction')
# supplement calibration
cal=table('v003','calibration/calibration_summary.csv');deps=['D1_independent_offsets_estimated_cov','D2lin_serial_linear_detrended','D2spl_serial_spline_detrended','D3_stress'];dn=['Independent\noffsets','Serial: linear\ndetrending','Serial: spline\ndetrending','Stress']
fig,axs=plt.subplots(1,3,figsize=(14,5.5),sharey=True)
for ax,f,title in zip(axs,features,['Relative width','Raw shape','Normalized shape']):
 g=cal[(cal.feature==f)&(cal.pattern=='constant')].set_index('dependence').loc[deps];v=g.reject_0_05.values
 ax.errorbar(range(4),v,yerr=[v-g.ci_low_0_05.values,g.ci_high_0_05.values-v],fmt='o',color=TEAL,ms=7,capsize=4);ax.axhline(.05,color=GOLD,ls='--');ax.set_xticks(range(4),dn,fontsize=9);ax.set_ylim(-.02,1.1);ax.set_title(title,loc='left');ax.grid(axis='y',alpha=.15)
 for k,val in enumerate(v):ax.text(k,val+.055,f'{val:.3f}',ha='center',fontsize=10)
axs[0].set_ylabel('Rejection proportion at nominal 0.05');fig.suptitle('S1  |  Dependence changes the permutation reference',fontsize=20,weight='bold',x=.03,ha='left')
fig.text(.03,.025,'Simulated constant-mean data; 500 replicates per setting. Error bars: 95% Monte Carlo intervals.\nConditional on a fixed representation. These are scenario-specific rates, not error probabilities for the manuscript.',fontsize=10,color=GRAY);fig.subplots_adjust(bottom=.25,top=.80,wspace=.15);save(fig,'supp01_dependence_calibration')
# fullvector and PCs all targets
fig,axs=plt.subplots(1,2,figsize=(14,6),sharey=True);targets=['full_vector','projected_axis','pca_1','pca_3','pca_5','pca_10']
for ax,s,name in zip(axs,sources,sn):
 for f,c,label in zip(features[1:],[TEAL,GOLD],['Raw shape','Normalized shape']):
  g=summ[(summ.source==s)&(summ.feature==f)&(summ.model=='step')].set_index('target').loc[targets];ax.plot(range(6),g.pooled_ratio_midpoint,'o-',label=label,c=c)
 ax.axhline(1,c=GRAY,ls='--');ax.set_xticks(range(6),['Full\nvector','Training\naxis','PC 1','PC 1–3','PC 1–5','PC 1–10']);ax.set_title(name,loc='left');ax.grid(axis='y',alpha=.15);ax.legend(frameon=False,loc='lower right');ax.set_ylim(.65,1.06)
axs[0].set_ylabel('Pooled held-out loss / constant-model loss');fig.suptitle('S2  |  Shape prediction depends on the response representation',fontsize=19,weight='bold',x=.03,ha='left');fig.text(.03,.025,'All predefined targets shown. Each target defines a different prediction task; ratios do not measure a common quantity of information.',fontsize=10,color=GRAY);fig.subplots_adjust(bottom=.22,top=.82);save(fig,'supp02_shape_targets')
# line spacing
sp=table('v002','tables/spacing_prediction_summary.csv');fig,axs=plt.subplots(1,2,figsize=(14,6),sharey=True)
for ax,s,name,col in zip(axs,sources,sn,colors):
 for j,model in enumerate(['linear_plus_spacing vs linear (paired)','smooth_plus_spacing vs smooth (paired)']):
  g=sp[(sp.source==s)&(sp.normalisation=='norm')&(sp.predictor_set=='C_both')&(sp.model==model)].set_index('target').loc[features]
  ax.scatter(g.paired_pooled_ratio,np.arange(3)+(j-.5)*.18,marker=['o','D'][j],color=col,s=70,label=['Beyond linear position','Beyond smooth position'][j])
 ax.set_yticks(range(3),labels);ax.axvline(1,c=GRAY,ls='--');ax.set_title(name,loc='left',color=col);ax.set_xlim(.93,1.05);ax.set_xlabel('Loss with spacing / loss without spacing');ax.grid(axis='x',alpha=.15);ax.legend(fontsize=9,frameon=False)
fig.suptitle('S3  |  Local spacing adds limited predictive value',fontsize=20,weight='bold',x=.03,ha='left');fig.text(.03,.02,'Both adjacent centre-path spacings; normalized by pair component height. Identical held-out rows within each comparison.\nPooled ratios; lower than 1 indicates improvement. Width uses its scalar target; shape uses training-derived axes.',fontsize=10,color=GRAY);fig.subplots_adjust(left=.16,right=.98,bottom=.23,top=.82,wspace=.2);save(fig,'supp03_spacing_increment')
# preserved additional context
for old,new in [('visual_01.png','supp04_original_composite.png'),('visual_16.png','supp05_conditional_resampling.png'),('visual_20.png','supp06_column_stability.png')]:shutil.copyfile(SRC/old,OUT/new)
# reproducible illustration provenance
for name in ['component_example_provenance.csv','regional_example_selection.csv','regional_example_selection_method.json']:shutil.copyfile(SRC/name,OUT/name)
items=[
('fig01_workflow','Workflow','New schematic of the final analysis. Inputs are separately fitted representations of one manuscript. Feature learning and positional partitioning use no alphabet or writer labels. Source-specific preparation branches are conceptual; neither input is derived from the other in this workflow.'),
('fig02_inputs_and_measurements','Real inputs and measured units','Paired Columns 25, 29 and 30; a Column 29 line overlay; and component examples at six spatial positions. These archived evidence images retain orientation and original labels. Components are not necessarily letters, and examples do not certify segmentation accuracy or dictionary membership. Source images: Wikimedia Commons Great Isaiah Scroll.jpg and Zenodo DOI 10.5281/zenodo.4469996. Verify final attribution and reuse terms before submission.'),
('fig03_column_overview','Whole-column overview','Archived correlation and principal-component panels from the earlier column analysis. The baseline uses a different 80-type frequency representation and is descriptive context, not a controlled resolution-only comparison. Quantitative baseline panels must be traceable to their original outputs before submission; this asset is retained for visual continuity.'),
('fig04_unified_spatial_profiles','Features, spatial trajectories and positional parts','Approved unified figure retained unchanged. Each feature pairs component examples from Columns 1, 29 and 50 with source trajectories and single-split assignment strips. Insets enlarge Columns 25–30. Examples are similarity-selected illustrations, not regional averages or verified same-character matches. Purple indicates a mixed column; gaps mark unavailable columns. Width curves are measured relative width; shape curves are held-out scores. These assignments are positional parts, not writer identities.'),
('fig05_held_out_prediction','Training-only predictive assessment','New chart from stage3 v003 cut-interval tables. Six circles per target show fold ratios; diamonds show pooled component-weighted ratios. Counts report folds improving over a constant. All target-specific step intervals yield identical evaluated losses across the tested grid. No independent-fold confidence interval is implied.'),
('supp01_dependence_calibration','Supplement S1 — dependence calibration','New chart from v003 constant-mean simulation rows. Monte Carlo intervals describe each simulated scenario. These results constrain inference from the column-block permutation procedure and do not estimate the historical correctness of the manuscript boundary.'),
('supp02_shape_targets','Supplement S2 — all shape targets','New chart showing every predefined shape response dimension, including unfavorable outcomes. Pooled ratios compare step and constant models within the same target; different targets are not a common information scale.'),
('supp03_spacing_increment','Supplement S3 — spacing extension','New chart from v002. Above and below normalized centre-path spacings are used together. The plot compares models with and without spacing at identical held-out rows; this completed exploratory extension has limited incremental support.'),
('supp04_original_composite','Supplement S4 — original image orientation','Original composite and archived analytical strip. Analytical column order is left to right; manuscript text inside each crop remains upright and unmirrored.'),
('supp05_conditional_resampling','Supplement S5 — original permutation and bootstrap displays','Archived diagnostic preserved as supplementary context. Small column-reordering probabilities are conditional on that reference scheme; dependence calibration is shown in S1. Bootstrap concentration is conditional on the representation and resampling scheme and does not establish an exact physical boundary.'),
('supp06_column_stability','Supplement S6 — baseline stability','Archived whole-column stability panel. The two-group display is a descriptive baseline; its detailed computation and original outputs must accompany any submission use.')]
css='''body{margin:0;background:#edf2f1;color:#193b40;font:17px/1.6 system-ui,sans-serif;direction:ltr}header,main{max-width:1150px;margin:auto}header{padding:45px 24px 25px}h1{font-size:36px;line-height:1.15}h2{font-size:25px}article{background:white;padding:28px;margin:24px 0;border-radius:12px;box-shadow:0 3px 18px #1232}img{width:100%;height:auto;display:block}p{max-width:1000px}.tag{color:#9d622e;font-size:13px;letter-spacing:2px;text-transform:uppercase}nav a{display:inline-block;margin:5px 10px 5px 0;color:#177c83}summary{cursor:pointer;font-size:24px;font-weight:bold;padding:20px}footer{padding:30px;font-size:13px} @media print{body{background:white}article{box-shadow:none;break-before:page}nav{display:none}}'''
sections=[];caps=[]
for idx,(stem,title,cap) in enumerate(items):
 png=OUT/(stem+'.png');b=base64.b64encode(png.read_bytes()).decode();sections.append(f'<article id="{stem}"><div class="tag">{"Main article" if idx<5 else "Supporting information"}</div><h2>{html.escape(title)}</h2><img src="data:image/png;base64,{b}" alt="{html.escape(title)}"><p>{html.escape(cap)}</p></article>');caps.append(f'## {title}\n\nFile: `{stem}.png`\n\n{cap}\n')
page=f'<!doctype html><html lang="en" dir="ltr"><meta charset="utf-8"><title>Isaiah scroll — revised visual sequence</title><style>{css}</style><header><div class="tag">Research figure review · 8 October 2026</div><h1>From public imagery<br>to spatial evidence</h1><p>A complete visual sequence for the revised article. Existing manuscript evidence is retained; predictive and supplementary validation charts are regenerated from frozen outputs. No new experiment is introduced.</p><nav>'+''.join(f'<a href="#{x[0]}">Figure {i+1}</a>' for i,x in enumerate(items[:5]))+'</nav></header><main>'+''.join(sections[:5])+'<details><summary>Supporting figures — calibration, spacing and additional diagnostics</summary>'+''.join(sections[5:])+'</details></main><footer>Working figures for review. Image permissions and archival baseline provenance require final submission checks. New charts include SVG exports; reused raster figures retain their native resolution.</footer></html>'
(OUT/'visual_gallery.html').write_text(page);(OUT/'captions.md').write_text('# Revised figure sequence\n\n'+ '\n'.join(caps))
(OUT/'README.md').write_text('# Visual review package\n\nOpen visual_gallery.html for the self-contained visual sequence. Five main and six supporting figures; no analysis rerun.\n\nNew charts/schematic have PNG and SVG files. Archived raster evidence is reused without inventing coordinates or data. Source table copies are in data/. build_visuals.py records construction but requires the archived assets and review ZIPs identified in the script. Component specimen provenance is included.\n\nThe historical whole-column panels are illustration assets; independent numerical reconstruction was not possible from this asset archive alone. Final submission should recover their originating tables. The main calibration panel proposed earlier is now supplementary, following the revised editorial emphasis.\n')
manifest={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in OUT.rglob('*') if p.is_file() and p.suffix!='.zip' and p.name!='manifest.json'};(OUT/'manifest.json').write_text(json.dumps(manifest,indent=2))
with zipfile.ZipFile(OUT/'isaiah_revised_visuals.zip','w',zipfile.ZIP_DEFLATED) as z:
 for p in OUT.rglob('*'):
  if p.is_file() and p.suffix!='.zip':z.write(p,p.relative_to(OUT))
print('Generated',len(items),'figures and self-contained HTML gallery')
