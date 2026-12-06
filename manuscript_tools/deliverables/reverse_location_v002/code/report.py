from pathlib import Path
import time,json,hashlib,base64,re,subprocess,zipfile
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
p=Path(__file__).resolve().parents[1];t=time.perf_counter()
m=pd.read_csv(p/'tables/metrics.csv');c=pd.read_csv(p/'tables/per_column_errors.csv');meta=json.loads((p/'run_metadata.json').read_text())
groups=[('wikimedia_matched','shape_raw'),('wikimedia_matched','shape_stroke_normalized'),('zenodo_cleaned','shape_raw'),('zenodo_cleaned','shape_stroke_normalized')]
labels=['Wikimedia · raw','Wikimedia · normalized','Zenodo · raw','Zenodo · normalized'];colors={'linear':'#167d8d','spline':'#d47735','forest':'#76549e'}
fig,axs=plt.subplots(2,4,figsize=(16,7),sharex=True,sharey=True)
for row,k in enumerate([3,10]):
 for col,((source,family),title) in enumerate(zip(groups,labels)):
  ax=axs[row,col]
  for name in colors:
   q=c[(c.source==source)&(c.family==family)&(c.window==10)&(c.pcs==k)&(c.model==name)].set_index('physical_column').reindex(range(1,55));ax.plot(q.index,q.rmse,color=colors[name],label=name.title())
  ax.plot(q.index,q.baseline_rmse,'--',color='#999',label='Constant mean')
  ax.set_title(title if row==0 else '');ax.grid(alpha=.15)
  if col==0:ax.set_ylabel(f'{k} PCs · local RMSE (columns)')
  if row==1:ax.set_xlabel('Physical column')
h,l=axs[0,0].get_legend_handles_labels();fig.legend(h,l,loc='lower center',ncol=4,frameon=False);fig.suptitle('Regional IN-SAMPLE RMSE · ten-line units · compare with the local baseline',fontweight='bold');fig.tight_layout(rect=[0,.05,1,.94]);fig.savefig(p/'figures/regional_rmse.png',dpi=175,bbox_inches='tight');fig.savefig(p/'figures/regional_rmse.svg',bbox_inches='tight');plt.close(fig)
s=r'''# Reverse position prediction: nonlinear comparison, v002

## Result

Both nonlinear alternatives have lower in-sample RMSE than OLS in all 24 matched source/feature/unit-size/PC-count comparisons. Averaging several lines gives substantially better fits than single-line units. With ten-line units and ten PCs, the shallow random forest has RMSE of 7.2–9.1 physical columns, compared with approximately 15.5 for a constant mean-column predictor. Single-line forest errors remain approximately 13.1–14.9 columns across the tested PC counts and features.

An RMSE of 7–9 columns, even on the fitted data, does not support precise column-level localization. Improvement over the constant baseline is a relative fitting result, not evidence of practically adequate absolute accuracy. This analysis is retained as a supplementary exploratory result; it does not justify adding a localization capability to the main manuscript. No manuscript edits were made.

## Exact models and evaluation

All models predict physical column number from the first 3 or 10 PCs, separately for each image source, shape family and nominal unit size (1, 5 or 10 lines). Equal unit weights are used. There are 72 fits.

- **Linear:** ordinary least squares with intercept.
- **Additive spline:** cubic splines with three quantile knots per predictor and no interactions, standardized spline basis, and Ridge penalty alpha = 0.01 × sample size. This is penalized additive regression, not a specialized GAM package. The penalty is fixed relative to mean squared loss.
- **Shallow random forest:** 300 trees, maximum depth 4, minimum leaf size max(5, ceil(5% of the fitted units)), bootstrap enabled, all predictors available at a split, random seed 0. No hyperparameter tuning.

Only PC scores enter the predictors. Column is the regression target; no column identifiers, line indices or component counts enter as predictors. Component dictionaries and PCA were already fitted on the full dataset. Unit construction uses consecutive lines within known columns, so this is not a test on detached fragments. Raw and normalized shape have separate PCA coordinate systems. There is no stroke-width predictor in this experiment.

The primary measures are

$$\mathrm{RMSE}=\sqrt{\frac{1}{N}\sum_i(\widehat c_i-c_i)^2},\qquad \mathrm{RMSE}_0=\sqrt{\frac{1}{N}\sum_i(\bar c-c_i)^2}.$$

$$\text{RMSE reduction}=100\left(1-\frac{\mathrm{RMSE}}{\mathrm{RMSE}_0}\right).$$

Lower RMSE is better. Reduction in RMSE differs from reduction in squared error. Here R² = 1 − RMSE²/RMSE₀². MAE is retained only as a secondary CSV diagnostic. Predictions are not clipped to Columns 1–54. No held-out evaluation, confidence intervals or p-values are reported.

## Ten-line units: first 3 PCs

| Source and feature | Constant RMSE | Linear RMSE | Spline RMSE | Forest RMSE |
|---|---:|---:|---:|---:|
'''
def tab(k):
 out=''
 for (src,fam),label in zip(groups,labels):
  q=m[(m.source==src)&(m.family==fam)&(m.window==10)&(m.pcs==k)].set_index('model')
  out+=f"| {label} | {q.iloc[0].baseline_rmse:.2f} | {q.loc['linear','rmse']:.2f} | {q.loc['spline','rmse']:.2f} | {q.loc['forest','rmse']:.2f} |\n"
 return out
s+=tab(3)+'\n## Ten-line units: first 10 PCs\n\n| Source and feature | Constant RMSE | Linear RMSE | Spline RMSE | Forest RMSE |\n|---|---:|---:|---:|---:|\n'+tab(10)
s+='''
For ten-line, ten-PC forest fits, RMSE reductions are 41–53%. This is a descriptive training-fit comparison, not a validated performance ranking. Nonlinearity and greater model flexibility both contribute possible explanations for the gains. The additive spline excludes interactions; the forest permits them. This experiment does not isolate the benefit of interactions from the other model differences.

## What this adds

The reverse analysis asks whether the feature representation can be used to recover a spatial coordinate. This differs from predicting visual measurements given position. Its in-sample results indicate that the linear fit alone understated how closely a constrained nonlinear model can fit the observed feature–position relation. They do not make the feature representation a unique or accurate spatial identifier.

The next evidential step, if localization is to become a paper claim, is a frozen comparison using spatial holdouts with all representations refitted within training data. Fixed depth and leaf size limit forest flexibility but do not remove the optimism of training-set evaluation. Fits with fewer aggregated units also have more model flexibility relative to sample size; improvements with averaging cannot be attributed entirely to denoising.

## Figures

![](figures/rmse_comparison.png)

**Fig R1. In-sample RMSE by model and unit size.** Sources and shape families occupy columns; PC counts occupy rows. The dashed line is the mean-column baseline for each sample. All evaluations use fitted material; lower values mean better fit, not established generalization.

![](figures/profiles_pc3.png)

**Fig R2. Column-mean fitted position, 3 PCs.** Each curve averages fitted positions in a physical column. Rows correspond to 1-, 5- and 10-line units. Missing columns remain gaps, and the diagonal denotes exact position. Profile averaging does not change the reported unit-level RMSE.

![](figures/profiles_pc10.png)

**Fig R3. Column-mean fitted position, 10 PCs.** Same display and interpretation as R2, using the larger predictor set. All three models are evaluated on identical units within each panel.

![](figures/ten_line_scatter.png)

**Fig R4. Ten-line unit predictions.** Points are actual versus fitted columns, using 3 PCs and 10 PCs. The common vertical scale retains all fitted values, including any outside the scroll's range.

![](figures/regional_rmse.png)

**Fig R5. Regional fitting error versus local baseline error.** Curves show within-column RMSE for ten-line units. The dashed reference evaluates the single global mean-column prediction locally. A low error near the center alone is not evidence of greater reliability because the constant baseline can also have low central error. This display is descriptive and is not a calibrated confidence map.

## All model results

| Source | Shape | Lines | PCs | Model | N | RMSE | Baseline RMSE | RMSE reduction | R² |
|---|---|---:|---:|---|---:|---:|---:|---:|---:|
'''
for _,r in m.iterrows():s+=f"| {'Wikimedia' if r.source.startswith('wiki') else 'Zenodo'} | {'Raw' if r.family=='shape_raw' else 'Normalized'} | {r.window} | {r.pcs} | {r.model} | {r.n_units} | {r.rmse:.3f} | {r.baseline_rmse:.3f} | {r.rmse_reduction_pct:.1f}% | {r.r2:.3f} |\n"
s+=f'''\n## Reproducibility

Version v002. Analysis and primary figure runtime: {meta['wall_seconds']:.2f} seconds on {meta['cpu']}; Python {meta['python']}, scikit-learn {meta['sklearn']}. Runtime describes this environment, not the author's desktop. Reporting, upload and the additional regional figure are recorded separately. The 24 OLS RMSE values reproduce v001 within numerical precision. Inputs remained unchanged.

Run `python code/analyze.py` to reproduce the numerical outputs and primary figures. `python code/report.py` builds this report and the regional plot; its HTML conversion requires Pandoc. All 72 metrics, 47,700 unit predictions, per-column errors, settings, model details, code hashes and runtime records are included. V001 remains a separate earlier run using MAE as its primary summary; v002 supersedes it for the requested RMSE and nonlinear comparison.
'''
(p/'report.md').write_text(s)
body=subprocess.run(['pandoc',str(p/'report.md'),'-f','markdown','-t','html5','--mathml'],capture_output=True,text=True,check=True).stdout
body=re.sub(r'src="(figures/[^"]+)"',lambda x:'src="data:image/png;base64,'+base64.b64encode((p/x[1]).read_bytes()).decode()+'"',body)
(p/'report.html').write_text('<!doctype html><html lang="en" dir="ltr"><meta charset="utf-8"><title>Reverse location: nonlinear models and RMSE</title><style>body{max-width:1150px;margin:40px auto;padding:0 24px;font:17px/1.6 Arial;color:#234149}h1,h2{line-height:1.2}h2{margin-top:36px}img{max-width:100%;height:auto}table{border-collapse:collapse;font-size:13px;display:block;overflow-x:auto}th,td{padding:8px;border:1px solid #ccd6d5}th{background:#edf4f3}</style><body>'+body+'</body></html>')
(p/'report_runtime.json').write_text(json.dumps({'report_and_regional_plot_wall_seconds':time.perf_counter()-t},indent=2))
files=sorted(f for f in p.rglob('*') if f.is_file() and f.name!='manifest.sha256')
(p/'manifest.sha256').write_text('\n'.join(hashlib.sha256(f.read_bytes()).hexdigest()+'  '+str(f.relative_to(p)) for f in files)+'\n')
with zipfile.ZipFile(p.parent/'reverse_location_v002.zip','w',zipfile.ZIP_DEFLATED) as z:
 for f in p.rglob('*'):
  if f.is_file():z.write(f,str(f.relative_to(p.parent)))
print('Report, 5 figures and frozen v002 package ready.')
