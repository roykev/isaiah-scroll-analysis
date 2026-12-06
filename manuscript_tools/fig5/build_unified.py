from pathlib import Path
import sys
import numpy as np,pandas as pd
from PIL import Image
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from skimage.morphology import skeletonize
from matplotlib.patches import Rectangle,ConnectionPatch,Patch
R=Path('/workspace/scratch/1814579f301b');O=Path(__file__).resolve().parent
sys.path.insert(0,str(R/'aligned_inputs/isaiah_run_20261005T112916Z/code'))
import scroll_lines,scroll
T='#137f88';OR='#cc7037';M='#607582';INK='#173743'
plt.rcParams.update({'font.family':'DejaVu Sans','text.color':INK,'axes.spines.top':False,'axes.spines.right':False})
sel=pd.read_csv(R/'deliverables/fig6_regional_preview/selection_provenance.csv');D={}
for c in [1,29,50]:
 p,_,_=scroll_lines.extract_letters(str(R/f'aligned_inputs/isaiah_run_20261005T112916Z/columns/col_{c:02}.png'));th,w=scroll.thin_patches(p);D[c]=(p,th,w)
w=pd.read_csv(R/'evidence_map_inputs/isaiah_figures/data/per_column_side_by_side.csv').set_index('physical_column')
f=plt.figure(figsize=(16,19),facecolor='white');f.text(.08,.975,'Visual features, spatial patterns and estimated parts',size=23,weight='bold')
f.text(.08,.953,'Each feature: examples → trajectory → estimated positional parts · two image sources',size=12,color=M)
a=f.add_axes([.08,.904,.60,.033])
for c in range(1,55):a.imshow(Image.open(R/f'deliverables/visual_series/assets/thumb_{c:02}.png'),extent=(c-.48,c+.48,0,1),aspect='auto')
a.set(xlim=(.5,54.5),ylim=(0,1),yticks=[],xticks=[1,10,20,29,40,50,54]);a.tick_params(labelsize=9)
for r,(feat,label,desc) in enumerate([('stroke_width','Relative stroke width','Ink area / skeleton length · orange overlays show skeletons'),('shape_raw','Raw shape','Normalized component patches used for raw HOG'),('shape_stroke_normalized','Stroke-normalized shape','Skeletons redrawn at fixed width, then described by HOG')]):
 top=.871-r*.271
 f.text(.08,top,f'{chr(65+r)}  {label}',size=17,weight='bold');f.text(.08,top-.017,desc,size=10,color=M)
 for c,x,title in [(1,.08,'Start · Column 1'),(29,.30,'Middle · Column 29'),(50,.52,'Late · Column 50')]:
  f.text(x+.075,top-.037,title,ha='center',size=11,weight='bold')
  p,th,width=D[c]
  for j,rec in enumerate(sel[sel.column==c].itertuples()):
   i=rec.component_index;ax=f.add_axes([x+j*.054,top-.108,.050,.049]);ax.imshow(th[i] if r==2 else p[i],cmap='gray_r',vmin=0,vmax=255,interpolation='nearest');ax.axis('off')
   if r==0:
    sk=skeletonize(p[i]>127);rgba=np.zeros((*sk.shape,4));rgba[sk]=[.8,.3,.1,1];ax.imshow(rgba,interpolation='nearest');ax.set_title(f'{width[i]:.2f}',size=10,color=T,pad=1)
   ax.text(.5,-.13,f'#{i}',ha='center',transform=ax.transAxes,size=7,color=M)
 ax=f.add_axes([.08,top-.220,.60,.098]);ax.axvspan(24.5,30.5,color='#fbefe2')
 for src,col,name in [('wikimedia_matched',T,'Wikimedia matched'),('zenodo_cleaned',OR,'Zenodo cleaned')]:
  key=src+('__stroke_width_rel' if r==0 else '__score_'+feat);v=w[key].reindex(range(1,55));ax.plot(v.index,v,color=col,lw=1.5,label=name)
 for c in [1,29,50]:ax.axvline(c,color=M,ls=':',lw=.8,alpha=.65)
 ax.set(xlim=(.5,54.5),xticks=[1,10,20,25,30,40,50,54],ylabel='Relative width' if r==0 else 'Held-out score');ax.tick_params(labelsize=9);ax.grid(alpha=.12)
 if r==0:ax.legend(frameon=False,fontsize=9,ncol=2,loc='upper left')
 # Identical values and vertical limits in the regional enlargement.
 low,high=ax.get_ylim();ax.add_patch(Rectangle((24.5,low),6,high-low,fill=False,ec=OR,lw=.9))
 zoom=f.add_axes([.77,top-.220,.19,.098],facecolor='#fffaf4')
 for src,col in [('wikimedia_matched',T),('zenodo_cleaned',OR)]:
  key=src+('__stroke_width_rel' if r==0 else '__score_'+feat)
  zoom.plot(range(25,31),w.loc[25:30,key],color=col,marker='o',ms=3,lw=1.4)
 zoom.set(xlim=(24.5,30.5),ylim=(low,high),xticks=range(25,31));zoom.tick_params(labelsize=9)
 zoom.set_title('Columns 25–30 · enlarged',fontsize=11,pad=8)
 for sp in zoom.spines.values():sp.set_visible(True);sp.set_color(OR)
 for yy in [low,high]:f.add_artist(ConnectionPatch((30.5,yy),(24.5,yy),coordsA=ax.transData,coordsB=zoom.transData,color=OR,lw=.65,alpha=.5))
 # Column-level display: mixed means the estimated cut lies within that column.
 for left,width,limits in [(.08,.60,(.5,54.5)),(.77,.19,(24.5,30.5))]:
  b=f.add_axes([left,top-.248,width,.018])
  for row,src in [(1,'W'),(0,'Z')]:
   for c in range(1,55):
    if c in [16,46]:color='white'
    elif r==0:color='#aa93bc' if c==29 else '#acd2de' if c<29 else '#f1ae75'
    elif src=='W':color='#acd2de' if c<26 else '#f1ae75'
    else:color='#aa93bc' if c==29 else '#acd2de' if c<29 else '#f1ae75'
    b.add_patch(Rectangle((c-.5,row),1,1,fc=color,ec='white',lw=.2))
  b.set(xlim=limits,ylim=(0,2),xticks=[],yticks=[.5,1.5],yticklabels=['Z','W']);b.tick_params(length=0,labelsize=9)
  for sp in b.spines.values():sp.set_visible(False)
 if r==2:
  f.text(.38,top-.264,'Physical column · 1 → 54',ha='center',size=9)

 if r<2:f.add_artist(plt.Line2D([.08,.94],[top-.260,top-.260],transform=f.transFigure,color='#dce4e2',lw=1))
f.legend(handles=[Patch(facecolor='#acd2de',label='Part 1'),Patch(facecolor='#f1ae75',label='Part 2'),Patch(facecolor='#aa93bc',label='Mixed column'),Patch(facecolor='white',edgecolor='#bbb',label='Excluded column')],loc='lower center',bbox_to_anchor=(.52,.045),ncol=4,frameon=False,fontsize=10)
f.text(.08,.042,'W = Wikimedia matched; Z = Zenodo cleaned. Strips show single-split estimates, not writer identities or score-sign thresholds.',size=9,color=M)
f.text(.08,.027,'Same nine Wikimedia specimens across features: similarity-selected illustrations, not regional averages or verified type matches.',size=9,color=M)
f.text(.08,.012,'Curves retain archived column summaries. Insets repeat the same values and vertical limits; shading marks an inspection region.',size=9,color=M)
f.savefig(O/'unified_central_figure.png',dpi=170);plt.close(f)
