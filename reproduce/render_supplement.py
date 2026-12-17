"""Render S6–S11 from public frozen tables; no image extraction or model refitting.
Usage: python reproduce/render_supplement.py --output /path/to/new/output
"""
from pathlib import Path
import argparse,os,json,hashlib
import numpy as np,pandas as pd,matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import seaborn as sns
P=Path(__file__).resolve().parents[1]
a=argparse.ArgumentParser();a.add_argument('--output',type=Path,required=True);args=a.parse_args();O=args.output.resolve();O.mkdir(parents=True,exist_ok=True);(O/'figures').mkdir(exist_ok=True);(O/'tables').mkdir(exist_ok=True);os.chdir(O)
# S6: same consensus values and scale, fresh documented assembly.
fig,axs=plt.subplots(1,2,figsize=(12,5.8));checks=[]
for ax,name,title in zip(axs,['consensus_leave_one_shape_out.csv','consensus_random_half.csv'],['Leave-one-shape-out (80 runs)','Random half of shapes (500 runs)']):
 d=pd.read_csv(P/'outputs/column_level_output'/name,index_col='column');v=d.to_numpy();assert v.shape==(54,54) and np.allclose(v,v.T) and np.allclose(np.diag(v),1) and ((v>=0)&(v<=1)).all()
 hm=sns.heatmap(v,ax=ax,cmap='viridis',vmin=0,vmax=1,xticklabels=range(1,55),yticklabels=range(1,55));assert np.array_equal(hm.collections[0].get_array().reshape(54,54),v)
 ax.set_title(title,fontsize=11);ax.set_xlabel('Physical column');ax.set_ylabel('Physical column');ax.tick_params(labelsize=5)
 checks.append(dict(file=name,shape=[54,54],all_plotted_values_identical=True,sha256=hashlib.sha256((P/'outputs/column_level_output'/name).read_bytes()).hexdigest()))
fig.tight_layout();fig.savefig(O/'figures/S6_Fig.png',dpi=300);fig.savefig(O/'figures/S6_Fig.pdf');plt.close(fig)
# Reuse only the plotting block from the frozen unit-analysis script.
base=P/'runs/position_free_units_v002_20261009T061328Z';S=pd.read_csv(base/'tables/unit_scores.csv');C=pd.read_csv(base/'tables/pc_column_context.csv');D=['wikimedia_matched','zenodo_cleaned'];FAM=['shape_raw','shape_stroke_normalized'];WINDOWS=[1,5,10]
s=(base/'code/pf_units.py').read_text();plot=s[s.index('# figures:'):s.index("print(f'[{time.time()-T0:6.1f}s] figures'")];exec(compile(plot,str(base/'code/pf_units.py'),'exec'))
# Full-data smoothing only; strip unrelated manifest/archive actions.
s=(P/'runs/position_free_trend_v003_20261009T070505Z/code/pf_trend.py').read_text();s=s[:s.index('sha = lambda')];s=s.replace("P = '../position_free_units_v002_20261009T061328Z'",f"P = {str(base)!r}");exec(compile(s,'pf_trend_plot_and_smooth','exec'))
(O/'checks.json').write_text(json.dumps(checks,indent=2))
