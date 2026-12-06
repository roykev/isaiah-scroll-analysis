from pathlib import Path
import sys,json
import numpy as np,pandas as pd
from PIL import Image
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
import fitz
R=Path('/workspace/scratch/1814579f301b');O=R/'deliverables/illustrated_article';A=R/'deliverables/visual_series/assets'
sys.path.insert(0,str(R/'aligned_inputs/isaiah_run_20261005T112916Z/code'))
import scroll_lines,scroll
T='#137f88';OR='#cc7037';P='#8160a5';INK='#173743';M='#627782'
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':11,'text.color':INK,'axes.labelcolor':INK,'axes.spines.top':False,'axes.spines.right':False})
def save(f,n):
 p=O/f'extra_{n:02}.pdf';f.savefig(p);plt.close(f);d=fitz.open(p);b=d[0].get_pixmap(matrix=fitz.Matrix(1.6,1.6),alpha=False).tobytes('png');tmp=O/f'visual_{n:02}.tmp';tmp.write_bytes(b);tmp.replace(O/f'visual_{n:02}.png')
def strip(f,pos=(.07,.86,.87,.07)):
 a=f.add_axes(pos)
 for c in range(1,55):a.imshow(Image.open(A/f'thumb_{c:02}.png'),extent=(c-.48,c+.48,0,1),aspect='auto')
 a.set(xlim=(.5,54.5),ylim=(0,1),yticks=[],xticks=[1,5,10,15,20,25,30,35,40,45,50,54]);a.tick_params(labelsize=8)
# Actual input exemplars; no dictionary assignment invented.
f=plt.figure(figsize=(14,8),facecolor='white');f.text(.04,.95,'Component examples entering the unsupervised dictionary',fontsize=19,weight='bold');f.text(.04,.905,'30 illustrative input patches • six columns • no alphabet labels or asserted cluster membership',fontsize=11,color=M)
rows=[];selected=[]
for k,c in enumerate([1,10,20,29,40,50]):
 patches,meta,shape=scroll_lines.extract_letters(str(R/f'aligned_inputs/isaiah_run_20261005T112916Z/columns/col_{c:02}.png'))
 order=meta.sort_values(['y','x']).index.to_numpy();ix=order[np.linspace(0,len(order)-1,7,dtype=int)[1:6]]
 f.text(.06+k*.15,.85,f'Column {c}',weight='bold',fontsize=11)
 for j,idx in enumerate(ix):
  ax=f.add_axes([.05+k*.15,.66-j*.115,.105,.10]);ax.imshow(patches[idx],cmap='gray_r',vmin=0,vmax=255,interpolation='nearest');ax.axis('off');m=meta.loc[idx];rows.append(dict(column=c,component_index=int(idx),x=int(m.x),y=int(m.y),w=int(m.w),h=int(m.h),selection='five evenly spaced positions in y,x ordering'))
  if j==2 and k in [0,3,5]:selected.append((c,patches[idx]))
f.text(.04,.035,'Examples reconstructed with the archived extraction function. They are not the 30 fitted cluster centroids or one representative per type.',fontsize=10,color=M);save(f,10)
pd.DataFrame(rows).to_csv(O/'component_example_provenance.csv',index=False)
# baseline panels from uploaded PPT retain original outputs
f=plt.figure(figsize=(15,12),facecolor='white');strip(f,(.065,.89,.875,.06))
for pos,file,title in [([.055,.37,.40,.45],'image2.png','A  Column-profile correlation'),([.49,.43,.46,.34],'image3.png','B  Co-clustering stability: leave-one-type-out / subsampling'),([.06,.105,.88,.23],'image5.png','C  PC1 scores and original cluster assignments')]:
 ax=f.add_axes(pos);ax.imshow(Image.open(R/'ppt_inspect'/file));ax.axis('off');ax.set_title(title,loc='left',fontsize=12,weight='bold',pad=12)
f.text(.06,.035,'Original PPT baseline panels, retained as supplied. The baseline uses an 80-type frequency representation and an explicit two-group display.\nCo-clustering frequency is assignment stability, not held-out correlation. These panels are distinct from the 30-type line model.',fontsize=10,color=M);save(f,11)
# show threefeature illustrations plus measuredtrajectory (physicalwidth vs scores)
w=pd.read_csv(R/'evidence_map_inputs/isaiah_figures/data/per_column_side_by_side.csv').set_index('physical_column')
f=plt.figure(figsize=(15,11),facecolor='white');strip(f,(.07,.89,.87,.06))
labels=['Relative stroke width','Raw shape','Stroke-normalized shape'];feats=['stroke_width','shape_raw','shape_stroke_normalized']
patch=selected[1][1];thin,width=scroll.thin_patches(np.array([patch]))
for i,(feat,label) in enumerate(zip(feats,labels)):
 y=.655-i*.245
 ax=f.add_axes([.075,y,.13,.15]);ax.imshow(patch if i<2 else thin[0],cmap='gray_r',vmin=0,vmax=255,interpolation='nearest');ax.axis('off');ax.set_title(label,fontsize=11,weight='bold',loc='left')
 f.text(.075,y-.025,['Ink area / skeleton length','128-dimensional HOG','Skeleton redraw → HOG'][i],fontsize=9,color=M)
 ax=f.add_axes([.285,y-.01,.65,.17]);ax.axvspan(24.5,30.5,color='#fbf0e4')
 for src,col,lab in [('wikimedia_matched',T,'Wikimedia matched'),('zenodo_cleaned',OR,'Zenodo cleaned')]:
  key=src+('__stroke_width_rel' if i==0 else '__score_'+feat);v=w[key].reindex(range(1,55));ax.plot(v.index,v,c=col,lw=1.7,marker='o',ms=2.5,label=lab)
 ax.set(xlim=(.5,54.5),xticks=[1,10,20,25,30,40,50,54],ylabel='Relative width' if i==0 else 'Held-out shape score');ax.grid(alpha=.13)
 if i==0:ax.legend(frameon=False,ncol=2,fontsize=9)
 if i==2:ax.set_xlabel('Physical column · 1 → 54')
f.text(.07,.045,'Left: the same illustrative Column 29 component, before and after normalization; no alphabet identity assigned.\nRight: archived column summaries. Width is patch-relative; shape scores use model-specific axes. The feature scales are not interchangeable.',size=10,color=M);save(f,12)
# assignment strips current cuts + labels correct
f=plt.figure(figsize=(15,8),facecolor='white');strip(f,(.15,.87,.79,.065))
for i,(feat,label) in enumerate(zip(feats,labels)):
 ax=f.add_axes([.15,.63-i*.225,.79,.15]);wa=29+1/30-.5 if i==0 else 25.5;zb=29+([18,14,17][i])/30-.5
 for row,cut in [(1,wa),(0,zb)]:
  for c in range(1,55):
   missing=c in [16,46];mixed=(c-.5<cut<c+.5);color='white' if missing else ('#aa93bc' if mixed else ('#acd2de' if c+.5<=cut else '#f1ae75'))
   ax.add_patch(Rectangle((c-.5,row-.36),1,.72,fc=color,ec='#64757a',lw=.3,hatch='///' if missing else None))
  ax.plot([cut,cut],[row-.38,row+.38],c='#b94332',lw=2)
 ax.set(xlim=(.5,54.5),ylim=(-.5,1.5),yticks=[0,1],yticklabels=['Zenodo cleaned','Wikimedia matched'],xticks=[1,5,10,15,20,25,26,27,28,29,30,35,40,45,50,54]);ax.tick_params(labelsize=9);ax.set_title(label,loc='left',size=12,weight='bold')
 if i==2:ax.set_xlabel('Physical column · 1 → 54 left to right')
f.text(.08,.07,'Blue/orange: estimated parts. Purple: the cut intersects the column. Hatched: excluded from matched comparison.\nRed: source-specific cut position (line fraction within column). Columns 26–28 differ for shape; width differs within Column 29.',size=10,color=M);save(f,13)
print('Created four new visual panels and component provenance; no dictionary refit.')
# Figure 2: explicit spatial links, preserving unmirrored original orientation.
from matplotlib.patches import ConnectionPatch
f=plt.figure(figsize=(15,9),facecolor='white')
st=f.add_axes([.07,.83,.86,.085])
for c in range(1,55):st.imshow(Image.open(A/f'thumb_{c:02}.png'),extent=(c-.48,c+.48,0,1),aspect='auto')
st.set(xlim=(.5,54.5),ylim=(0,1),yticks=[],xticks=[1,5,10,15,20,25,29,35,40,45,50,54]);st.tick_params(labelsize=9);st.add_patch(Rectangle((28.5,0),1,1,fc='none',ec=OR,lw=2.5));st.set_title('A  Scroll position · Column 29 selected',loc='left',weight='bold',size=12)
ax1=f.add_axes([.07,.20,.18,.49]);ax1.imshow(Image.open(A/'column_29.png'));ax1.axis('off');ax1.set_title('B  Single-column enlargement',loc='left',size=11,weight='bold',y=-.085)
ax2=f.add_axes([.35,.20,.18,.49]);im=Image.open(A/'overlay_29.png');ax2.imshow(im);ax2.axis('off');ax2.set_title('C  Detected lines',loc='left',size=11,weight='bold');ax2.add_patch(Rectangle((0,80),min(564,im.width),210,fc='none',ec=OR,lw=1.5))
ax3=f.add_axes([.64,.34,.29,.28]);ax3.imshow(im.crop((0,80,min(564,im.width),290)));ax3.axis('off');ax3.set_title('D  Line paths and component boxes',loc='left',size=11,weight='bold')
for xyA,xyB,ca,cb in [((29,0),(.5,1),st.transData,ax1.transAxes),((1,.5),(0,.5),ax1.transAxes,ax2.transAxes),((min(564,im.width),185),(0,.5),ax2.transData,ax3.transAxes)]:
 f.add_artist(ConnectionPatch(xyA=xyA,xyB=xyB,coordsA=ca,coordsB=cb,arrowstyle='->',mutation_scale=16,lw=1.5,color=OR,shrinkA=5,shrinkB=5))
f.text(.64,.255,'Same column, progressively enlarged.\nHorizontal paths mark assigned lines;\nboxes mark letter-sized components.',size=12,color=M,linespacing=1.6)
f.text(.07,.08,'The analytical scroll axis increases 1 → 54 from left to right. Hebrew crops remain upright and unmirrored.\nEnlargement reveals the segmentation; no character identities or writer labels enter this step.',size=10,color=M)
save(f,14)
