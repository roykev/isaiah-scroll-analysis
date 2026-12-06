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


def panel(x,y,w,h,c,title):
 a.add_patch(FancyBboxPatch((x,y),w,h,boxstyle='round,pad=0,rounding_size=10',facecolor='white',edgecolor='#cbd6d9',linewidth=1.2))
 a.plot([x+16,x+w-16],[y+48,y+48],color=c,alpha=.35,lw=1.2)
 text(x+18,y+16,title,14,ink,'bold')
text(40,24,'1  |  From public images to spatial evidence',28,ink,'bold')
text(40,76,'Study roadmap · imagery → measurements → assessment',16,muted)
stage(120,colors[0],'A','From imagery to measurement units','Source images and crops remain unmirrored.','Fig 2')
xs=[40,430,820,1210]
for x,title in zip(xs,['1 · Source representations','2 · Column crop','3 · Detected lines','4 · Component objects']):panel(x,195,350,360,colors[0],title)
crop(5,(.08,.062,.681,.098),58,261,314,40)
crop(2,(.448,.160,.558,.303),60,315,142,187)
crop(2,(.581,.183,.659,.268),219,321,140,177)
text(69,520,'Wikimedia',10,colors[0]);text(218,520,'Zenodo cleaned',10,'#d87639')
crop(2,(.204,.477,.325,.638),448,259,314,242)
text(448,520,'Example: Column 29',11,muted)
crop(2,(.446,.478,.566,.638),838,259,314,242)
text(838,520,'Assigned line paths',11,muted)
crop(2,(.68,.518,.93,.576),1228,263,314,101)
crop(2,(.582,.817,.627,.945),1330,386,100,115)
text(1228,520,'Shapes without alphabet labels',11,muted)
for x in [390,780,1170]:arrow(x+4,385,x+36,385,colors[0])
stage(581,colors[1],'B','From measurements to spatial profiles','Complementary representations make spatial variation inspectable.','Figs 3–5')
panel(40,658,740,342,colors[1],'1 · Feature measurements')
panel(820,658,740,342,colors[1],'2 · Profiles along the scroll')
for idx,(name,box) in enumerate([('Relative stroke width',(.08,.196,.23,.227)),('Raw shape',(.08,.467,.23,.500)),('Stroke-normalized shape',(.08,.739,.23,.772))]):
 y=727+idx*68;crop(5,box,76,y,218,44);text(325,y+11,name,15)
text(65,948,'Shape: types → residuals → PCA\nWidth: mean component measurement',11,colors[1])
arrow(785,828,815,828,colors[1])
crop(5,(.08,.062,.681,.107),842,716,692,52)
crop(5,(.038,.247,.686,.380),842,786,692,145)
text(842,946,'Width example · Columns 1 → 54 · shading: inspection region',10,muted)
text(842,970,'Teal / orange curves: Wikimedia / Zenodo cleaned',10,muted)
stage(1025,colors[2],'C','From profiles to assessment','Complementary checks; detailed results appear in the referenced figures.','Figs 3–6 + Supplement')
for x,t in zip(xs,['Column / line views','Spatial holdouts','Cross-source agreement','Parameter sensitivity']):panel(x,1102,350,246,colors[2],t)
crop(3,(.055,.17,.958,.669),57,1161,316,117)
crop(6,(.025,.111,.455,.316),447,1161,316,117)
crop(5,(.747,.510,.965,.651),837,1158,316,123)
for y,label in [(1165,'Dictionary size'),(1203,'Patch / processing choices'),(1241,'Random initialization')]:
 rect(1227,y,316,29,'#f1f3f4');text(1240,y+6,label,11,muted)
for x,txt in zip(xs,['Whole-column correlation;\nline profiles add local resolution.','Unseen-region loss: lower is better.\nDots: folds; diamonds: pooled.','Raw-shape example: Columns 25–30.\nSame locations, two representations.','Refit and compare spatial profiles\nand estimated cut locations.']):text(x+18,1299,txt,10,muted)
text(40,1370,'Existing image and chart excerpts · Zenodo includes upstream neural preprocessing · No new analyses',10,muted)
fig.savefig(P/'Fig1_study_map_v003.png',dpi=180);fig.savefig(P/'Fig1_study_map_v003.svg');plt.close(fig)
caption='Study roadmap. A: Source representations are prepared as column crops, assigned lines and component objects; Column 29 illustrates the extraction sequence. B: Width, raw shape and stroke-normalized shape connect image measurements to spatial profiles; the thumbnail reproduces existing width results. C: Column/line views, held-out prediction, cross-source comparison and parameter sensitivity provide complementary assessments. All image and chart excerpts come from existing figures; thumbnails orient the reader to the detailed figures rather than provide independent results. Within-source part colors in the strips differ from the curve colors used for source identity; the complete legend is in Fig 5. Statistical charts and detailed captions remain in their full-size figures.'
(P/'caption.md').write_text(caption)
html='<!doctype html><html lang="en" dir="ltr"><meta charset="utf-8"><title>Study roadmap v003</title><style>body{max-width:1500px;margin:30px auto;padding:20px;font:17px/1.6 Arial;color:#183d44}img{width:100%}p{max-width:1150px}</style><img src="data:image/png;base64,'+base64.b64encode((P/'Fig1_study_map_v003.png').read_bytes()).decode()+'"><p>'+caption+'</p></html>'
(P/'study_map_v003.html').write_text(html)
with zipfile.ZipFile(P/'study_map_v003.zip','w',zipfile.ZIP_DEFLATED) as z:
 for n in ['Fig1_study_map_v003.png','Fig1_study_map_v003.svg','study_map_v003.html','caption.md','build.py']:z.write(P/n,n)
