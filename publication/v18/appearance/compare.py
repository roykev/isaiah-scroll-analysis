from pathlib import Path
import pandas as pd,numpy as np
dest=Path('results')
ref=pd.read_csv(dest/'stage3_checks.csv')
print('validation',len(ref),ref.absolute_difference.max(),(ref.absolute_difference/ref.archived).max())
assert len(ref)==54 and np.allclose(ref.archived,ref.replayed,atol=1e-6,rtol=0)
a=pd.read_csv('data/p3_column_appearance_and_profiles.csv')
s=pd.read_csv('data/p3_composite_strips.csv')
assert len(a.merge(s,on=['physical_column','composite_strip']))==52
df=pd.read_csv(dest/'column_targets.csv').merge(a,on='physical_column',validate='many_to_one')
assert len(df)==52*6*3
pred=[];loss=[]
for (f,fold),g in df.groupby(['feature','fold'],sort=False):
 c=g.physical_column.to_numpy();tr=(g.role=='train').to_numpy();te=(g.role=='test').to_numpy()
 assert len(set(c))==52 and np.min(abs(c[te,None]-c[tr]))>=2
 w=g.weight.to_numpy();y=g.target.to_numpy()
 assert w.sum()==45657
 Z=g[['background_mean','contrast','sharpness_proxy']].to_numpy()
 Z=(Z-Z[tr].mean(0))/Z[tr].std(0,ddof=1)
 S=(g.composite_strip.to_numpy()[:,None]==[2,3]).astype(float)
 t=(c-27.)/54
 k=np.quantile(t[tr],[0,1/3,2/3,1])
 def d(i):return (np.maximum(t-k[i],0)**3-np.maximum(t-k[-1],0)**3)/(k[-1]-k[i])
 P=np.c_[t,d(0)-d(2),d(1)-d(2)]
 O=np.ones(len(y));X0=np.c_[O,Z];X2=np.c_[X0,S]
 cols=['constant','A','AS','AS_linear','AS_spline','linear','A_linear','A_spline','spline']
 group=pd.DataFrame(dict(feature=f,fold=fold,physical_column=c[te],components=w[te],observed=y[te]))
 for model,X in zip(cols,[O[:,None],X0,X2,np.c_[X2,t],np.c_[X2,P],np.c_[O,t],np.c_[X0,t],np.c_[X0,P],np.c_[O,P]]):
  sw=np.sqrt(w[tr]);b,_,rank,_=np.linalg.lstsq(X[tr]*sw[:,None],y[tr]*sw,rcond=None)
  assert rank==X.shape[1]
  yh=X[te]@b;group[model]=yh
  mse=np.average((y[te]-yh)**2,weights=w[te])
  loss.append([f,fold,model,len(yh),w[te].sum(),mse])
 pred.append(group)
pp=pd.concat(pred);assert len(pp.drop_duplicates(['feature','physical_column']))==156
pp.to_csv(dest/'predictions.csv',index=False)
loss=pd.DataFrame(loss,columns=['feature','fold','model','columns','components','mse'])
loss.to_csv(dest/'losses.csv',index=False)
summ=[]
for feature,g in loss.groupby('feature',sort=False):
 tab=g.pivot(index='fold',columns='model',values='mse').loc[g.fold.unique()];wt=g.drop_duplicates('fold').components.to_numpy()
 for top,bot in [('AS_linear','AS'),('AS_spline','AS'),('AS_linear','linear'),('A_linear','A'),('A_spline','A'),('A','constant'),('AS','constant'),('linear','constant'),('spline','constant')]:
  u=tab[top]/tab[bot];R=wt@tab[top]/(wt@tab[bot])
  h=pp[pp.feature==feature]
  assert np.isclose(R,np.sum(h.components*(h[top]-h.observed)**2)/np.sum(h.components*(h[bot]-h.observed)**2))
  delete=[(wt@tab[top]-wt[i]*tab[top].iloc[i])/(wt@tab[bot]-wt[i]*tab[bot].iloc[i]) for i in range(6)]
  summ.append([feature,top,bot,R,(u<1).sum(),min(delete),max(delete),*u])
out=pd.DataFrame(summ,columns=['feature','numerator','denominator','pooled','improved','omit_one_min','omit_one_max',*tab.index])
out.to_csv(dest/'summary.csv',index=False)
print(out[out.denominator!='constant'].round(3).to_string(index=False))
