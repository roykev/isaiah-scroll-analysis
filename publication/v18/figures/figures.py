from pathlib import Path
import numpy as np,pandas as pd,matplotlib as mpl
mpl.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from PIL import Image
from skimage.morphology import skeletonize
import sys,fitz,os
os.chdir(Path(__file__).resolve().parent)
sys.path.insert(0,'code')
from scroll_lines import extract_letters
from scroll import thin_patches
Path('submission').mkdir(exist_ok=True);Path('preview').mkdir(exist_ok=True)
navy='#143746';teal='#006f75';orange='#b44811';gray='#455e6b';pale='#eaf3f3';purple='#6e4b8c'
mpl.rcParams.update({'pdf.use14corefonts':True,'font.family':'serif','font.serif':['Times'],'font.size':9,'axes.unicode_minus':False,'axes.spines.top':False,'axes.spines.right':False,'axes.linewidth':.55,'text.color':navy,'xtick.color':navy,'ytick.color':navy,'axes.labelcolor':navy,'axes.edgecolor':gray,'xtick.major.size':2,'ytick.major.size':2,'xtick.major.pad':2,'ytick.major.pad':2})
W=539
def begin(h):
 global H,f,a
 H=h;f=plt.figure(figsize=(W/72,H/72),dpi=120);a=f.add_axes([0,0,1,1],xlim=(0,W),ylim=(h,0));a.axis('off')
def ax(x,y,w,h):return f.add_axes([x/W,1-(y+h)/H,w/W,h/H])
def text(x,y,s,z=9,b=False,c=navy,ha='left'):
 assert 8<=z<=12
 a.text(x,y,s,ha=ha,va='center',color=c,fontsize=z,weight='bold' if b else 'normal',linespacing=1.15)
def mid(x,y,s,z=9,b=False,c=navy):text(x,y,s,z,b,c,'center')
def box(x,y,w,h,c):a.add_patch(patches.Rectangle((x,y),w,h,fc=c,ec='none'))
def head(y,k,s,c=teal):
 box(3,y,533,18,pale);box(3,y,21,18,c);mid(13.5,y+9,k,11,True,'white');text(31,y+9,s,11,True)
def arrow(x,y,u,v,c=orange):
 assert x==u or y==v
 a.annotate('',xy=(u,v),xytext=(x,y),arrowprops=dict(arrowstyle='-|>',mutation_scale=10,color=c,lw=1.35,shrinkA=0,shrinkB=0))
def pic(im,x,y,w,h):
 g=ax(x,y,w,h);g.imshow(im,cmap='gray',vmin=0,vmax=255,interpolation='nearest' if im.ndim==2 else 'antialiased');g.axis('off')
def finish(n):
 dest=f'preview/Fig{n}.pdf';f.savefig(dest,dpi=300);plt.close(f)
 doc=fitz.open(dest);pg=doc[0]
 fonts={k[3] for k in pg.get_fonts()};assert all(k.startswith('Times') for k in fonts),fonts
 pix=pg.get_pixmap(dpi=300);assert pix.width<=2250 and pix.height<=2625
 im=Image.frombytes('RGB',(pix.width,pix.height),pix.samples)
 im.save(f'submission/Fig{n}.tif',compression='tiff_lzw',dpi=(300,300))
 pg.get_pixmap(matrix=fitz.Matrix(1.35,1.35)).save(f'preview/{n}.png')
 print(n,fonts,pix.width,pix.height,flush=True)
def col(i):return np.asarray(Image.open(f'cols/col_{i:02}.png'))
def strip(x,y,w,h,ticks=True):
 g=ax(x,y,w,h)
 for j in range(54):g.imshow(col(j+1),extent=[j,j+1,0,1],aspect='auto',interpolation='antialiased')
 g.set(xlim=(0,54),ylim=(0,1));g.axis('off')
 if ticks:
  for i in [1,5,10,15,20,25,30,35,40,45,50,54]:mid(x+w*(i-.5)/54,y+h+6,str(i),8)
sel=pd.read_csv('data/regional_example_selection.csv')
def examples():
 D={}
 for i in (1,29,50):
  p,m,_=extract_letters('cols/col_%02d.png'%i);idx=sel[sel.column==i].component_index.values
  assert np.array_equal(m.iloc[idx][['x','y','w','h']].values,sel[sel.column==i][['x','y','w','h']].values)
  th,w=thin_patches(p);assert np.allclose(w[idx],sel[sel.column==i].relative_width)
  for j in idx:
   img=np.repeat((255-p[j])[:,:,None],3,axis=2);img[skeletonize(p[j]>127)]=[235,95,20];D[i,j]=(img,255-p[j],255-th[j],w[j])
 return D
units=255-np.load('units.npy');ov=np.asarray(Image.open('overlay.png'));sources=['wikimedia_matched','zenodo_cleaned'];names=['Wikimedia matched','Zenodo cleaned'];features=['stroke_width','shape_raw','shape_stroke_normalized'];labels=['Relative stroke width','Raw shape','Stroke-normalized shape']
v=pd.read_csv('data/per_column_side_by_side.csv').set_index('physical_column').reindex(range(1,55))
def curve(j,r):return v[sources[j]+('__stroke_width_rel' if not r else '__score_'+features[r])]
def fig2():
 begin(626);head(2,'A','Wikimedia photograph and derived ink masks')
 strip(12,26,515,26)
 for j,i in enumerate((25,29,30)):
  x=93+176*j;mid(x,75,f'Column {i}',10,True);arrow(x,83,x,96)
  for k,im in enumerate([col(i),np.asarray(Image.open('mask%d.png'%i))]):
   xc=x-44+88*k;mid(xc,105,['Photograph','Ink mask'][k],9,True,[teal,orange][k]);pic(im,xc-35,114,70,128)
  arrow(x-8,178,x+8,178)
 head(251,'B','From Column 29 to detected lines and components')
 mid(74,283,'Column 29',10,True);mid(217,283,'Detected lines',10,True);mid(408,283,'Line paths and component boxes',10,True)
 pic(col(29),35,296,78,158);pic(ov,178,296,78,158);pic(ov[420:656,56:508],289,311,238,128)
 arrow(118,375,171,375);arrow(259,375,285,375)
 head(461,'C','Components at known positions')
 for j,i in enumerate([1,10,20,29,40,50]):
  x=49+88*j;mid(x,491,f'Column {i}',9,True);arrow(x,499,x,509)
  for k in range(5):pic(units[j,k],x-10.5,512+k*22.5,21,21)
 finish(2)
def fig3():
 begin(610);c=pd.read_csv('data/columns.csv');m=pd.read_csv('data/similarity_matrix.csv').iloc[:,:54].values
 assert np.allclose(m,m.T) and np.allclose(m.diagonal(),1)
 x=48;w=423;strip(x,3,w,24)
 text(x,51,'A   Column-profile correlation',11,True);g=ax(x,62,w,w*.87);im=g.imshow(m,cmap='RdBu_r',vmin=-.6,vmax=.6,extent=(.5,54.5,54.5,.5),aspect='auto',interpolation='nearest')
 ticks=[1,5,10,15,20,25,30,35,40,45,50,54];g.set(xticks=ticks,yticks=ticks,ylabel='Column')
 bar=f.colorbar(im,cax=ax(483,62,10,w*.87),extend='max');bar.set_label('Pearson correlation')
 text(x,459,'B   First principal component by column',11,True)
 g=ax(x,474,w,103);g.bar(c.column,c.pc1,color=np.where(c.frequency_group==1,teal,orange),width=.84);g.axhline(0,color=gray,lw=.6);g.set(xlim=(.5,54.5),xticks=ticks,xlabel='Physical column',ylabel='PC1 score')
 for j in [0,1]:
  box(482,494+j*36,10,8,[teal,orange][j]);text(496,498+j*36,'Group '+str(j+1),8)
 finish(3)
def fig4():
 begin(398);q=pd.read_csv('data/trend_curves.csv').query('window==10')
 for j in range(2):
  x=39+267*j;mid(x+108,12,names[j],12,True)
  for r in range(2):
   z=q[(q.source==sources[j])&(q.family==features[r+1])];y=47+172*r
   text(x,y-14,('ABCD'[2*r+j])+'   '+labels[r+1]+'  ('+z.axis.iloc[0].upper()+')',10,True)
   g=ax(x,y,216,128)
   for i in [16,46]:g.axvspan(i,i+1,color='#e7ebed')
   g.axhline(0,c=gray,lw=.5,ls=':');g.scatter(z.position,z.score,color=teal,s=6,alpha=.55,lw=0)
   means=z.groupby('physical_column').score.mean()
   g.scatter(means.index+.5,means,s=13,fc='white',ec=navy,lw=.6)
   g.plot(z.position,z.lowess_0_3,c=orange,lw=1.4)
   g.set(xlim=(.9,55),xticks=[1,10,20,30,40,50,54],ylim=(-.20,.17) if not r else (-.12,.12),ylabel='Score')
   if r:g.set_xlabel('Physical column')
 mid(270,386,'Teal points: ten-line units      Open circles: column means      Orange curve: LOWESS',9)
 finish(4)
def fig6():
 begin(458);summary=pd.read_csv('data/fig6_data.csv');q=pd.read_csv('data/figure_fold_data.csv')
 for j in range(2):
  x=40+j*266;mid(x+90,12,names[j],12,True)
  for r in range(3):
   y=48+124*r
   text(x-35,y-17,'ABCDEF'[r*2+j]+'   '+labels[r],10,True);mid(x+172,y-17,'Gain',8,True);mid(x+201,y-17,'Folds',8,True)
   g=ax(x,y,152,88);g.axvspan(.25,1,color=pale);g.axvline(1,c=gray,ls='--',lw=.7)
   for k,model in enumerate(['step','linear','smooth']):
    z=q[(q.source==sources[j])&(q.feature==features[r])&(q.model==model)]
    assert len(z)==6
    co=[teal,orange,purple][k];g.scatter(z.ratio,2-k+np.linspace(-.17,.17,6),c=co,s=10,alpha=.56,lw=0)
    rec=summary[(summary.source==sources[j])&(summary.feature==features[r])&(summary.model==model)].iloc[0];R=rec.pooled_R;assert all(np.isclose(rr.ratio,rec['ratio_'+rr.fold]) for rr in z.itertuples())
    g.scatter(R,2-k,c=co,s=30,marker='D',edgecolor=navy,lw=.6)
    mid(x+172,y+14.66+k*29.33,f'{100*(1-R):.1f}%',9,True,co);mid(x+201,y+14.66+k*29.33,f'{sum(z.ratio<1)}/6',9,False,co)
   g.set(xlim=(.25,2.8),ylim=(-.5,2.5),xticks=[.5,1,1.5,2,2.5],yticks=[2,1,0],yticklabels=['Step','Linear','Spline'])
 mid(270,415,'Held-out loss / constant-model loss   (lower is better)',10,True)
 mid(270,439,'Circles show the six spatial folds. Diamonds show pooled ratios weighted by component count.',9)
 finish(6)
def fig5(D):
 begin(628);strip(34,2,473,24)
 for j in range(2):
  x=25+j*146;box(x,46,17,2,[teal,orange][j]);text(x+22,47,names[j],9,True)
 mid(465,47,'Detail of Columns 25–30',9,True)
 for r in range(3):
  y=59+r*181;head(y,'ABC'[r],labels[r])
  for k,c in enumerate([1,29,50]):
   x=5+k*178;text(x+3,y+43,'Col. '+str(c),9,True)
   for j,i in enumerate(sel[sel.column==c].component_index):
    xc=x+49+j*45
    pic(D[c,i][r],xc-12,y+28,24,24)
    if r==0:mid(xc,y+24,f'{D[c,i][3]:.2f}',8,True,teal)
    mid(xc,y+58,'#'+str(i),8,False,gray)
  for x,w,low,high in [(34,332,1,54),(398,130,25,30)]:
   g=ax(x,y+71,w,64);detail=low==25
   if not detail:g.axvspan(24.5,30.5,color='#fae9d7')
   for c in [1,29,50]:
    if low<=c<=high:g.axvline(c,color=gray,lw=.7,ls=':')
   for j in range(2):
    z=curve(j,r).loc[low:high];assert not detail or len(z)==6
    g.plot(z.index,z,color=[teal,orange][j],lw=1.05,marker='o' if detail else None,ms=3)
   g.set(xlim=(low-.5,high+.5),ylim=(4.35,6.38) if r==0 else (-3,3),xticks=range(25,31) if detail else [1,10,20,25,30,40,50,54],yticks=[4.5,5,5.5,6] if r==0 else [-2,0,2])
   g.tick_params(labelsize=8);g.grid(axis='y',lw=.3,alpha=.4)
   if not detail:g.set_ylabel('Width' if r==0 else 'Score',fontsize=8)
   else:g.set_facecolor('#fffbf7')
   for j in range(2):
    yy=y+150+j*11;mid(x-7,yy+5,'WZ'[j],8,True)
    for c in range(low,high+1):
     clr='#eff1f3' if c in [16,46] else '#a5cee0' if c<(26 if r and not j else 29) else '#ad91c6' if c==29 and (j or r==0) else '#efa76b'
     step=w/(high-low+1);box(x+(c-low)*step,yy,step-.28,10,clr)
 for i,(s,c) in enumerate(zip(['Earlier part','Later part','Mixed column','Excluded column'],['#a5cee0','#efa76b','#ad91c6','#eff1f3'])):
  box(57+115*i,609,13,10,c);text(75+115*i,614,s,9)
 finish(5)
def fig1(D):
 begin(484);head(3,'A','From public imagery to measurement units')
 for j,name in enumerate(['Wikimedia photograph','Column 29','Detected lines','Component patches']):
  x=68+134*j;mid(x,37,name,10,True)
 # Center each visible shaft and head in the whitespace between images.
 # The arrow tip ends 1.50935 pt short of the requested endpoint.
 for center in (148.94,269,390.06):
  left=center-8.245327
  arrow(left,111.5,left+18,111.5,teal)
 pic(np.asarray(Image.open('source.jpg')),10,78.4,115,39);strip(11,133.4,113,10,False)
 mid(68,158,'54 columns in order',8.5)
 pic(col(29),166,50,72,123);pic(ov,300,50,72,123)
 pic(ov[420:656,56:508],415,61,109,57)
 for k in range(4):pic(units[3,k],418+k*26,134,20,20)
 head(185,'B','From measurements to spatial profiles',purple)
 for r in range(3):
  yy=221+r*34
  for j,i in enumerate(sel[sel.column==29].component_index):pic(D[29,i][r],10+27*j,yy-11,22,22)
  text(98,yy,labels[r],9.5,True)
 arrow(220,255,244,255,purple)
 g=ax(265,224,257,69)
 for j in range(2):g.plot(curve(j,1).index,curve(j,1),lw=1.05,color=[teal,orange][j])
 g.set(xlim=(.5,54.5),xticks=[1,10,20,30,40,50,54],yticks=[-2,0,2])
 mid(394,214,'Raw shape by column',9,True)
 mid(332,317,'Wikimedia matched',9,True,teal);mid(453,317,'Zenodo cleaned',9,True,orange)
 head(333,'C','From profiles to statistical assessment',orange)
 for j,(l,r) in enumerate([('Spatial summaries','Compare column and\nline profiles'),('Spatial holdouts','Predict in six\nheld-out regions'),('Source agreement','Compare matched\ncolumns'),('Sensitivity','Vary processing and\nmodel settings')]):
  x=69+j*133;mid(x,366,l,10,True);mid(x,461,r,9)
  g=ax(x-50,381,100,55)
  if j==0:g.imshow(pd.read_csv('data/similarity_matrix.csv').iloc[:,:54],cmap='RdBu_r',vmin=-.6,vmax=.6,aspect='auto',interpolation='nearest')
  if j==1:
   q=pd.read_csv('data/figure_fold_data.csv').query('source=="wikimedia_matched" and feature=="stroke_width"')
   for k,model in enumerate(['step','linear','smooth']):
    g.scatter(q[q.model==model].ratio,np.full(6,2-k),s=11,c=[teal,orange,purple][k])
   g.axvline(1,color=gray,ls=':',lw=.8);g.set_ylim(-.5,2.5)
  if j==2:
   for k in range(2):g.plot(range(25,31),curve(k,0).loc[25:30],color=[teal,orange][k],marker='o',ms=2)
  if j==3:
   for k,s in enumerate(['Patch size','Dictionary size','Initialization']):
    box(x-55,382+k*19,110,16,pale);mid(x,390+k*19,s,8.5,True)
  g.axis('off')
 finish(1)
if __name__=='__main__':
 D=examples()
 for i in (sys.argv[1:] or list('123456')):
  globals()['fig'+i](*([D] if i in ['1','5'] else []))
