import sys,os,json,hashlib
sys.path.insert(0,'code')
import numpy as np,pandas as pd,scroll_lines as base,p1_shape_prediction as p1,b4_model_comparison as b4
from pathlib import Path
for f in ['scroll.py','scroll_lines.py','b4_model_comparison.py','p1_shape_prediction.py']:
 assert hashlib.sha256(Path('code',f).read_bytes()).hexdigest()==json.load(open('data/stage3.json'))['code_sha256'][f]
l=pd.read_csv('data/line_features.csv');cols=l.physical_column.to_numpy()
t=cols+(l.line.to_numpy()-.5)/l.groupby('physical_column').line.transform('max').to_numpy()
r=pd.read_csv('data/s3_fold_losses.csv').query('source=="wikimedia_matched"')
letters,_,h1,h2,_=base.load_scroll_letters([],cache_path='cache.npz')
k=letters.column.isin(cols).to_numpy()
gl,tab=base.index_lines(letters[k]);u=gl>=0
assert np.array_equal(tab.column,cols) and np.array_equal(tab.line+1,l.line)
gl=gl[u];cnt=np.bincount(gl);w=letters.stroke_rel.to_numpy()[k][u];assert len(w)==45657 and np.array_equal(cnt,l.n_components)
delta=np.abs(np.bincount(gl,weights=w)/cnt-l.stroke_width_rel).max();print('lines',len(cnt),'components',len(w),'max width discrepancy',delta,flush=True);assert delta<1e-7
dest=Path('results');dest.mkdir(exist_ok=True)
rows=[];checks=[]
for lo,hi in b4.FOLDS:
 fold=f'{lo}-{hi}';held=(cols>=lo)&(cols<=hi);train=(cols<lo-1)|(cols>hi+1);ct=train[gl]
 for feature in b4.FEATURES:
  if feature=='stroke_width':v=((w-w[ct].mean())/w[ct].std())[:,None]
  else:
   h=(h1 if feature=='shape_raw' else h2)[k][u]
   v=base.apply_letter_model(h,base.fit_letter_model(h[ct],seed=0))[1]
  Y=np.stack([np.bincount(gl,weights=z) for z in v.T],1)/cnt[:,None]
  if feature=='stroke_width':target='full_vector';y=Y[:,0]
  else:
   margin=max(2,round(train.sum()*6/len(np.unique(cols[train]))))
   axis,cl,cr=p1.training_axis(t[train],Y[train],cnt[train],cols[train],margin)
   y=Y@axis;target='projected_axis'
  for model in ['constant','linear','smooth']:
   X=b4.basis(model,t,np.quantile(t[train],[0,1/3,2/3,1]));sw=np.sqrt(cnt[train]);b=np.linalg.lstsq(X[train]*sw[:,None],y[train]*sw,rcond=None)[0]
   loss=np.average((y[held]-X[held]@b)**2,weights=cnt[held])
   orig=r[(r.feature==feature)&(r.fold==fold)&(r.target==target)&(r.model==model)].weighted_held_out_loss.item()
   checks.append([fold,feature,model,orig,loss,abs(loss-orig)])
  print(fold,feature,'constant orig/rebuilt',checks[-3][3:5],flush=True)
  for c in np.unique(cols):
   idx=cols==c
   rows.append([fold,feature,c,'train' if train[idx][0] else 'test' if held[idx][0] else 'buffer',cnt[idx].sum(),np.average(y[idx],weights=cnt[idx])])
pd.DataFrame(checks,columns=['fold','feature','model','archived','replayed','absolute_difference']).to_csv(dest/'stage3_checks.csv',index=False)
pd.DataFrame(rows,columns=['fold','feature','physical_column','role','weight','target']).to_csv(dest/'column_targets.csv',index=False)
