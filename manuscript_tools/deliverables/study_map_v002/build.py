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

text(45,25,'1  |  From public images to spatial evidence',28,ink,'bold')
text(45,78,'A study roadmap · each stage is expanded in the figures that follow',16,muted)
stage(125,colors[0],'A','From imagery to measurement units','Read left to right. Source images and crops remain unmirrored.','Fig 2')
# Four aligned image stations; no miniature composite figures or crossing arrows.
for x,title in [(65,'1 · Source representations'),(465,'2 · Column crop'),(845,'3 · Detected lines'),(1210,'4 · Component objects')]:
 text(x,210,title,16,ink,'bold')
crop(5,(.08,.062,.681,.098),65,256,300,45)
crop(2,(.448,.160,.558,.303),72,315,120,208)
crop(2,(.581,.183,.659,.268),225,330,120,177)
text(70,535,'Wikimedia',11,colors[0]);text(218,535,'Zenodo cleaned',11,'#d87639')
crop(2,(.204,.477,.325,.638),485,258,235,269)
text(484,539,'Example: Column 29',12,muted)
crop(2,(.446,.478,.566,.638),863,258,235,269)
text(860,539,'Assigned line paths',12,muted)
crop(2,(.68,.518,.93,.576),1205,265,320,108)
crop(2,(.582,.817,.627,.945),1310,403,85,127)
text(1207,539,'Extracted shapes; no alphabet labels',11,muted)
for x,u in [(372,448),(747,826),(1118,1194)]:arrow(x,401,u,401,colors[0])
stage(590,colors[1],'B','From measurements to spatial profiles','Three representations connect visible components to variation along the scroll.','Figs 3–5')
for idx,(name,box) in enumerate([('Relative stroke width',(.08,.196,.23,.227)),('Raw shape',(.08,.467,.23,.500)),('Stroke-normalized shape',(.08,.739,.23,.772))]):
 y=687+idx*83;crop(5,box,65,y,170,45);text(260,y+10,name,14)
text(65,945,'Shape: types → residuals → PCA\nWidth: mean component measurement',12,colors[1],'bold')
arrow(565,815,650,815,colors[1])
crop(5,(.08,.062,.681,.107),690,669,820,62)
crop(5,(.038,.247,.686,.380),665,760,870,185)
text(688,960,'Example: relative width and scan-derived parts · Columns 1 → 54',11,muted)
text(688,982,'Teal: Wikimedia  ·  Orange: Zenodo cleaned  ·  Shading: inspection region',10,muted)
stage(1020,colors[2],'C','From profiles to assessment','Inspect organization, predictive performance, agreement and sensitivity.','Figs 3–6 + Supplement')
for x,t in [(65,'Column / line views'),(465,'Spatial holdouts'),(855,'Cross-source agreement'),(1255,'Parameter sensitivity')]:text(x,1105,t,15,ink,'bold')
crop(3,(.055,.17,.958,.669),60,1142,315,150)
text(65,1310,'Whole-column correlation;\nline profiles add local resolution.',11,muted)
crop(6,(.025,.111,.455,.316),449,1155,347,137)
text(465,1310,'Unseen-region loss · lower is better\nDots: folds; diamonds: pooled.',11,muted)
crop(5,(.747,.510,.965,.651),849,1140,339,150)
text(855,1310,'Same columns, two representations\nExample: raw shape, Columns 25–30.',11,muted)
for y,label in [(1150,'Dictionary size'),(1193,'Patch / processing choices'),(1236,'Random initialization')]:
 rect(1255,y,275,32,'#f1f3f4');text(1268,y+7,label,12,muted)
text(1255,1310,'Refit and compare profiles\nand estimated cut locations.',11,muted)
text(65,1371,'Existing image and chart excerpts · Zenodo includes upstream neural preprocessing · No new analyses',10,muted)
fig.savefig(P/'Fig1_study_map_v002.png',dpi=180);fig.savefig(P/'Fig1_study_map_v002.svg');plt.close(fig)
caption='Study roadmap. A: Source representations are prepared as column crops, assigned lines and component objects; Column 29 illustrates the extraction sequence. B: Width, raw shape and stroke-normalized shape connect image measurements to spatial profiles; the thumbnail reproduces existing width results. C: Column/line views, held-out prediction, cross-source comparison and parameter sensitivity provide complementary assessments. All image and chart excerpts come from existing figures; thumbnails orient the reader to the detailed figures rather than provide independent results. Within-source part colors in the strips differ from the curve colors used for source identity; the complete legend is in Fig 5. Statistical charts and detailed captions remain in their full-size figures.'
(P/'caption.md').write_text(caption)
html='<!doctype html><html lang="en" dir="ltr"><meta charset="utf-8"><title>Study roadmap v002</title><style>body{max-width:1500px;margin:30px auto;padding:20px;font:17px/1.6 Arial;color:#183d44}img{width:100%}p{max-width:1150px}</style><img src="data:image/png;base64,'+base64.b64encode((P/'Fig1_study_map_v002.png').read_bytes()).decode()+'"><p>'+caption+'</p></html>'
(P/'study_map_v002.html').write_text(html)
with zipfile.ZipFile(P/'study_map_v002.zip','w',zipfile.ZIP_DEFLATED) as z:
 for n in ['Fig1_study_map_v002.png','Fig1_study_map_v002.svg','study_map_v002.html','caption.md','build.py']:z.write(P/n,n)
