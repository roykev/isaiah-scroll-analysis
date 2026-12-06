from pathlib import Path
import argparse,datetime,hashlib,io,json,platform,resource,time,zipfile
import numpy as np
import pandas as pd

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--unit-archive',required=True,type=Path);ap.add_argument('--fit-table',required=True,type=Path);ap.add_argument('--out',required=True,type=Path);a=ap.parse_args()
 started=datetime.datetime.now(datetime.timezone.utc).isoformat();wall=time.perf_counter();cpu=time.process_time();out=a.out;out.mkdir(parents=True,exist_ok=True);(out/'inputs').mkdir(exist_ok=True)
 before={str(p.resolve()):sha(p) for p in [a.unit_archive,a.fit_table]}
 with zipfile.ZipFile(a.unit_archive) as z:
  member=next(n for n in z.namelist() if n.endswith('/tables/unit_scores.csv'));b=z.read(member)
 (out/'inputs/unit_scores.csv').write_bytes(b);(out/'inputs/transition_fits_original.csv').write_bytes(a.fit_table.read_bytes())
 S=pd.read_csv(io.BytesIO(b));F=pd.read_csv(a.fit_table);rows=[];candidates=[];checks=[]
 def rss(y,z):
  X=np.column_stack([np.ones(len(y)),z]);r=y-X@np.linalg.lstsq(X,y,rcond=None)[0];return float(r@r)
 for _,f in F.iterrows():
  t=S[(S.source==f.source)&(S.family==f.family)&(S.window==f.window)].copy();col=t.physical_column.to_numpy();x=col+(t.first_line.to_numpy()-1)/t.groupby('physical_column').last_line.transform('max').to_numpy();y=t[f.axis].to_numpy();cols=np.unique(col)
  old=rss(y,x>=f.step_cut);ramp=rss(y,np.clip((x-f.ramp_start)/(f.ramp_end-f.ramp_start),0,1))
  for label,v,ref in [('old_step',old,f.rss_step),('ramp_fixed_endpoints',ramp,f.rss_ramp),('constant',float(((y-y.mean())**2).sum()),f.rss_constant),('linear',rss(y,x),f.rss_linear)]:
   assert np.isclose(v,ref,rtol=1e-10,atol=1e-12),(label,v,ref)
   checks.append(dict(source=f.source,family=f.family,check=label,passed=True,max_abs_diff=abs(v-ref)))
  own=[]
  for L,R in zip(cols[:-1],cols[1:]):
   side=col>=R;assert all(len(np.unique(side[col==c]))==1 for c in cols);assert np.array_equal(side,x>=R)
   r=dict(source=f.source,family=f.family,left_column=int(L),right_column=int(R),coordinate=float(R),missing_gap=bool(R-L>1),rss=rss(y,side));own.append(r);candidates.append(r)
  best=min(own,key=lambda r:r['rss']);ties=[r for r in own if np.isclose(r['rss'],best['rss'],rtol=1e-12,atol=1e-14)]
  rows.append(dict(source=f.source,family=f.family,axis=f.axis,n_units=len(t),old_cut_coordinate=f.step_cut,old_step_rss=old,corrected_left_column=best['left_column'],corrected_right_column=best['right_column'],corrected_step_rss=best['rss'],rss_ramp=ramp,old_ramp_step_ratio=ramp/old,corrected_ramp_step_ratio=ramp/best['rss'],corrected_step_constant_ratio=best['rss']/f.rss_constant,tied_partitions=len(ties)))
 pd.DataFrame(rows).to_csv(out/'corrected_comparison.csv',index=False);pd.DataFrame(candidates).to_csv(out/'all_step_candidates.csv',index=False)
 assert before=={p:sha(Path(p)) for p in before};checks.append(dict(check='source_files_unchanged',passed=True));checks.append(dict(check='all_candidates_keep_columns_intact',passed=True))
 (out/'checks.json').write_text(json.dumps(checks,indent=2));(out/'input_manifest.json').write_text(json.dumps(before,indent=2))
 text=['# Corrected between-column step comparison','', 'This targeted correction uses the original ten-line PCA scores and axes. It changes only the step candidate partitions. All 16 checks reproducing original RSS quantities passed; all source inputs are unchanged.','', '| Source | Shape | Corrected boundary | Original ramp/step | Corrected ramp/step |','|---|---|---|---:|---:|']
 for r in rows:text.append(f"| {r['source']} | {r['family']} | {r['corrected_left_column']}\\|{r['corrected_right_column']} | {r['old_ramp_step_ratio']:.6f} | {r['corrected_ramp_step_ratio']:.6f} |")
 text+=['','A ratio below one means lower in-sample squared error for the ramp. It does not account for model flexibility or establish predictive superiority. Correcting the coordinates changes the numerical comparisons but does not settle transition form.','', 'For Wikimedia normalized shape, the corrected step has slightly lower residual error than the existing ramp. The other three existing ramps retain lower residual error. The ramp has two searched endpoints; the step has one searched boundary.','', 'No new uncertainty intervals or p-values were computed. Earlier ramp-width intervals are conditional summaries from a ramp-only search with minimum width one, fixed axes and within-column resampling. They cannot reject a discrete-step null.','', 'The correction is confined to the exploratory v004 S4 analysis. It does not change earlier stage-3 training-only prediction, clustering, cross-source correlations, or v004 permutation statistics. Sheet-map provenance remains unresolved in the supplied review evidence.','', 'Proposed article wording: “On the selected descriptive PCA axes, corrected between-column step fits and flat–ramp–flat fits yielded similar in-sample residual errors. Ramp-to-step ratios ranged from approximately 0.932 to 1.005. These comparisons did not establish transition form.”','', 'Reproduction: run code/correct_step.py with --unit-archive pointing to the v002 review ZIP, --fit-table to the frozen v004 transition_fits.csv, and --out to a new directory. The bundled inputs additionally permit direct inspection of every reported number.']
 (out/'comparison_report.md').write_text('\n'.join(text)+'\n')
 cpu_info=next((l.split(':',1)[1].strip() for l in Path('/proc/cpuinfo').read_text().splitlines() if l.startswith('model name')),'unknown')
 meta=dict(version='step_coordinate_correction_v001',started_utc=started,finished_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),wall_seconds=time.perf_counter()-wall,cpu_seconds=time.process_time()-cpu,peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,python=platform.python_version(),numpy=np.__version__,pandas=pd.__version__,platform=platform.platform(),cpu=cpu_info,execution_scope='analysis body; package/import startup excluded',code_sha256=sha(Path(__file__)),plan_sha256=sha(out/'analysis_plan.md'))
 (out/'run_metadata.json').write_text(json.dumps(meta,indent=2));print(pd.DataFrame(rows).to_string(index=False));print('seconds',meta['wall_seconds'])
if __name__=='__main__':main()
