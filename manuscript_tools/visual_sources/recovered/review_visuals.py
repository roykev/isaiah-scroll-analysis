"""Display-only revisions: archived images and measurements; no model fitting."""
exec(open('/workspace/scratch/1814579f301b/deliverables/illustrated_article/add_results_visuals.py').read().split('# Actual input exemplars')[0])
from matplotlib.patches import ConnectionPatch
# Figure 1: image and column coordinate only.
f=plt.figure(figsize=(16,8),facecolor='white')
a=f.add_axes([.07,.30,.87,.66]);a.imshow(Image.open(R/'aligned_inputs/isaiah_run_20261005T112916Z/input/Great_Isaiah_Scroll.jpg'));a.axis('off')
f.text(.07,.265,'Original composite · three strips, each read right to left',size=12,weight='bold')
strip(f,(.07,.10,.87,.09))
f.text(.07,.025,'Analytical coordinate: Column 1 → 54. Component images remain unmirrored; equal column widths are schematic.',size=10,color=M);save(f,1)
# Figure 1 source examples: explicit spatial guide arrows.
f=plt.figure(figsize=(16,10),facecolor='white');strip(f,(.07,.89,.87,.075));st=f.axes[0]
for k,c in enumerate([25,29,30]):
 x=.07+k*.30;mid=x+.13
 f.add_artist(ConnectionPatch((c,0),(mid,.775),coordsA=st.transData,coordsB=f.transFigure,color=OR,lw=1.4,arrowstyle='->',connectionstyle='arc3,rad=0.05'))
 f.text(mid,.745,f'COLUMN {c}',ha='center',weight='bold',size=14)
 for j,(path,name,col) in enumerate([(R/f'aligned_inputs/isaiah_run_20261005T112916Z/columns/col_{c:02}.png','Wikimedia',T),(R/f'zenodo_images/1QIsaa_col{c}_cleaned.pbm','Zenodo cleaned',OR)]):
  ax=f.add_axes([x+j*.145,.15,.13,.52]);ax.imshow(Image.open(path),cmap='gray');ax.axis('off');ax.set_title(name,size=10,color=col,pad=10)
f.text(.07,.04,'Arrows identify the same physical column in both representations. Display scales differ; images are not pixel-registered.\nWikimedia retains photographic background; Zenodo cleaned retains provider-processed binary component shapes.',size=10,color=M);save(f,3)
# Figure 4: all curves use the scroll's full-width physical-column coordinate.
prov=pd.read_csv(O/'component_example_provenance.csv');examples=[]
for c in [1,29,50]:
 row=prov[prov.column==c].iloc[2]
 patches,_,_=scroll_lines.extract_letters(str(R/f'aligned_inputs/isaiah_run_20261005T112916Z/columns/col_{c:02}.png'))
 patch=patches[int(row.component_index)];thin,width=scroll.thin_patches(np.array([patch]));examples.append((c,patch,thin[0],width[0]))
w=pd.read_csv(R/'evidence_map_inputs/isaiah_figures/data/per_column_side_by_side.csv').set_index('physical_column')
f=plt.figure(figsize=(16,14),facecolor='white');strip(f,(.09,.94,.85,.045))
for i,(feat,lab) in enumerate(zip(['stroke_width','shape_raw','shape_stroke_normalized'],['Relative stroke width','Raw shape','Stroke-normalized shape'])):
 y=.65-i*.275;f.text(.09,y+.235,lab,size=15,weight='bold')
 ax=f.add_axes([.09,y,.85,.15]);ax.axvspan(24.5,30.5,color='#fbf0e4')
 for src,col,name in [('wikimedia_matched',T,'Wikimedia matched'),('zenodo_cleaned',OR,'Zenodo cleaned')]:
  key=src+('__stroke_width_rel' if i==0 else '__score_'+feat);v=w[key].reindex(range(1,55));ax.plot(v.index,v,c=col,lw=1.7,marker='o',ms=2.4,label=name)
 ax.set(xlim=(.5,54.5),xticks=[1,5,10,15,20,25,30,35,40,45,50,54],ylabel='Relative width' if i==0 else 'Held-out score');ax.grid(alpha=.13)
 if i==0:ax.legend(frameon=False,fontsize=9,ncol=2,loc='lower right')
 if i==2:ax.set_xlabel('Physical column · 1 → 54')
 for c,patch,thin,width in examples:
  xx=.09+.85*(c-.5)/54;center=max(.12,min(.91,xx));ay=y+.17
  a=f.add_axes([center-.026,ay,.052,.058]);a.imshow(thin if i==2 else patch,cmap='gray_r',vmin=0,vmax=255,interpolation='nearest');a.axis('off')
  a.text(1.05,.55,f'C{c}'+(f'\nw={width:.2f}' if i==0 else ''),transform=a.transAxes,fontsize=8,va='center')
  f.add_artist(ConnectionPatch((center,ay),(c,1),coordsA=f.transFigure,coordsB=ax.get_xaxis_transform(),color=M,lw=.8,arrowstyle='->'))
f.text(.09,.025,'Three Wikimedia input specimens at C1, C29 and C50; each is reused across representation rows. Arrows indicate source location.\nSpecimens illustrate measurement operations, not regional prevalence or matched alphabet classes. Curves summarize all retained components.',size=10,color=M);save(f,12)
# Figure 4B: change terminology only; preserve all numerical labels and pixel arrays.
im=Image.open(R/'ppt_inspect/image6.png')
f=plt.figure(figsize=(16,7.1),facecolor='white');a=f.add_axes([.01,.015,.98,.90]);a.imshow(im.crop((0,55,im.width,im.height)));a.axis('off')
f.text(.5,.955,'Component-shape averages and differences across two scroll regions',ha='center',size=16,weight='bold')
f.text(.5,.915,'Difference display: red = more ink in Columns 28–54; blue = less',ha='center',size=10,color=M);save(f,9)
