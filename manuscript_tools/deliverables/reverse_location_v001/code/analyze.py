from pathlib import Path
import time, datetime, hashlib, json, platform, os, resource
start=time.perf_counter(); utc=datetime.datetime.now(datetime.timezone.utc).isoformat()
import numpy as np
import pandas as pd
import sklearn
from sklearn.linear_model import LinearRegression
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

P=Path(__file__).resolve().parents[1]
for d in ['tables','figures']: (P/d).mkdir(exist_ok=True)
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
source=P/'inputs/unit_scores.csv'; before=sha(source)
df=pd.read_csv(source)
config={'version':'v001','fit':'OLS with intercept','predictors':[3,10],'weights':'equal units','windows':[1,5,10],'evaluation':'in sample only','mae_baseline':'constant median physical column','r2_baseline':'constant mean physical column','clip_predictions':False}
(P/'config.json').write_text(json.dumps(config,indent=2))
assert not df[['physical_column']+[f'pc{i}' for i in range(1,11)]].isna().any().any()
metrics=[]; preds=[]; coefficients=[]
for (src,family,window),g in df.groupby(['source','family','window'],sort=True):
    y=g.physical_column.to_numpy(float)
    baseline=np.full_like(y,np.median(y));bmae=np.mean(abs(y-baseline))
    for k in [3,10]:
        cols=[f'pc{i}' for i in range(1,k+1)]
        fit=LinearRegression().fit(g[cols],y); yh=fit.predict(g[cols]);err=yh-y
        mae=np.mean(abs(err));rmse=np.sqrt(np.mean(err**2));r2=fit.score(g[cols],y)
        metrics.append(dict(source=src,family=family,window=int(window),pcs=k,n_units=len(g),n_columns=g.physical_column.nunique(),mae=mae,median_baseline_mae=bmae,mae_reduction_pct=100*(1-mae/bmae),rmse=rmse,r2=r2,within_1=np.mean(abs(err)<=1),within_3=np.mean(abs(err)<=3),within_5=np.mean(abs(err)<=5),prediction_min=yh.min(),prediction_max=yh.max()))
        q=g[['source','family','window','unit','physical_column','first_line','last_line','n_lines','n_components']].copy()
        q['pcs']=k;q['predicted_column']=yh;q['error']=err;q['absolute_error']=abs(err);q['baseline_absolute_error']=abs(y-baseline);preds.append(q)
        coefficients.append(dict(source=src,family=family,window=int(window),pcs=k,intercept=float(fit.intercept_),coefficients=dict(zip(cols,map(float,fit.coef_)))))
M=pd.DataFrame(metrics);D=pd.concat(preds,ignore_index=True)
C=D.groupby(['source','family','window','pcs','physical_column']).agg(n_units=('unit','size'),mean_predicted_column=('predicted_column','mean'),mae=('absolute_error','mean'),mean_signed_error=('error','mean'),baseline_mae=('baseline_absolute_error','mean')).reset_index()
M.to_csv(P/'tables/metrics.csv',index=False);D.to_csv(P/'tables/unit_predictions.csv',index=False);C.to_csv(P/'tables/per_column_errors.csv',index=False)
(P/'tables/coefficients.json').write_text(json.dumps(coefficients,indent=2))
groups=[('wikimedia_matched','shape_raw'),('wikimedia_matched','shape_stroke_normalized'),('zenodo_cleaned','shape_raw'),('zenodo_cleaned','shape_stroke_normalized')]
titles=['Wikimedia · raw shape','Wikimedia · normalized shape','Zenodo · raw shape','Zenodo · normalized shape']
colors={3:'#167d8d',10:'#d47735'}
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'axes.spines.top':False,'axes.spines.right':False,'savefig.facecolor':'white'})
def save(fig,name):
    fig.savefig(P/f'figures/{name}.png',dpi=180,bbox_inches='tight');fig.savefig(P/f'figures/{name}.svg',bbox_inches='tight');plt.close(fig)
for mode in ['scatter','profile']:
    fig,axs=plt.subplots(3,4,figsize=(16,11),sharex=True,sharey=True)
    for r,w in enumerate([1,5,10]):
      for col,((src,fam),title) in enumerate(zip(groups,titles)):
        ax=axs[r,col];ax.plot([1,54],[1,54],ls='--',color='#999999',lw=1,label='Exact position')
        for k in [3,10]:
          q=D[(D.source==src)&(D.family==fam)&(D.window==w)&(D.pcs==k)]
          if mode=='scatter':ax.scatter(q.physical_column,q.predicted_column,s=8 if w==1 else 16,alpha=.16 if w==1 else .5,color=colors[k],label=f'{k} PCs')
          else:
            q=C[(C.source==src)&(C.family==fam)&(C.window==w)&(C.pcs==k)].set_index('physical_column').reindex(range(1,55))
            ax.plot(q.index,q.mean_predicted_column,color=colors[k],lw=1.4,label=f'{k} PCs')
        if r==0:ax.set_title(title,fontweight='bold')
        if col==0:ax.set_ylabel(f'{w}-line units\n'+('Fitted column' if mode=='scatter' else 'Mean fitted column'))
        if r==2:ax.set_xlabel('Actual physical column')
        ax.set_xlim(0,55);ax.set_ylim(min(-5,5*np.floor(D.predicted_column.min()/5)),max(60,5*np.ceil(D.predicted_column.max()/5)));ax.grid(alpha=.15)
    handles,labels=axs[0,0].get_legend_handles_labels();fig.legend(handles,labels,loc='lower center',ncol=3,frameon=False)
    fig.suptitle('IN-SAMPLE position prediction · '+('unit-level fits' if mode=='scatter' else 'column-mean profiles'),fontweight='bold',fontsize=16)
    fig.tight_layout(rect=[0,.045,1,.96]);save(fig,'actual_vs_fitted' if mode=='scatter' else 'column_mean_profiles')
fig,axs=plt.subplots(4,1,figsize=(15,10),sharex=True,layout='constrained')
vmax=max(25,float(C.mae.max()));cmap=plt.get_cmap('viridis').copy();cmap.set_bad('#ededed')
for ax,(src,fam),title in zip(axs,groups,titles):
    z=[]
    for w in [1,5,10]:
      for k in [3,10]:z.append(C[(C.source==src)&(C.family==fam)&(C.window==w)&(C.pcs==k)].set_index('physical_column').mae.reindex(range(1,55)).to_numpy())
    im=ax.imshow(np.array(z),aspect='auto',interpolation='nearest',extent=[.5,54.5,5.5,-.5],vmin=0,vmax=vmax,cmap=cmap)
    ax.set_yticks(range(6),[f'{w} line(s) · {k} PCs' for w in [1,5,10] for k in [3,10]]);ax.set_title(title,loc='left',fontweight='bold')
axs[-1].set_xlabel('Physical column · gray columns 16 and 46 are absent')
fig.colorbar(im,ax=axs,label='In-sample MAE (columns) · lower is better',shrink=.85)
fig.suptitle('Local fitting error · descriptive, not a confidence map',fontsize=16,fontweight='bold');save(fig,'per_column_error')
assert sha(source)==before
assert len(M)==24 and len(D)==2*len(df)
cpu=next((l.split(':',1)[1].strip() for l in Path('/proc/cpuinfo').read_text().splitlines() if l.startswith('model name')),None)
meta={'started_utc':utc,'finished_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'wall_seconds':time.perf_counter()-start,'process_user_seconds':resource.getrusage(resource.RUSAGE_SELF).ru_utime,'peak_rss_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,'python':platform.python_version(),'platform':platform.platform(),'cpu':cpu,'numpy':np.__version__,'pandas':pd.__version__,'sklearn':sklearn.__version__,'input_sha256':before,'code_sha256':sha(Path(__file__)),'thread_environment':{k:os.environ.get(k) for k in ['OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS']},'input_unchanged':True,'fits':24,'held_out':False}
(P/'run_metadata.json').write_text(json.dumps(meta,indent=2))
print(M[['source','family','window','pcs','mae','mae_reduction_pct','r2','within_5']].to_string(index=False));print('runtime',meta['wall_seconds'])
