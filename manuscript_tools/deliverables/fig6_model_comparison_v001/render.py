from pathlib import Path
import hashlib,json,platform,time,datetime,shutil
import numpy as np,pandas as pd,matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from PIL import Image
P=Path(__file__).resolve().parent
start=time.perf_counter();cpu=time.process_time();stamp=datetime.datetime.now(datetime.timezone.utc).isoformat()
D=pd.read_csv(P/'inputs/stage3_v001_s3_fold_losses.csv');S=pd.read_csv(P/'inputs/stage3_v001_s3_summary.csv');I=pd.read_csv(P/'inputs/cut_interval_sensitivity_summary.csv')
features=[('stroke_width','Relative stroke width','full_vector'),('shape_raw','Raw shape · training-derived axis','projected_axis'),('shape_stroke_normalized','Stroke-normalized shape · training-derived axis','projected_axis')]
sources=[('wikimedia_matched','Wikimedia photograph'),('zenodo_cleaned','Zenodo cleaned')];models=[('step','Step','#166b78'),('linear','Linear','#ab6338'),('smooth','Spline','#71569a')];folds=['1-9','10-18','19-27','28-36','37-45','47-54'];allrows=[];summary=[];checks=[]
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':12,'axes.spines.top':False,'axes.spines.right':False,'svg.fonttype':'none'})
fig,axs=plt.subplots(3,2,figsize=(14,9),sharex=True)
for row,(feature,title,target) in enumerate(features):
 for col,(source,source_title) in enumerate(sources):
  ax=axs[row,col];sub=D[(D.source==source)&(D.feature==feature)&(D.target==target)];constant=sub[sub.model=='constant'].set_index('fold').loc[folds]
  ax.axvspan(.4,1,color='#edf4f3',zorder=0);ax.axvline(1,color='#707b80',ls='--',lw=1);labels=[]
  for j,(model,label,color) in enumerate(models):
   v=sub[sub.model==model].set_index('fold').loc[folds];assert np.array_equal(v.held_out_components.to_numpy(),constant.held_out_components.to_numpy());assert np.array_equal(v.held_out_lines.to_numpy(),constant.held_out_lines.to_numpy());assert (v.representation=='training_only').all()
   ratios=v.weighted_held_out_loss.to_numpy()/constant.weighted_held_out_loss.to_numpy();weights=v.held_out_components.to_numpy();pooled=np.dot(v.weighted_held_out_loss,weights)/np.dot(constant.weighted_held_out_loss,weights);n=int((ratios<1).sum());y=2-j
   ref=S[(S.source==source)&(S.feature==feature)&(S.target==target)&(S.model==model)].iloc[0];assert abs(pooled-ref.pooled_ratio)<1e-5;assert n==ref.folds_better
   if model=='step':
    old=I[(I.source==source)&(I.feature==feature)&(I.target==target)&(I.model=='step')].iloc[0];assert abs(pooled-old.pooled_ratio_midpoint)<1e-5
   ax.scatter(ratios,y+np.linspace(-.13,.13,6),s=25,c=color,alpha=.6,zorder=3,linewidths=0);ax.scatter([pooled],[y],marker='D',s=80,c=color,edgecolors='#263c43',linewidths=.8,zorder=4)
   ax.text(1.025,y,f'{100*(1-pooled):.1f}%   {n}/6',transform=ax.get_yaxis_transform(),va='center',fontsize=11,color=color)
   labels.append(label);summary.append(dict(source=source,feature=feature,target=target,model=model,pooled_ratio=pooled,folds_improved=n,n_folds=6));checks.append(dict(source=source,feature=feature,model=model,matched_folds_counts_and_reference=True))
   for f,ratio,w in zip(folds,ratios,weights):allrows.append(dict(source=source,feature=feature,target=target,model=model,fold=f,ratio=ratio,held_out_components=int(w)))
  ax.set_yticks([2,1,0],labels);ax.set_ylim(-.5,2.6);ax.set_xlim(.4,2.8);ax.set_xticks([.5,1,1.5,2,2.5]);ax.grid(axis='x',alpha=.13);ax.tick_params(axis='y',length=0,pad=9);ax.set_title(title,loc='left',fontsize=12,pad=12,color='#203e46');ax.text(1.025,2.48,'Error reduction · folds',transform=ax.get_yaxis_transform(),fontsize=9,color='#52656c')
  if row==0:ax.text(.0,1.3,source_title,transform=ax.transAxes,fontsize=16,weight='bold',color='#203e46')
  if row==2:ax.set_xlabel('Held-out loss / constant-model loss\nLower is better',labelpad=9)
fig.subplots_adjust(left=.08,right=.86,top=.88,bottom=.12,wspace=.95,hspace=.62)
fig.legend(handles=[Line2D([],[],marker='o',ls='',color='#809b9d',label='Six spatial folds',markersize=5),Line2D([],[],marker='D',ls='',markerfacecolor='#809b9d',color='#263c43',label='Pooled, component-weighted loss ratio',markersize=7)],loc='lower center',bbox_to_anchor=(.49,.015),ncol=2,frameon=False,fontsize=11)
for ext in ['png','svg','pdf']:fig.savefig(P/f'Fig6.{ext}',dpi=300)
plt.close(fig);Image.open(P/'Fig6.png').convert('RGB').save(P/'Fig6.tif',compression='tiff_lzw',dpi=(300,300))
pd.DataFrame(allrows).to_csv(P/'figure_fold_data.csv',index=False);pd.DataFrame(summary).to_csv(P/'figure_summary.csv',index=False);(P/'checks.json').write_text(json.dumps(checks,indent=2))
caption='''**Fig 6. Predictive structure across spatial holdouts and model forms.** Rows show scalar relative width and the training-derived axes for raw and stroke-normalized shape; columns show the two image representations. For each response, step, linear and natural cubic spline models are evaluated on the same six held-out spatial blocks against the same constant-model reference. Circles show fold-specific loss ratios and diamonds the ratio of pooled component-weighted losses. Lower loss ratios indicate better predictive performance; values below one outperform the constant-model baseline. The right-hand labels report the percentage reduction in pooled prediction error, calculated as 100(1 − R), and the number of folds with a ratio below one. For example, a ratio of 0.772 corresponds to a 22.8% reduction in prediction error. Higher error-reduction percentages indicate larger improvements; negative percentages would indicate increased error. Fold offsets are fixed across rows and models; they do not encode uncertainty. All learned transformations used for this predictive evaluation are fitted on training material. The shape axis is derived from training-part separation, so it is a task-specific response rather than a neutral measure of all shape information. Folds share training material; their counts are descriptive and are not independent significance tests. These comparisons do not establish a unique historical transition form. Full-vector and predefined PCA-target results remain in the Supporting Information.
'''
(P/'caption.md').write_text(caption)
report=['# Figure 6: matched-target comparison of positional models','', 'Version v001. This is a figure/table revision from frozen stage-3 outputs, not a new fitting experiment. The exploratory v004 coordinate correction does not enter this figure.','', '## Inputs and verification','', 'Read stage3_v001_s3_fold_losses.csv and stage3_v001_s3_summary.csv. The exported model name smooth is displayed as Spline. Step pooled values were also checked against cut_interval_sensitivity_summary.csv. All 18 source–feature–model combinations have the same six folds and matching held-out component and line counts within their comparison. Pooled ratios were recomputed from component-weighted losses and match supplied summary values within export precision. No models, axes or hyperparameters were refitted.','', '## Pooled ratios','', '| Source | Response | Step | Linear | Spline |','|---|---|---:|---:|---:|']
T=pd.DataFrame(summary)
for source,_ in sources:
 for feature,label,target in features:
  t=T[(T.source==source)&(T.feature==feature)].set_index('model');report.append(f"| {source} | {label} | {t.loc['step','pooled_ratio']:.3f} | {t.loc['linear','pooled_ratio']:.3f} | {t.loc['smooth','pooled_ratio']:.3f} |")
report+=['','## Suggested Results paragraph','', 'Predictive performance depended on source, response and model form (Fig 6). In Wikimedia, pooled width loss ratios were similar for step and linear models (0.772 and 0.776), with 0.801 for the spline. On the training-derived shape axes, the spline had lower pooled loss than the step model for raw shape (0.845 versus 0.906) and a slightly lower ratio for normalized shape (0.887 versus 0.893). In Zenodo, the step model had the lowest pooled loss among these three models for all displayed responses. Fold-level gains remained uneven, particularly for Wikimedia shape. These descriptive predictive comparisons support spatial structure without establishing whether its underlying form is abrupt or gradual.','', '## Editorial scope','', 'The figure keeps the previously displayed width and projected-axis targets for continuity; it does not newly designate them as prospectively chosen primary endpoints. Other predefined PCA targets and full-vector losses remain reportable. A separate display of all models removes the earlier visual emphasis on the step model but does not constitute a calibrated step-versus-drift test.','', '## Use','', 'Replace the existing Fig 6 artwork and caption with these assets when integrating the next article revision. The article files themselves have not been changed in this isolated figure revision. Run python render.py from any directory to regenerate the assets using the bundled inputs.','',caption]
(P/'comparison_report.md').write_text('\n'.join(report))
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();(P/'run_metadata.json').write_text(json.dumps(dict(version='fig6_model_comparison_v001',started_utc=stamp,finished_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),elapsed_seconds=time.perf_counter()-start,cpu_seconds=time.process_time()-cpu,scope='plot and table generation after imports; no model fitting',python=platform.python_version(),numpy=np.__version__,pandas=pd.__version__,code_sha256=sha(Path(__file__)),input_hashes={p.name:sha(p) for p in (P/'inputs').glob('*.csv')}),indent=2))
print(T.to_string(index=False))
