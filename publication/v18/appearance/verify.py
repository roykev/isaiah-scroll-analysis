import numpy as np,pandas as pd
from scipy.interpolate import CubicSpline
from pathlib import Path
p=Path('results')
r=pd.read_csv(p/'column_targets.csv').merge(pd.read_csv('data/p3_column_appearance_and_profiles.csv'),on='physical_column')
pr=pd.read_csv(p/'predictions.csv')
deltas=[]
for (f,fold),g in r.groupby(['feature','fold']):
 c=g.physical_column.to_numpy();lo,hi=map(int,fold.split('-'))
 train=(c<lo-1)|(c>hi+1);test=(c>=lo)&(c<=hi)
 y=g.target.to_numpy();w=g.weight.to_numpy()
 a=g[['background_mean','contrast','sharpness_proxy']].to_numpy()
 if f=='stroke_width':
  assert np.corrcoef(y,g.width)[0,1]>1-1e-12
 k=np.quantile(c[train],[0,1/3,2/3,1])
 cs=CubicSpline(k,np.eye(4),bc_type='natural')
 bound=np.clip(c,k[0],k[-1]);B=cs(bound)+(c-bound)[:,None]*cs(bound,1)
 S=np.eye(3)[g.composite_strip.to_numpy()-1][:,1:]
 tt=pr[(pr.feature==f)&(pr.fold==fold)].sort_values('physical_column')
 assert np.array_equal(c[test],tt.physical_column)
 for model,X in [('AS',np.c_[np.ones(52),S,a]),('AS_linear',np.c_[np.ones(52),S,a,c]),('AS_spline',np.c_[S,a,B]),('A',np.c_[np.ones(52),a]),('A_linear',np.c_[np.ones(52),a,c]),('A_spline',np.c_[a,B])]:
  Q,R=np.linalg.qr(X[train]*np.sqrt(w[train,None]))
  fit=X[test]@np.linalg.solve(R,Q.T@(np.sqrt(w[train])*y[train]))
  deltas.extend(abs(fit-tt[model].to_numpy()))
print('component-weighted predictions checked via QR and natural cardinal basis',len(deltas),'largest difference',max(deltas))
assert max(deltas)<1e-8
