from pathlib import Path
import numpy as np,pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import fitz
O=Path(__file__).resolve().parent;D=O/'data'
F=['stroke_width','shape_raw','shape_stroke_normalized'];L=['Relative stroke width','Raw shape','Stroke-normalized shape']
T='#137f88';OR='#cc7037';P='#8160a5';INK='#173743';M='#627782';CC=[T,OR,P]
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':11,'text.color':INK,'axes.labelcolor':INK,'axes.spines.top':False,'axes.spines.right':False})
def save(f,n):
 p=O/'S5_corrected_full_range.pdf';f.savefig(p);plt.close(f)
 with fitz.open(p) as d:d[0].get_pixmap(matrix=fitz.Matrix(1.6,1.6),alpha=False).save(O/'S5_corrected_full_range.png')
# Statistics: permutation maxima and actual observed statistic; conditional bootstrap positions and selected cut.
null=pd.read_csv(D/'permutation_null.csv');boot=pd.read_csv(D/'bootstrap_cuts.csv');tests=pd.read_csv(D/'permutation_tests.csv');cuts=[28.5+1/30,25.5+27/33,25.5]
f=plt.figure(figsize=(16,12),facecolor='white');f.text(.07,.955,'Statistical support and cut-location stability',size=22,weight='bold');f.text(.07,.915,'Full Wikimedia run · 10,000 column-block permutations and 1,000 conditional bootstrap resamples',size=11,color=M)
for i,(feat,lab,col,cut) in enumerate(zip(F,L,CC,cuts)):
 y=.66-i*.255;a=f.add_axes([.075,y,.42,.18]);z=null[(null.feature==feat)&(null.blocks=='columns')].max_F_like;t=tests[(tests.feature==feat)&(tests.blocks=='columns')].iloc[0]
 a.hist(z,bins=40,color=col,alpha=.65);a.axvline(t.observed_F_like_max,color='#b13d31',lw=2,label=f'Observed = {t.observed_F_like_max:.2f}');a.set(xlim=(0,t.observed_F_like_max*1.08),ylabel='Permutation maxima',xlabel='Maximum F-like statistic');a.set_title(lab,loc='left',weight='bold',size=12);a.legend(frameon=False,fontsize=9);a.text(.97,.64,'0 / 10,000 exceedances\np = 1/10,001',transform=a.transAxes,ha='right',size=9,color=M)
 a=f.add_axes([.58,y,.36,.18]);g=boot[(boot.feature==feat)&(boot.scheme=='components_within_lines')];counts=g.column.value_counts().reindex(range(1,55),fill_value=0);a.bar(counts.index,counts/len(g)*100,width=.75,color=col,alpha=.65);a.axvline(cut,color='#b13d31',lw=2,label='Observed cut (line fraction)');a.set(xlim=(.5,54.5),xticks=[1,10,20,30,40,54],ylabel='Bootstrap resamples (%)',xlabel='Column position');a.legend(frameon=False,fontsize=8)
 if feat=='shape_stroke_normalized':a.text(.03,.80,'Columns 8–9: 3/1,000 resamples (0.3%)',transform=a.transAxes,fontsize=8,color=M)
f.text(.075,.07,'Left: signal strength relative to the specified shuffled-order null. Right: localization variability, conditional on the fitted representation.\nBootstrap bars aggregate by column; the red marker uses the observed line fraction. This is not a bootstrap “significance” test.\nAuxiliary sheet grouping is more conservative for normalized shape (raw p ≈ 0.0108); its physical map remains unverified.',size=10,color=M);save(f,16)
