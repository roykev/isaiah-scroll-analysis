from pathlib import Path
import matplotlib;matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
from PIL import Image
import base64,zipfile
P=Path(__file__).resolve().parent;F=P.parent/'manuscript_revision_20261011/figures'
fig=plt.figure(figsize=(16,14),facecolor='white');a=fig.add_axes([0,0,1,1]);a.set(xlim=(0,1600),ylim=(1400,0));a.axis('off')
ink='#183d44';muted='#587179'; colors=['#187e87','#78608d','#b36b36']
def text(x,y,s,size=15,color=ink,weight='normal',**kw):a.text(x,y,s,fontsize=size,color=color,weight=weight,va='top',**kw)
def rect(x,y,w,h,c):a.add_patch(FancyBboxPatch((x,y),w,h,boxstyle='round,pad=0,rounding_size=15',facecolor=c,edgecolor='none'))
def arrow(x,y,u,v,c=muted):a.add_patch(FancyArrowPatch((x,y),(u,v),arrowstyle='-|>',mutation_scale=18,color=c,lw=1.6))
def crop(n,box,x,y,w,h):
 im=Image.open(F/f'Fig{n}.png'); W,H=im.size;im=im.crop(tuple(round(v*t) for v,t in zip(box,[W,H,W,H])))
 ax=fig.add_axes([x/1600,1-(y+h)/1400,w/1600,h/1400]);ax.imshow(im);ax.axis('off')
def stage(y,c,l,title,sub,refs):
 rect(35,y,1530,60,'#f0f4f3');rect(48,y+10,40,40,c);text(60,y+15,l,19,'white','bold');text(106,y+9,title,20,ink,'bold');text(107,y+37,sub,11,muted);text(1515,y+22,refs,12,c,'bold',ha='right')
text(45,25,'1  |  A visual map of the study',29,ink,'bold')
text(45,78,'How much spatial structure can public images and classical methods reveal?',20)
text(45,112,'Historical context: the debate over one or multiple scribes in the Great Isaiah Scroll.',13,muted)
stage(158,colors[0],'A','From images to measurement units','Two representations of the same manuscript; fitted separately.','Expanded in Fig 2')
crop(5,(.08,.061,.681,.109),100,229,1400,83)
text(100,312,'Column 1',11,muted);text(1500,312,'54',11,muted,ha='right')
# paired inputs / segmentation / components, genuine excerpts
crop(2,(.443,.157,.661,.305),75,352,260,205)
text(75,338,'Source representations',13,ink,'bold')
text(74,565,'Wikimedia / Zenodo cleaned',11,muted)
crop(2,(.443,.476,.568,.638),535,350,175,210)
text(493,338,'Detected lines · Column 29',13,ink,'bold')
crop(2,(.679,.517,.932,.577),1020,352,475,135)
text(1020,338,'Line paths and component boxes',13,ink,'bold')
text(1020,509,'No transcription, alphabet labels\nor writer labels enter feature fitting.',14)
arrow(349,447,490,447,colors[0]);arrow(740,447,988,423,colors[0]);arrow(830,300,628,332,colors[0])
stage(605,colors[1],'B','From measurements to spatial profiles','Classical features, component types and PCA; descriptive profiles and ordered scans.','Expanded in Figs 3–5')
text(65,690,'Three complementary measurements',15,ink,'bold')
for idx,(name,box) in enumerate([('Relative stroke width',(.08,.196,.23,.227)),('Raw shape',(.08,.467,.23,.500)),('Stroke-normalized shape',(.08,.739,.23,.772))]):
 y=731+idx*73;crop(5,box,68,y,175,45);text(270,y+12,name,14)
arrow(540,828,636,828,colors[1])
crop(5,(.038,.512,.686,.653),655,696,850,245)
text(657,951,'W: Wikimedia (teal)   ·   Z: Zenodo cleaned (orange)',11,muted)
text(657,974,'Raw-shape example; shading marks an inspection region.',10,muted)
text(65,977,'30 visual types → type-centered residuals → line / multi-line representations',14,colors[1],'bold')
stage(1030,colors[2],'C','From assessment to research priorities','Assess predictive structure, agreement and sensitivity.','Fig 6 + Supporting information')
for x,title,body in [(65,'Spatial holdouts','Fit on training regions;\nevaluate unseen columns.'),(575,'Cross-source comparison','Compare corresponding columns\nand estimated partitions.'),(1085,'Sensitivity checks','Vary processing choices;\nexamine dependence assumptions.')]:
 text(x,1113,title,16,ink,'bold');text(x,1152,body,13,muted)
rect(65,1220,1470,89,'#edf4f1');text(88,1237,'RESEARCH OUTPUT',12,colors[0],'bold');text(88,1265,'Broad spatial patterns  •  Associated visual features  •  Regions for closer inspection',18,ink,'bold')
text(65,1330,'Analytical direction: Columns 1 → 54. Image excerpts remain unmirrored; chart gaps retain missing columns.',11,muted)
text(65,1355,'Zenodo includes upstream neural binarization. Agreement is comparative stability, not historical ground truth.',11,muted)
fig.savefig(P/'Fig1_study_map.png',dpi=150);fig.savefig(P/'Fig1_study_map.svg');plt.close(fig)
caption='Study overview. Public images are converted into measurement units (A), summarized as spatial feature profiles (B), and assessed through held-out prediction, cross-source comparison and sensitivity analyses (C). Subsequent figures expand these stages. Insets reproduce existing manuscript examples and the archived raw-shape chart; no new measurements are introduced. The two sources show the same manuscript, with independent photographic acquisition unresolved. Component examples are illustrative, not verified same-character pairs.'
html='<!doctype html><html lang="en" dir="ltr"><meta charset="utf-8"><title>Study map and figure navigation</title><style>body{max-width:1150px;margin:40px auto;padding:24px;color:#183d44;font:17px/1.6 Arial}img{width:100%}.stage{padding:12px 18px;background:#edf3f2;font-weight:bold;border-left:6px solid #187e87;margin-top:55px}p{max-width:950px}h1{font-size:30px}</style><h1>Study map and figure navigation</h1><p>Proposed opening figure, followed by existing figures with stage-level navigation. Data panels are unchanged. Stage badges sit outside each figure, preserving its original panel letters.</p>'
def embed(path):return '<img src="data:image/png;base64,'+base64.b64encode(path.read_bytes()).decode()+'">'
html+=embed(P/'Fig1_study_map.png')+'<p>'+caption+'</p>'
for n,label,c in [(2,'A · Image preparation and measurement units','#187e87'),(3,'B · Whole-column organization','#78608d'),(4,'B · Position-free shape profiles','#78608d'),(5,'B → C · Feature profiles and cross-source comparison','#78608d'),(6,'C · Predictive evaluation across spatial holdouts','#b36b36')]:
 html+=f'<div class="stage" style="border-color:{c}">Fig {n} · {label}</div>'+embed(F/f'Fig{n}.png')
(P/'study_map_preview.html').write_text(html)
(P/'caption_and_changes.md').write_text('# Proposed Fig 1\n\n'+caption+'\n\n## Other figures\n\nKeep all data panels. Add stage badges above figures: Fig 2 = A; Figs 3–4 = B; Fig 5 = B → C; Fig 6 = C. Do not relabel internal A/B/C panels: their labels are local to their figure. Add backward references to the study overview in captions. Fig 5 retains integrated examples, chart and assignment strips for each feature. No new tests, plots or confidence thresholds.\n')
with zipfile.ZipFile(P/'study_map_package.zip','w',zipfile.ZIP_DEFLATED) as z:
 for n in ['Fig1_study_map.png','Fig1_study_map.svg','study_map_preview.html','caption_and_changes.md','build.py']:z.write(P/n,n)
