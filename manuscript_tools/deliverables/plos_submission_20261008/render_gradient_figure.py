from pathlib import Path
import pandas as pd,matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from PIL import Image
P=Path(__file__).resolve().parent
frames={n:pd.read_csv(P/'tables'/n) for n in ['trend_curves.csv','pc_column_context.csv']}
d=frames['trend_curves.csv'];ctx=frames['pc_column_context.csv']
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':11,'axes.spines.top':False,'axes.spines.right':False,'svg.fonttype':'none'})
fig,axes=plt.subplots(2,2,figsize=(12.6,7.6),sharex=True)
for i,(source,label) in enumerate([('wikimedia_matched','Wikimedia photograph'),('zenodo_cleaned','Zenodo cleaned')]):
 for j,(fam,title) in enumerate([('shape_raw','Raw shape'),('shape_stroke_normalized','Stroke-normalized shape')]):
  ax=axes[j,i];g=d[(d.source==source)&(d.family==fam)&(d.window==10)].sort_values('position');pc=int(g.axis.iloc[0][2:]);c=ctx[(ctx.source==source)&(ctx.family==fam)&(ctx.window==10)&(ctx.pc==pc)].iloc[0]
  ax.scatter(g.position,g.score,c=g.physical_column,cmap='viridis',vmin=1,vmax=54,s=13,alpha=.6,edgecolors='none',zorder=2)
  means=g.groupby('physical_column').score.mean();ax.scatter(means.index+.5,means,s=22,facecolors='white',edgecolors='#233c43',linewidth=.8,zorder=4)
  for _,sg in g.groupby((g.physical_column.diff().fillna(0)>1).cumsum()):ax.plot(sg.position,sg.lowess_0_3,color='#143b43',lw=2.3,zorder=3)
  for col in [16,46]:ax.axvspan(col,col+1,color='#e6e8e9',zorder=0)
  ax.axhline(0,color='#cccccc',lw=.6);ax.grid(axis='y',alpha=.15);ax.set_xlim(1,55);ax.set_xticks([1,10,20,30,40,54]);ax.set_ylabel(f'{title}\nPC{pc} score');ax.set_title(f'{label}  ·  PC{pc}',loc='left',fontsize=12,weight='bold');ax.text(.98,.04,f'Descriptive Spearman ρ = {c.spearman_with_column:.2f}',transform=ax.transAxes,ha='right',fontsize=9,color='#526168')
  if j==1:ax.set_xlabel('Physical column (1–54)')
fig.legend(handles=[Line2D([],[],marker='o',ls='',color='#458881',markersize=5,label='Multi-line unit'),Line2D([],[],marker='o',ls='',markerfacecolor='white',color='#233c43',markersize=5,label='Column mean'),Line2D([],[],color='#143b43',lw=2.3,label='Descriptive LOWESS')],loc='lower center',ncol=3,frameon=False,bbox_to_anchor=(.5,.015))
fig.subplots_adjust(left=.1,right=.98,top=.94,bottom=.14,hspace=.3,wspace=.28)
for ext in ['png','svg']:fig.savefig(P/f'figures/Fig4.{ext}',dpi=300)
plt.close(fig);Image.open(P/'figures/Fig4.png').convert('RGB').save(P/'figures/Fig4.tif',compression='tiff_lzw',dpi=(300,300))
