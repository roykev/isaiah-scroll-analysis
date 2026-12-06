from pathlib import Path
import numpy as np,pandas as pd
from PIL import Image
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle,ConnectionPatch
import shutil
R=Path('/workspace/scratch/1814579f301b');O=Path(__file__).resolve().parent;A=R/'deliverables/visual_series/assets'
T='#137f88';OR='#cc7037';M='#607582';INK='#173743'
plt.rcParams.update({'font.family':'DejaVu Sans','text.color':INK,'axes.spines.top':False,'axes.spines.right':False})
def strip(f,pos):
 a=f.add_axes(pos)
 for c in range(1,55):a.imshow(Image.open(A/f'thumb_{c:02}.png'),extent=(c-.48,c+.48,0,1),aspect='auto')
 a.set(xlim=(.5,54.5),ylim=(0,1),yticks=[],xticks=[1,5,10,15,20,25,30,35,40,45,50,54]);a.tick_params(labelsize=9)
def save(f,n):
 f.savefig(O/f'visual_{n:02}.png',dpi=160);plt.close(f)
# Figure 5: archived matrix and PC1 only; no numerical reconstruction.
f=plt.figure(figsize=(14,11));strip(f,[.09,.88,.79,.055]);mat=Image.open(R/'ppt_inspect/image2.png')
a=f.add_axes([.09,.36,.79,.45]);a.imshow(mat.crop((94,55,1441,1406)),extent=(.5,54.5,54.5,.5),aspect='auto');a.set(xticks=[1,10,20,30,40,54],yticks=[1,10,20,30,40,54],ylabel='Physical column');a.set_title('A  Column-profile correlation',loc='left',weight='bold')
b=f.add_axes([.90,.36,.025,.45]);b.imshow(mat.crop((1525,55,1592,1406)),aspect='auto',extent=(0,1,-.6,.6));b.set(xticks=[],yticks=[-.6,-.3,0,.3,.6]);b.yaxis.tick_right()
im=Image.open(R/'ppt_inspect/image5.png');ar=np.array(im.convert('RGB'));mask=((ar[:,:,0]==31)&(ar[:,:,1]==119)&(ar[:,:,2]==180))|((ar[:,:,0]==255)&(ar[:,:,1]==127)&(ar[:,:,2]==14));xx=np.where(mask.sum(axis=0)>0)[0];g=np.split(xx,np.where(np.diff(xx)>1)[0]+1);centers=np.array([v.mean() for v in g]);assert len(centers)==54;step=np.median(np.diff(centers));lo=round(centers[0]-step/2);hi=round(centers[-1]+step/2)
a=f.add_axes([.09,.115,.79,.16]);a.imshow(im.crop((lo,54,hi,505)),extent=(.5,54.5,-6.5,8.1),aspect='auto');a.set(xticks=[1,5,10,15,20,25,30,35,40,45,50,54],yticks=[-6,-3,0,3,6],ylabel='PC1 score',xlabel='Physical column · 1 → 54');a.set_title('B  PC1 scores and original group assignments',loc='left',weight='bold')
f.text(.09,.03,'Original raster data retained; column centers aligned without reconstructing numerical values.\nBaseline: 80 component types and an explicitly requested two-group display.',size=10,color=M);save(f,11)
f=plt.figure(figsize=(13,6));a=f.add_axes([.035,.10,.93,.77]);a.imshow(Image.open(R/'ppt_inspect/image3.png'));a.axis('off');f.text(.04,.94,'Co-clustering stability under baseline perturbations',size=18,weight='bold');f.text(.04,.035,'Original presentation panels retained. Assignment stability is conditional on these perturbations.',size=10,color=M);save(f,20)
# Figure 6A is the explicitly labelled exploratory specimen panel already reviewed.
shutil.copyfile(R/'deliverables/fig6_regional_preview/fig6_regional_examples.png',O/'visual_19.png')
w=pd.read_csv(R/'evidence_map_inputs/isaiah_figures/data/per_column_side_by_side.csv').set_index('physical_column');F=['stroke_width','shape_raw','shape_stroke_normalized'];L=['Relative stroke width','Raw shape','Stroke-normalized shape']
f=plt.figure(figsize=(15,10));strip(f,[.09,.90,.85,.055])
for i,(feat,lab) in enumerate(zip(F,L)):
 a=f.add_axes([.09,.655-i*.255,.85,.175]);a.axvspan(24.5,30.5,color='#fbefe2')
 for src,col,name in [('wikimedia_matched',T,'Wikimedia matched'),('zenodo_cleaned',OR,'Zenodo cleaned')]:
  key=src+('__stroke_width_rel' if i==0 else '__score_'+feat);v=w[key].reindex(range(1,55));a.plot(v.index,v,c=col,lw=1.7,label=name)
 a.set(xlim=(.5,54.5),xticks=[1,5,10,15,20,25,30,35,40,45,50,54],ylabel='Relative width' if i==0 else 'Held-out score');a.set_title(lab,loc='left',weight='bold');a.grid(alpha=.13)
 if i==0:a.legend(frameon=False,ncol=2,fontsize=10)
 if i==2:a.set_xlabel('Physical column · 1 → 54')
f.text(.09,.035,'All retained components contribute to these archived profiles; the selected specimens in Panel A are illustrations.\nFeature scales differ. Shading marks Columns 25–30 for inspection, not a confidence interval.',size=10,color=M);save(f,12)
# Figure 9: framed external insets, exact same values and common overview/zoom y limits.
f=plt.figure(figsize=(16,12));strip(f,[.08,.90,.57,.055])
for i,(feat,lab) in enumerate(zip(F,L)):
 y=.65-i*.26;a=f.add_axes([.08,y,.57,.165]);a.axvspan(24.5,30.5,color='#fbefe2')
 vals=[]
 for src,col,name in [('wikimedia_matched',T,'Wikimedia matched'),('zenodo_cleaned',OR,'Zenodo cleaned')]:
  v=w[src+'__score_'+feat].reindex(range(1,55));vals.extend(v.dropna());a.plot(v.index,v,c=col,lw=1.5,label=name)
 low=min(vals)-.2;high=max(vals)+.2;a.set(xlim=(.5,54.5),ylim=(low,high),xticks=[1,10,20,25,30,40,50,54],ylabel='Held-out score');a.axhline(0,c=M,lw=.5);a.set_title(lab,loc='left',weight='bold');a.grid(alpha=.12)
 if i==0:a.legend(frameon=False,ncol=2,fontsize=8)
 a.add_patch(Rectangle((24.5,low),6,high-low,fill=False,ec=OR,lw=1.1))
 ins=f.add_axes([.73,y,.22,.165],facecolor='#fffaf4')
 for src,col in [('wikimedia_matched',T),('zenodo_cleaned',OR)]:ins.plot(range(25,31),w.loc[25:30,src+'__score_'+feat],c=col,marker='o',ms=3,lw=1.5)
 ins.set(xlim=(24.5,30.5),ylim=(low,high),xticks=range(25,31));ins.axhline(0,c=M,lw=.5);ins.set_title('Zoom: Columns 25–30 · same data',fontsize=10,pad=10)
 for sp in ins.spines.values():sp.set_visible(True);sp.set_color(OR)
 for yy in [low,high]:f.add_artist(ConnectionPatch((30.5,yy),(24.5,yy),coordsA=a.transData,coordsB=ins.transData,color=OR,lw=.65,alpha=.65,clip_on=False))
 b=f.add_axes([.08,y-.058,.57,.036]);wa=28.5+1/30 if i==0 else 25.5;zb=28.5+[18,14,17][i]/30
 for row,cut in [(1,wa),(0,zb)]:
  for c in range(1,55):
   color='white' if c in [16,46] else '#aa93bc' if c-.5<cut<c+.5 else '#acd2de' if c+.5<=cut else '#f1ae75';b.add_patch(Rectangle((c-.5,row),1,1,fc=color,ec='white',lw=.15))
 b.set(xlim=(.5,54.5),ylim=(0,2),xticks=[],yticks=[.5,1.5],yticklabels=['Z','W']);b.tick_params(length=0)
f.text(.08,.025,'Each zoom repeats the highlighted data with the same vertical scale as its overview. No new fitting or rescaling.\nStrips show source-specific positional parts; purple denotes a split column. Missing Columns 16 and 46 remain gaps.',size=10,color=M);save(f,17)
