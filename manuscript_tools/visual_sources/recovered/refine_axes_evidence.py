exec(open('/workspace/scratch/1814579f301b/deliverables/illustrated_article/add_results_visuals.py').read().split('# Actual input exemplars')[0])
from matplotlib.patches import ConnectionPatch,FancyBboxPatch
D=R/'deliverables/visual_series/data';E=R/'evidence_map_inputs/isaiah_figures/data';F=['stroke_width','shape_raw','shape_stroke_normalized'];L=['Relative stroke width','Raw shape','Stroke-normalized shape'];CC=[T,OR,P]
# Component examples anchored to their actual positions on the scroll.
prov=pd.read_csv(O/'component_example_provenance.csv');f=plt.figure(figsize=(16,10),facecolor='white');strip(f,(.07,.84,.87,.07));st=f.axes[0]
for k,c in enumerate([1,10,20,29,40,50]):
 x=.075+k*.146;g=prov[prov.column==c];patches,meta,_=scroll_lines.extract_letters(str(R/f'aligned_inputs/isaiah_run_20261005T112916Z/columns/col_{c:02}.png'))
 f.text(x,.70,f'Column {c}',fontsize=12,weight='bold');f.add_artist(ConnectionPatch((c,0),(x+.05,.735),coordsA=st.transData,coordsB=f.transFigure,color=OR,lw=1.2,arrowstyle='->'))
 for j,row in enumerate(g.itertuples()):
  ax=f.add_axes([x,.54-j*.095,.10,.085]);ax.imshow(patches[int(row.component_index)],cmap='gray_r',vmin=0,vmax=255,interpolation='nearest');ax.axis('off')
f.text(.07,.035,'Actual source locations link the scroll strip to each group of five input components. No character identities or fitted type memberships are asserted.',size=10,color=M);save(f,10)
# Common x-axis: retain image data, realign raster plot areas, no numerical digitization.
f=plt.figure(figsize=(15,16),facecolor='white');strip(f,(.095,.91,.79,.045))
mat=Image.open(R/'ppt_inspect/image2.png');arr=np.array(mat.convert('RGB'))
# The original image is a 54x54 regular raster matrix; plot boundary from exported figure.
mcrop=mat.crop((94,55,1441,1406))
a=f.add_axes([.095,.46,.79,.40]);a.imshow(mcrop,extent=(.5,54.5,54.5,.5),aspect='auto');a.set(xticks=range(1,55),yticks=[1,10,20,30,40,54],ylabel='Physical column',xlabel='Physical column · 1 → 54');a.tick_params(axis='x',labelsize=6,rotation=90);a.set_title('A  Column-profile correlation · original PPT matrix',loc='left',weight='bold')
bar=f.add_axes([.91,.46,.03,.40]);bar.imshow(mat.crop((1525,55,1592,1406)),aspect='auto',extent=(0,1,-.6,.6));bar.set(xticks=[],yticks=[-.6,-.4,-.2,0,.2,.4,.6]);bar.yaxis.tick_right();bar.tick_params(labelsize=8)
im=Image.open(R/'ppt_inspect/image5.png');pix=np.array(im.convert('RGB'));mask=((pix[:,:,0]==31)&(pix[:,:,1]==119)&(pix[:,:,2]==180))|((pix[:,:,0]==255)&(pix[:,:,1]==127)&(pix[:,:,2]==14));xs=np.where(mask.sum(axis=0)>0)[0];groups=np.split(xs,np.where(np.diff(xs)>1)[0]+1);centers=np.array([g.mean() for g in groups]);assert len(centers)==54
step=np.median(np.diff(centers));lo=round(centers[0]-step/2);hi=round(centers[-1]+step/2)
a=f.add_axes([.095,.255,.79,.14]);a.imshow(im.crop((lo,54,hi,505)),extent=(.5,54.5,-6.5,8.1),aspect='auto');a.set(xticks=range(1,55),yticks=[-6,-4,-2,0,2,4,6,8],ylabel='PC1 score',xlabel='Physical column · 1 → 54');a.tick_params(axis='x',labelsize=6,rotation=90);a.set_title('B  PC1 and original cluster assignments · aligned column centers',loc='left',weight='bold')
ax=f.add_axes([.095,.055,.79,.15]);ax.imshow(Image.open(R/'ppt_inspect/image3.png'));ax.axis('off');ax.set_title('C  Co-clustering stability · original PPT perturbation panels',loc='left',size=11,weight='bold')
f.text(.095,.018,'Matrix and PC1 plot areas are spatially aligned from the supplied rasters; underlying numerical values are not reconstructed. Baseline: 80 types, explicit two-group display.',fontsize=8,color=M);save(f,11)
# Feature examples from early/middle/late; same exemplars for all representations.
w=pd.read_csv(E/'per_column_side_by_side.csv').set_index('physical_column');examples=[]
for c in [1,29,50]:
 g=prov[prov.column==c].iloc[2];patches,_,_=scroll_lines.extract_letters(str(R/f'aligned_inputs/isaiah_run_20261005T112916Z/columns/col_{c:02}.png'));patch=patches[int(g.component_index)];thin,width=scroll.thin_patches(np.array([patch]));examples.append((c,patch,thin[0],width[0]))
f=plt.figure(figsize=(16,12),facecolor='white');strip(f,(.07,.89,.87,.055))
for i,(feat,lab) in enumerate(zip(F,L)):
 y=.65-i*.25;f.text(.07,y+.135,lab,size=14,weight='bold')
 for j,(c,patch,thin,width) in enumerate(examples):
  ax=f.add_axes([.07+j*.09,y-.01,.077,.11]);ax.imshow(thin if i==2 else patch,cmap='gray_r',vmin=0,vmax=255,interpolation='nearest');ax.axis('off');ax.set_title(['Early · C1','Middle · C29','Late · C50'][j],size=8)
  if i==0:ax.text(.5,-.12,f'w = {width:.2f}',transform=ax.transAxes,ha='center',size=9)
 ax=f.add_axes([.41,y-.025,.53,.17]);ax.axvspan(24.5,30.5,color='#fbf0e4')
 for src,col,name in [('wikimedia_matched',T,'Wikimedia matched'),('zenodo_cleaned',OR,'Zenodo cleaned')]:
  key=src+('__stroke_width_rel' if i==0 else '__score_'+feat);v=w[key].reindex(range(1,55));ax.plot(v.index,v,c=col,lw=1.6,marker='o',ms=2,label=name)
 ax.set(xlim=(.5,54.5),xticks=[1,10,20,25,30,40,50,54],ylabel='Relative width' if i==0 else 'Held-out score');ax.grid(alpha=.13)
 if i==0:ax.legend(frameon=False,fontsize=8,ncol=2)
 if i==2:ax.set_xlabel('Physical column')
f.text(.07,.05,'Three traceable input examples, not matched alphabet characters or representative regional averages. The same patches are shown before/after normalization.\nWidth values on the left describe only those illustrative patches. Whole-column trajectories on the right come from archived analysis outputs.',fontsize=10,color=M);save(f,12)
# Statistics: permutation maxima and actual observed statistic; conditional bootstrap positions and selected cut.
null=pd.read_csv(D/'permutation_null.csv');boot=pd.read_csv(D/'bootstrap_cuts.csv');tests=pd.read_csv(R/'aligned_inputs/isaiah_run_20261005T112916Z/results/permutation_tests.csv');cuts=[28.5+1/30,25.5+27/33,25.5]
f=plt.figure(figsize=(16,12),facecolor='white');f.text(.07,.955,'Statistical support and cut-location stability',size=22,weight='bold');f.text(.07,.915,'Full Wikimedia run · 10,000 column-block permutations and 1,000 conditional bootstrap resamples',size=11,color=M)
for i,(feat,lab,col,cut) in enumerate(zip(F,L,CC,cuts)):
 y=.66-i*.255;a=f.add_axes([.075,y,.42,.18]);z=null[(null.feature==feat)&(null.blocks=='columns')].max_F_like;t=tests[(tests.feature==feat)&(tests.blocks=='columns')].iloc[0]
 a.hist(z,bins=40,color=col,alpha=.65);a.axvline(t.observed_F_like_max,color='#b13d31',lw=2,label=f'Observed = {t.observed_F_like_max:.2f}');a.set(xlim=(0,t.observed_F_like_max*1.08),ylabel='Permutation maxima',xlabel='Maximum F-like statistic');a.set_title(lab,loc='left',weight='bold',size=12);a.legend(frameon=False,fontsize=9);a.text(.97,.64,'0 / 10,000 exceedances\np = 1/10,001',transform=a.transAxes,ha='right',size=9,color=M)
 a=f.add_axes([.58,y,.36,.18]);g=boot[(boot.feature==feat)&(boot.scheme=='components_within_lines')];counts=g.column.value_counts().reindex(range(20,35),fill_value=0);a.bar(counts.index,counts/len(g)*100,width=.75,color=col,alpha=.65);a.axvline(cut,color='#b13d31',lw=2,label='Observed cut (line fraction)');a.set(xlim=(20,34),ylabel='Bootstrap resamples (%)',xlabel='Column position');a.legend(frameon=False,fontsize=8)
f.text(.075,.07,'Left: signal strength relative to the specified shuffled-order null. Right: localization variability, conditional on the fitted representation.\nBootstrap bars aggregate by column; the red marker uses the observed line fraction. This is not a bootstrap “significance” test.\nAuxiliary sheet grouping is more conservative for normalized shape (raw p ≈ 0.0108); its physical map remains unverified.',size=10,color=M);save(f,16)
# Source consensus: all3 scores + each2rowassignment strip+localinset.
f=plt.figure(figsize=(16,12),facecolor='white');strip(f,(.08,.90,.57,.055))
for i,(feat,lab) in enumerate(zip(F,L)):
 y=.65-i*.26;a=f.add_axes([.08,y,.57,.165]);a.axvspan(24.5,30.5,color='#fbf0e4')
 for src,col,name in [('wikimedia_matched',T,'Wikimedia'),('zenodo_cleaned',OR,'Zenodo cleaned')]:
  v=w[src+'__score_'+feat].reindex(range(1,55));a.plot(v.index,v,c=col,lw=1.5,label=name)
 a.axhline(0,c=M,lw=.4);a.set(xlim=(.5,54.5),xticks=[1,10,20,25,30,40,50,54],ylabel='Held-out score');a.set_title(lab,loc='left',size=12,weight='bold');a.grid(alpha=.12)
 if i==0:a.legend(frameon=False,ncol=2,fontsize=8)
 ins=f.add_axes([.72,y,.22,.165]);
 for src,col in [('wikimedia_matched',T),('zenodo_cleaned',OR)]:ins.plot(range(25,31),w.loc[25:30,src+'__score_'+feat],c=col,marker='o',ms=3,lw=1.4)
 ins.set(xticks=range(25,31));ins.axhline(0,c=M,lw=.4);ins.set_title('Columns 25–30 · same values',size=9);ins.tick_params(labelsize=8)
 f.add_artist(ConnectionPatch((30.5,0),(0,.5),coordsA=a.transData,coordsB=ins.transAxes,color='#b69b7c',lw=.8))
 b=f.add_axes([.08,y-.058,.57,.036])
 # Explicit source cut positions; strips depict scan-derived positional parts.
 wa=(28.5+1/30) if i==0 else 25.5;zb=28.5+[18,14,17][i]/30
 for row,cut in [(1,wa),(0,zb)]:
  for c in range(1,55):
   color='white' if c in [16,46] else ('#aa93bc' if c-.5<cut<c+.5 else ('#acd2de' if c+.5<=cut else '#f1ae75'));b.add_patch(Rectangle((c-.5,row),1,1,fc=color,ec='white',lw=.15))
 b.set(xlim=(.5,54.5),ylim=(0,2),yticks=[.5,1.5],yticklabels=['Z','W'],xticks=[]);b.tick_params(length=0,labelsize=8)
f.text(.08,.025,'Curves compare independently fitted axes; strips show source-specific positional parts (W = Wikimedia, Z = Zenodo).\nLocal insets repeat the same data. Agreement is broad; exact boundaries differ. Missing Columns 16 and 46 remain gaps.',size=10,color=M);save(f,17)
# Explicit second-source design: common downstream method, independently fitted models.
f=plt.figure(figsize=(15,7),facecolor='white');a=f.add_axes([.03,.08,.94,.85]);a.set(xlim=(0,1),ylim=(0,1));a.axis('off')
def bx(x,y,w,h,title,text,c):
 a.add_patch(FancyBboxPatch((x,y),w,h,boxstyle='round,pad=.01',fc='#eef5f3',ec='#c3d3d0'));a.text(x+.015,y+h-.055,title,size=13,weight='bold',color=c);a.text(x+.015,y+h-.105,text,size=10.5,va='top',linespacing=1.5)
for y,c,title,body,prep in [(.61,T,'Wikimedia · public JPEG','54-column primary run\n52-column matched sensitivity','Parchment / ink processing\nColumn extraction; component and line units'),(.20,OR,'Zenodo · record 4469996','52 cleaned binary columns\nColumns 16 and 46 unavailable','Provider BiNet + cleaning upstream\nOwn pitch adaptation; component and line units')]:
 bx(.015,y,.275,.27,title,body,c);bx(.345,y,.31,.27,'Source-specific preparation',prep,c);bx(.71,y,.27,.27,'Independent fitting','Own dictionary, PCA and cuts\nOwn resampling and held-out evaluation',c)
 for x1,x2 in [(.295,.34),(.66,.705)]:a.annotate('',xy=(x2,y+.135),xytext=(x1,y+.135),arrowprops=dict(arrowstyle='->',color=c,lw=1.5))
a.text(.05,.05,'Freeze source runs → match physical columns → compare trajectories, partitions and local discrepancies',size=13,weight='bold');f.text(.075,.025,'Same manuscript; independent photographic acquisition is unverified. Zenodo input is publicly accessible, previously processed imagery.',size=10,color=M);save(f,18)
