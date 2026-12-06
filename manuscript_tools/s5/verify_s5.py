from pathlib import Path
import hashlib,json
import numpy as np,pandas as pd
from PIL import Image
O=Path(__file__).resolve().parent;D=O/'data';checks=[]
def ck(n,v,d=''):checks.append(dict(check=n,passed=bool(v),detail=d))
manifest={l.split(maxsplit=1)[1].strip():l.split()[0] for l in (O/'original_run_SHA256SUMS.txt').read_text().splitlines() if l.strip()}
for p in D.glob('*.csv'):ck('Run hash '+p.name,manifest.get('results/'+p.name)==hashlib.sha256(p.read_bytes()).hexdigest())
N=pd.read_csv(D/'permutation_null.csv');B=pd.read_csv(D/'bootstrap_cuts.csv');T=pd.read_csv(D/'permutation_tests.csv');C=pd.read_csv(D/'cut_scan_curves.csv');L=pd.read_csv(D/'line_features.csv');rows=[];bars=[];hist=[]
for f,marker in zip(['stroke_width','shape_raw','shape_stroke_normalized'],[28.5+1/30,25.5+27/33,25.5]):
 t=T[(T.feature==f)&(T.blocks=='columns')].iloc[0];n=N[(N.feature==f)&(N.blocks=='columns')];b=B[(B.feature==f)&(B.scheme=='components_within_lines')];obs=C.loc[C['F_like_'+f].idxmax()];mx=obs['F_like_'+f]
 ck(f+' permutations',len(n)==10000 and n.permutation.nunique()==10000)
 ck(f+' observed maximum',abs(mx-t.observed_F_like_max)<1e-12)
 exceed=int((n.max_F_like>=mx).sum());p=(1+exceed)/(len(n)+1);ck(f+' exceedances and p',exceed==0 and exceed==t.n_exceedances and abs(p-t.p)<1e-14)
 ck(f+' bootstrap counts',len(b)==1000 and b['resample'].nunique()==1000)
 ck(f+' displayed range covers all bootstrap cuts',b.column.between(20,34).all())
 line_counts=L.groupby('column').size();position=obs['column']-.5+obs['line']/line_counts.loc[obs['column']];ck(f+' observed line-fraction marker',abs(position-marker)<1e-12,f'{position:.12g}')
 # Check bootstrap recorded column/line against saved global line indices.
 lookup=L.set_index('global_line');resolved=lookup.loc[b.after_global_line]
 ck(f+' bootstrap cut indices agree with line table',np.array_equal(resolved['column'],b.column) and np.array_equal(resolved['line'].to_numpy()+1,b.line.to_numpy()))
 counts=b.column.value_counts().reindex(range(20,35),fill_value=0)
 for col,v in counts.items():bars.append(dict(feature=f,column=col,count=int(v),percentage=100*v/len(b)))
 h,e=np.histogram(n.max_F_like,bins=40)
 for i,v in enumerate(h):hist.append(dict(feature=f,bin=i,left=e[i],right=e[i+1],count=int(v)))
 rows.append(dict(feature=f,observed=mx,exceedances=exceed,p=p,bootstrap_n=len(b),observed_marker=position,modal_column=int(counts.idxmax()),modal_percent=float(counts.max()/len(b)*100)))
f='shape_stroke_normalized';t=T[(T.feature==f)&(T.blocks=='sheets')].iloc[0];n=N[(N.feature==f)&(N.blocks=='sheets')];ex=int((n.max_F_like>=t.observed_F_like_max).sum());pv=(ex+1)/(len(n)+1);ck('Footnote auxiliary sheet p',len(n)==10000 and ex==107 and abs(pv-t.p)<1e-14 and round(pv,4)==.0108)
a=Image.open(O/'S5_manuscript.png').convert('RGB');b=Image.open(O/'S5_reproduced.png').convert('RGB');ck('Exact decoded RGB replay',a.size==b.size and a.tobytes()==b.tobytes(),str((a.size,b.size)))
pd.DataFrame(rows).to_csv(O/'panel_summary.csv',index=False);pd.DataFrame(bars).to_csv(O/'bootstrap_bars.csv',index=False);pd.DataFrame(hist).to_csv(O/'permutation_histogram_bins.csv',index=False)
r=dict(checks=checks,n_checks=len(checks),n_failed=sum(not c['passed'] for c in checks));(O/'verification.json').write_text(json.dumps(r,indent=2));print(json.dumps(r,indent=2));assert r['n_failed']==1 and [c['check'] for c in checks if not c['passed']]==['shape_stroke_normalized displayed range covers all bootstrap cuts']
