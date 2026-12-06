from pathlib import Path
import time, datetime, json, hashlib, platform, resource, os
start=time.perf_counter();utc=datetime.datetime.now(datetime.timezone.utc).isoformat()
import numpy as np
import pandas as pd
import sklearn
from sklearn.linear_model import LinearRegression, Ridge
from sklearn.preprocessing import SplineTransformer, StandardScaler
from sklearn.pipeline import make_pipeline
from sklearn.ensemble import RandomForestRegressor
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
P=Path(__file__).resolve().parents[1]
for d in ['tables','figures']:(P/d).mkdir(exist_ok=True)
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
src=P/'inputs/unit_scores.csv';before=sha(src);df=pd.read_csv(src)
config={'version':'v002','pcs':[3,10],'windows':[1,5,10],'evaluation':'in_sample','primary_error':'RMSE in physical-column units','baseline':'constant mean physical column','weights':'equal units','spline':{'degree':3,'n_knots':3,'knots':'quantile','include_bias':False,'extrapolation':'linear','standardize_basis':True,'ridge_alpha':'0.01*n_units'},'forest':{'n_estimators':300,'max_depth':4,'min_samples_leaf':'max(5,ceil(0.05*n_units))','max_features':1.0,'bootstrap':True,'random_state':0,'n_jobs':2}}
(P/'config.json').write_text(json.dumps(config,indent=2))
metrics=[];preds=[];details=[]
for (source,family,window),g in df.groupby(['source','family','window'],sort=True):
    y=g.physical_column.to_numpy(float);bm=float(y.mean());base=float(np.sqrt(np.mean((y-bm)**2)));n=len(g)
    for k in [3,10]:
      X=g[[f'pc{i}' for i in range(1,k+1)]]
      models={'linear':LinearRegression(),'spline':make_pipeline(SplineTransformer(n_knots=3,degree=3,knots='quantile',include_bias=False,extrapolation='linear'),StandardScaler(),Ridge(alpha=.01*n)),'forest':RandomForestRegressor(n_estimators=300,max_depth=4,min_samples_leaf=max(5,int(np.ceil(.05*n))),max_features=1.0,bootstrap=True,random_state=0,n_jobs=2)}
      for name,model in models.items():
        t=time.perf_counter();model.fit(X,y);yh=model.predict(X);fitseconds=time.perf_counter()-t;err=yh-y;rmse=float(np.sqrt(np.mean(err**2)))
        metrics.append(dict(source=source,family=family,window=int(window),pcs=k,model=name,n_units=n,rmse=rmse,baseline_rmse=base,rmse_reduction_pct=100*(1-rmse/base),r2=1-rmse**2/base**2,mae=float(np.mean(abs(err))),within_5=float(np.mean(abs(err)<=5)),fit_predict_seconds=fitseconds))
        q=g[['source','family','window','unit','physical_column','first_line','last_line','n_lines','n_components']].copy();q['pcs']=k;q['model']=name;q['predicted_column']=yh;q['error']=err;q['squared_error']=err**2;q['baseline_squared_error']=(y-bm)**2;preds.append(q)
        if name=='linear':detail={'intercept':float(model.intercept_),'coefficients':model.coef_.tolist()}
        elif name=='spline':detail={'alpha':.01*n,'basis_columns':int(model[-1].coef_.size),'intercept':float(model[-1].intercept_),'coefficients':model[-1].coef_.tolist(),'knots':[b.t.tolist() for b in model[0].bsplines_],'basis_scaler_mean':model[1].mean_.tolist(),'basis_scaler_scale':model[1].scale_.tolist()}
        else:detail={'min_leaf':max(5,int(np.ceil(.05*n))),'mean_leaves':float(np.mean([t.get_n_leaves() for t in model.estimators_])),'feature_importances':model.feature_importances_.tolist()}
        details.append(dict(source=source,family=family,window=int(window),pcs=k,model=name,details=detail))
M=pd.DataFrame(metrics);D=pd.concat(preds,ignore_index=True)
C=D.groupby(['source','family','window','pcs','model','physical_column']).agg(n_units=('unit','size'),mean_predicted_column=('predicted_column','mean'),mse=('squared_error','mean'),baseline_mse=('baseline_squared_error','mean'),mean_signed_error=('error','mean')).reset_index();C['rmse']=np.sqrt(C.mse);C['baseline_rmse']=np.sqrt(C.baseline_mse);C['rmse_ratio']=C.rmse/C.baseline_rmse
M.to_csv(P/'tables/metrics.csv',index=False);D.to_csv(P/'tables/unit_predictions.csv',index=False);C.to_csv(P/'tables/per_column_errors.csv',index=False);(P/'tables/fitted_model_details.json').write_text(json.dumps(details,indent=2))
groups=[('wikimedia_matched','shape_raw'),('wikimedia_matched','shape_stroke_normalized'),('zenodo_cleaned','shape_raw'),('zenodo_cleaned','shape_stroke_normalized')]
titles=['Wikimedia · raw','Wikimedia · normalized','Zenodo · raw','Zenodo · normalized'];colors={'linear':'#167d8d','spline':'#d47735','forest':'#76549e'}
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'axes.spines.top':False,'axes.spines.right':False,'savefig.facecolor':'white'})
def save(fig,name):
 fig.savefig(P/f'figures/{name}.png',dpi=175,bbox_inches='tight');fig.savefig(P/f'figures/{name}.svg',bbox_inches='tight');plt.close(fig)
ylim=(min(-5,5*np.floor(D.predicted_column.min()/5)),max(60,5*np.ceil(D.predicted_column.max()/5)))
for k in [3,10]:
 fig,axs=plt.subplots(3,4,figsize=(16,10),sharex=True,sharey=True)
 for r,w in enumerate([1,5,10]):
  for col,((source,family),title) in enumerate(zip(groups,titles)):
   ax=axs[r,col];ax.plot([1,54],[1,54],ls='--',c='#999',lw=1,label='Exact position')
   for name in colors:
    q=C[(C.source==source)&(C.family==family)&(C.window==w)&(C.pcs==k)&(C.model==name)].set_index('physical_column').reindex(range(1,55));ax.plot(q.index,q.mean_predicted_column,c=colors[name],lw=1.5,label=name.title())
   if r==0:ax.set_title(title,fontweight='bold')
   if col==0:ax.set_ylabel(f'{w}-line units\nMean fitted column')
   if r==2:ax.set_xlabel('Actual physical column')
   ax.set_xlim(0,55);ax.set_ylim(*ylim);ax.grid(alpha=.15)
 handles,labels=axs[0,0].get_legend_handles_labels();fig.legend(handles,labels,loc='lower center',ncol=4,frameon=False);fig.suptitle(f'IN-SAMPLE position fit · {k} PCs · three fixed model forms',fontweight='bold',fontsize=16);fig.tight_layout(rect=[0,.04,1,.96]);save(fig,f'profiles_pc{k}')
fig,axs=plt.subplots(2,4,figsize=(16,7),sharex=True,sharey=True)
for r,k in enumerate([3,10]):
 for col,((source,family),title) in enumerate(zip(groups,titles)):
  ax=axs[r,col];ax.plot([1,54],[1,54],ls='--',c='#999',lw=1)
  for name in colors:
   q=D[(D.source==source)&(D.family==family)&(D.window==10)&(D.pcs==k)&(D.model==name)];ax.scatter(q.physical_column,q.predicted_column,s=13,alpha=.45,c=colors[name],label=name.title())
  if r==0:ax.set_title(title,fontweight='bold')
  if col==0:ax.set_ylabel(f'{k} PCs\nFitted column')
  if r==1:ax.set_xlabel('Actual physical column')
  ax.set_xlim(0,55);ax.set_ylim(*ylim);ax.grid(alpha=.15)
handles,labels=axs[0,0].get_legend_handles_labels();fig.legend(handles,labels,loc='lower center',ncol=3,frameon=False);fig.suptitle('Ten-line units · actual versus fitted · IN-SAMPLE',fontsize=16,fontweight='bold');fig.tight_layout(rect=[0,.05,1,.94]);save(fig,'ten_line_scatter')
fig,axs=plt.subplots(2,4,figsize=(16,7),sharey=True)
for r,k in enumerate([3,10]):
 for col,((source,family),title) in enumerate(zip(groups,titles)):
  ax=axs[r,col];q=M[(M.source==source)&(M.family==family)&(M.pcs==k)]
  for name in colors:
   z=q[q.model==name].sort_values('window');ax.plot(z.window,z.rmse,'o-',c=colors[name],label=name.title())
  z=q[q.model=='linear'].sort_values('window');ax.plot(z.window,z.baseline_rmse,'--',c='#999',label='Constant mean')
  if r==0:ax.set_title(title,fontweight='bold')
  if col==0:ax.set_ylabel(f'{k} PCs\nRMSE (columns)')
  if r==1:ax.set_xlabel('Nominal lines per unit')
  ax.set_xticks([1,5,10]);ax.grid(alpha=.15)
handles,labels=axs[0,0].get_legend_handles_labels();fig.legend(handles,labels,loc='lower center',ncol=4,frameon=False);fig.suptitle('IN-SAMPLE RMSE · lower is better',fontweight='bold',fontsize=16);fig.tight_layout(rect=[0,.05,1,.94]);save(fig,'rmse_comparison')
assert len(M)==72 and len(D)==len(df)*6 and sha(src)==before
old=P.parent/'reverse_location_v001/tables/metrics.csv';checks={'input_unchanged':True,'fits':72,'prediction_rows':len(D)}
if old.exists():
 a=pd.read_csv(old);b=M[M.model=='linear'];v=a.merge(b,on=['source','family','window','pcs'],suffixes=('_old','_new'));err=float(np.max(abs(v.rmse_old-v.rmse_new)));assert err<1e-10;checks['ols_rmse_matches_v001_max_difference']=err
(P/'checks.json').write_text(json.dumps(checks,indent=2))
meta={'version':'v002','started_utc':utc,'finished_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'wall_seconds':time.perf_counter()-start,'process_user_seconds':resource.getrusage(resource.RUSAGE_SELF).ru_utime,'peak_rss_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,'cpu':next((l.split(':',1)[1].strip() for l in Path('/proc/cpuinfo').read_text().splitlines() if l.startswith('model name')),None),'python':platform.python_version(),'platform':platform.platform(),'sklearn':sklearn.__version__,'numpy':np.__version__,'input_sha256':before,'code_sha256':sha(Path(__file__)),'thread_environment':{k:os.environ.get(k) for k in ['OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS']},'forest_workers':2,'held_out':False}
(P/'run_metadata.json').write_text(json.dumps(meta,indent=2))
print(M[M.window==10][['source','family','pcs','model','rmse','baseline_rmse','rmse_reduction_pct','r2']].to_string(index=False));print('Runtime',meta['wall_seconds'])
