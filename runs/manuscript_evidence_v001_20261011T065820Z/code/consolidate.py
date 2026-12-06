"""Manuscript evidence package v001: post-review consolidation of existing outputs.

Run from the package folder:  OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 python code/consolidate.py
Parent runs are read from '../'. No random numbers are drawn anywhere in this script (no seed needed).
Only recomputation: the deterministic least-squares step fit of exploratory v004 S4 under the corrected
step-coordinate convention (units in physical column c occupy [c, c+1); assignment physical_column >= right_column).
"""
import hashlib, json, os, platform, sys, time
import numpy as np, pandas as pd, scipy, matplotlib
matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib.ticker import FixedLocator, NullLocator
from scipy.stats import rankdata

T0w, T0c = time.perf_counter(), time.process_time(); START = time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()); STAGES = []
def stage(name, t):
    STAGES.append(dict(stage=name, wall_s=round(time.perf_counter() - t[0], 4), cpu_s=round(time.process_time() - t[1], 4))); return (time.perf_counter(), time.process_time())
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
R = '..'
INPUTS = {
    'stage3_fold_losses': 'validation_stage3_v001_20261008T071144Z/shape_prediction/s3_fold_losses.csv',
    'stage3_summary': 'validation_stage3_v001_20261008T071144Z/shape_prediction/s3_summary.csv',
    'stage3_data_dictionary': 'validation_stage3_v001_20261008T071144Z/tables_data_dictionary.md',
    'stage3_code_p1': 'validation_stage3_v001_20261008T071144Z/code/p1_shape_prediction.py',
    'stage3_code_s3': 'validation_stage3_v001_20261008T071144Z/code/s3_shape_prediction.py',
    'stage3_config': 'validation_stage3_v001_20261008T071144Z/config.json',
    'stage3_v003_report': 'validation_stage3_v003_20261008T090806Z/comparison_report.md',
    'stage3_v003_cut_interval_summary': 'validation_stage3_v003_20261008T090806Z/cut_interval/cut_interval_sensitivity_summary.csv',
    'v002_unit_scores': 'position_free_units_v002_20261009T061328Z/tables/unit_scores.csv',
    'v004_transition_fits': 'position_free_local_trend_v004_20261009T075113Z/tables/transition_fits.csv',
    'v004_local_trend_tests': 'position_free_local_trend_v004_20261009T075113Z/tables/local_trend_tests.csv',
    'v004_code': 'position_free_local_trend_v004_20261009T075113Z/code/pf_local_trend.py',
    'v004_report': 'position_free_local_trend_v004_20261009T075113Z/comparison_report.md',
    'sheet_map_wikimedia': 'wikimedia_matched_20261005T150210Z/results/sheet_map_used.csv',
    'sheet_map_zenodo': 'zenodo_isaiah_20261005T142538Z/results/sheet_map_used.csv',
    'sheet_map_status': 'required_validation_20261006T204044Z/sheets/sheet_map_status.csv',
    'p3_folds': 'followup_validation_20261008T062105Z/photography/p3_width_prediction_folds.csv',
    'p3_summary': 'followup_validation_20261008T062105Z/photography/p3_width_prediction_summary.csv',
    'p3_correlations': 'followup_validation_20261008T062105Z/photography/p3_correlations.csv',
    'p3_code': 'followup_validation_20261008T062105Z/code/p3_photography.py',
    'segmentation_annotation_template': 'required_validation_20261006T204044Z/segmentation_audit/annotation_template.csv',
    'segmentation_review_provenance': 'required_validation_20261006T204044Z/segmentation_audit/review_provenance.md',
}
for _run in ('position_free_clustering_v001_20261008T185132Z', 'position_free_units_v002_20261009T061328Z', 'position_free_trend_v003_20261009T070505Z',
             'position_free_local_trend_v004_20261009T075113Z', 'position_free_trend_single_line_v005_20261009T092218Z', 'position_free_trend_five_line_v006_20261009T092442Z'):
    for _sub in ('tables', 'code'):
        for _f in sorted(os.listdir(f'{R}/{_run}/{_sub}')):
            if _f.endswith(('.csv', '.py')): INPUTS.setdefault(f'{_run.split("_20")[0]}:{_sub}/{_f}', f'{_run}/{_sub}/{_f}')
    for _f in ('comparison_report.md', 'analysis_plan.md', 'README.md'):
        if os.path.exists(f'{R}/{_run}/{_f}'): INPUTS[f'{_run.split("_20")[0]}:{_f}'] = f'{_run}/{_f}'
for _f in ('p2_configurations.csv', 'p2_agreement.csv', 'p2_column_profiles.csv'): INPUTS[f'sensitivity:{_f}'] = f'followup_validation_20261008T062105Z/sensitivity/{_f}'
for _f in ('comparison_report.md', 'analysis_plan.md'): INPUTS[f'followup_validation:{_f}'] = f'followup_validation_20261008T062105Z/{_f}'
INPUTS['stage3_v001_report'] = 'validation_stage3_v001_20261008T071144Z/comparison_report.md'
INPUTS['comparison_v2_report'] = 'comparison_v2_20261005T150752Z/comparison_report.md'
INPUTS['comparison_v2_per_column_agreement'] = 'comparison_v2_20261005T150752Z/per_column_agreement.csv'
INPUTS['comparison_v2_cut_comparison'] = 'comparison_v2_20261005T150752Z/cut_comparison.csv'
INPUTS['partition_agreement_metrics'] = 'partition_agreement_20261006T113202Z/agreement_metrics.csv'
INPUTS['partition_agreement_report'] = 'partition_agreement_20261006T113202Z/comparison_report.md'
INPUTS['scroll_py_sheet_first_columns'] = '../scroll.py'
def manifest(tag):
    rows = [dict(role=k, path=f'runs/{v}', bytes=os.path.getsize(f'{R}/{v}'), sha256=sha(f'{R}/{v}')) for k, v in INPUTS.items()]
    df = pd.DataFrame(rows); df.to_csv(f'evidence/input_manifest_{tag}.csv', index=False); return df
CHECKS = {}
def check(name, ok, detail=''):
    CHECKS[name] = dict(passed=bool(ok), detail=detail); print(f'[check] {"PASS" if ok else "FAIL"} {name} {detail}', flush=True)

t = (time.perf_counter(), time.process_time())
MB = manifest('before'); t = stage('hash inputs (before)', t)

# ---------------------------------------------------------------- 2. step-coordinate correction (v004 S4)
S = pd.read_csv(f'{R}/{INPUTS["v002_unit_scores"]}'); F4 = pd.read_csv(f'{R}/{INPUTS["v004_transition_fits"]}')
spearman_abs = lambda y, c: abs(np.corrcoef(rankdata(y), rankdata(c))[0, 1])
def lsq_rss(X, y): r = y - X @ np.linalg.lstsq(X, y, rcond=None)[0]; return float(r @ r)
corr_rows, prof_rows = [], []
for _, f in F4.iterrows():
    t_ = S[(S.source == f.source) & (S.family == f.family) & (S.window == f.window)].reset_index(drop=True)
    col = t_['physical_column'].values; lic = t_.groupby('physical_column')['last_line'].transform('max').values
    x = col + (t_['first_line'].values - 1) / lic; Y = t_[['pc1', 'pc2', 'pc3']].values; cols = np.unique(col)
    sp = [spearman_abs(Y[:, j], col) for j in range(3)]; j = int(np.argmax(sp))
    check(f'v004_axis_reproduced[{f.source}|{f.family}]', f'pc{j+1}' == f.axis, f'pc{j+1} vs frozen {f.axis}')
    o = np.argsort(x, kind='stable'); x, y, col = x[o], Y[o, j], col[o]; one = np.ones_like(x)
    rss_c = float(((y - y.mean()) ** 2).sum()); rss_l = lsq_rss(np.column_stack([one, x]), y)
    # original (defective) rule, reproduced only to verify the frozen numbers
    mids = (cols[:-1] + cols[1:]) / 2; rss_mid = [lsq_rss(np.column_stack([one, x >= b]), y) for b in mids]; im = int(np.argmin(rss_mid))
    split = [bool(((col == np.floor(b)) & (x >= b)).any() and ((col == np.floor(b)) & (x < b)).any()) for b in mids]
    for name, a, b_ in (('rss_constant', rss_c, f.rss_constant), ('rss_linear', rss_l, f.rss_linear), ('rss_step', rss_mid[im], f.rss_step)):
        check(f'v004_{name}_reproduced[{f.source}|{f.family}]', abs(a - b_) <= 1e-9 * max(1, abs(b_)), f'{a!r} vs {b_!r}')
    check(f'v004_step_cut_reproduced[{f.source}|{f.family}]', mids[im] == f.step_cut, f'{mids[im]} vs {f.step_cut}')
    # corrected rule: boundaries between consecutive present physical columns; side by physical column
    rss_cor = []
    for i, (lc, rc) in enumerate(zip(cols[:-1], cols[1:])):
        z = (col >= rc).astype(float); assert all(z[col == c].min() == z[col == c].max() for c in cols)  # never splits a column
        rss_cor.append(lsq_rss(np.column_stack([one, z]), y))
        prof_rows.append(dict(source=f.source, family=f.family, window=f.window, axis=f.axis, left_column=int(lc), right_column=int(rc),
                              spans_unobserved_column=(int(lc) + 1 if rc - lc > 1 else ''), rss_step_corrected=rss_cor[-1], rss_step_over_constant=rss_cor[-1] / rss_c,
                              v004_midpoint=float(mids[i]), v004_rss_step_midpoint=rss_mid[i], v004_midpoint_splits_column=split[i]))
    ic = int(np.argmin(rss_cor)); lc, rc = int(cols[ic]), int(cols[ic + 1]); fr = np.array(rss_cor); ranks = rankdata(fr, method='min')
    corr_rows.append(dict(source=f.source, family=f.family, window=f.window, axis=f.axis, n_units=len(y), n_present_columns=len(cols), n_candidate_boundaries=len(cols) - 1,
        rss_constant=rss_c, rss_linear=rss_l,
        v004_step_cut_midpoint=f.step_cut, v004_cut_splits_column=bool(split[im]), v004_rss_step=f.rss_step,
        corrected_left_column=lc, corrected_right_column=rc, corrected_spans_unobserved_column=(lc + 1 if rc - lc > 1 else ''), corrected_rss_step=rss_cor[ic],
        corrected_step_vs_constant=rss_cor[ic] / rss_c, linear_vs_constant=rss_l / rss_c,
        rss_ramp_v004=f.rss_ramp, ramp_start_v004=f.ramp_start, ramp_end_v004=f.ramp_end, ramp_width_v004=f.ramp_width, ramp_width_boot95_v004=f.ramp_width_ci,
        ramp_start_boot95_v004=f.ramp_start_ci, ramp_end_boot95_v004=f.ramp_end_ci,
        ramp_vs_constant_v004=f.ramp_vs_constant, ramp_vs_corrected_step=f.rss_ramp / rss_cor[ic], ramp_vs_step_v004_midpoint=f.ramp_vs_step_rss_ratio,
        second_best_boundary=f'{int(cols[np.argsort(fr)[1]])}|{int(cols[np.argsort(fr)[1] + 1]) }', second_best_rss_over_best=float(np.sort(fr)[1] / fr.min()),
        rss_kind='in-sample (full-data) residual sum of squares; descriptive; not a held-out loss'))
    print(f'[step] {f.source} {f.family}: v004 midpoint {f.step_cut} -> corrected boundary {lc}|{rc}, RSS {f.rss_step:.6f} -> {rss_cor[ic]:.6f}', flush=True)
SC = pd.DataFrame(corr_rows); SC.to_csv('tables/v004_S4_step_corrected.csv', index=False); pd.DataFrame(prof_rows).to_csv('tables/v004_S4_step_rss_profile_corrected.csv', index=False)
check('v004_all_frozen_midpoint_cuts_split_a_column', SC['v004_cut_splits_column'].all(), str(SC['v004_cut_splits_column'].tolist()))
t = stage('v004 S4 step correction (reproduce frozen + corrected closed-form fits)', t)

# ---------------------------------------------------------------- 3. Fig 6 tables
L = pd.read_csv(f'{R}/{INPUTS["stage3_fold_losses"]}'); SM = pd.read_csv(f'{R}/{INPUTS["stage3_summary"]}')
FOLDS = ['1-9', '10-18', '19-27', '28-36', '37-45', '47-54']
key = ['source', 'feature', 'target', 'fold']
den = L.groupby(key)[['held_out_lines', 'held_out_components', 'target_dimension']].nunique()
check('stage3_identical_denominators_and_dimension_across_models_within_fold', (den == 1).all().all(), f'{len(den)} (source,feature,target,fold) cells')
check('stage3_all_six_folds_every_cell', (L.groupby(['source', 'feature', 'target', 'model'])['fold'].apply(lambda s: sorted(s) == sorted(FOLDS))).all())
check('stage3_representation_training_only', (L['representation'] == 'training_only').all())
dd = open(f'{R}/{INPUTS["stage3_data_dictionary"]}').read()
check('stage3_loss_convention_is_component_weighted_mean', 'component-weighted mean over held-out lines of the squared error summed over target dimensions' in dd,
      'data dictionary: weighted_held_out_loss = component-weighted mean; n_f = held_out_components gives total weighted squared error ratio')
rows = []
for (s, ft, tg), g in L.groupby(['source', 'feature', 'target']):
    w = g.pivot(index='fold', columns='model', values='weighted_held_out_loss').loc[FOLDS]; n = g.drop_duplicates('fold').set_index('fold').loc[FOLDS, 'held_out_components'].astype(float)
    for m in [c for c in w.columns if c != 'constant']:
        r = w[m] / w['constant']; Rp = float((n * w[m]).sum() / (n * w['constant']).sum())
        rows.append(dict(source=s, feature=ft, target=tg, target_dimension=';'.join(str(v) for v in sorted(g.target_dimension.unique())), model=m,
                         pooled_R=Rp, error_reduction_pct=100 * (1 - Rp), folds_improved=int((r < 1).sum()), n_folds=len(r), mean_fold_ratio=float(r.mean()),
                         **{f'ratio_{f_}': float(r[f_]) for f_ in FOLDS}, **{f'n_components_{f_}': int(n[f_]) for f_ in FOLDS}))
ALL = pd.DataFrame(rows)
mm = ALL.merge(SM[['source', 'feature', 'target', 'model', 'pooled_ratio', 'mean_fold_ratio', 'folds_better']], on=['source', 'feature', 'target', 'model'], suffixes=('', '_s3'))
check('pooled_R_reproduces_s3_summary', (abs(mm.pooled_R - mm.pooled_ratio) < 1e-12).all() and len(mm) == len(ALL), f'max abs diff {abs(mm.pooled_R - mm.pooled_ratio).max():.2e} over {len(mm)} rows')
check('mean_fold_ratio_and_folds_better_reproduce_s3_summary', (abs(mm.mean_fold_ratio - mm.mean_fold_ratio_s3) < 1e-12).all() and (mm.folds_improved == mm.folds_better).all())
LABEL_MODEL = {'step': 'Step', 'linear': 'Linear', 'smooth': 'Natural cubic\nspline (4 df)', 'linear_plus_step': 'Linear + step'}
RESP = [('stroke_width', 'full_vector', 'Stroke width (scalar)'), ('shape_raw', 'projected_axis', 'Raw shape: training-derived axis'),
        ('shape_stroke_normalized', 'projected_axis', 'Stroke-normalized shape: training-derived axis')]
SRC = [('wikimedia_matched', 'Wikimedia (colour composite photograph)'), ('zenodo_cleaned', 'Zenodo (BiNet-binarised, cleaned)')]
MODELS = ['step', 'linear', 'smooth']
fig6 = pd.concat([ALL[(ALL.source == s) & (ALL.feature == ft) & (ALL.target == tg) & ALL.model.isin(MODELS)].assign(response=lab) for s, _ in SRC for ft, tg, lab in RESP])
fig6['side_label'] = [f'{p:.1f}% · {k}/6' for p, k in zip(fig6.error_reduction_pct, fig6.folds_improved)]
fig6.to_csv('tables/fig6_data.csv', index=False)
ALL.assign(role=np.where(ALL.target.isin(['full_vector', 'pca_1', 'pca_3', 'pca_5', 'pca_10']) & (ALL.feature != 'stroke_width'), 'supplementary (predefined target)',
                np.where(ALL.target == 'projected_axis', 'Fig 6 / supplementary (training-derived axis; added in follow-up after an exploratory result)', 'Fig 6 (scalar width)'))
           ).to_csv('tables/supp_predictive_all_targets.csv', index=False)
t = stage('Fig 6 / supplementary tables from stage-3 v001 fold losses', t)

# ---------------------------------------------------------------- 3b. Fig 6 figure
C = {'step': '#2a78d6', 'linear': '#eb6834', 'smooth': '#1baf7a'}; MK = {'step': 'o', 'linear': 's', 'smooth': '^'}
lo, hi = 0.25, 4.0  # identical in every panel; contains every fold ratio (asserted)
check('fig6_every_fold_inside_axis', fig6[[f'ratio_{f_}' for f_ in FOLDS]].stack().between(lo, hi).all(), f'range {fig6[[f"ratio_{f_}" for f_ in FOLDS]].stack().min():.3f}-{fig6[[f"ratio_{f_}" for f_ in FOLDS]].stack().max():.3f}')
plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 8.5, 'svg.fonttype': 'none', 'pdf.fonttype': 42})
fig, axes = plt.subplots(3, 2, figsize=(10.5, 7.6), sharex=True)
for ri, (ft, tg, rlab) in enumerate(RESP):
    for ci, (s, slab) in enumerate(SRC):
        ax = axes[ri, ci]; d = fig6[(fig6.source == s) & (fig6.feature == ft) & (fig6.target == tg)].set_index('model')
        for yi, m in enumerate(MODELS):
            yy = len(MODELS) - 1 - yi; r = d.loc[m]; fr = np.array([r[f'ratio_{f_}'] for f_ in FOLDS])
            ax.scatter(fr, np.full(6, yy) + np.linspace(-0.18, 0.18, 6), s=22, marker=MK[m], facecolor='white', edgecolor=C[m], linewidth=1.1, zorder=3)
            ax.scatter([r.pooled_R], [yy], s=95, marker='D', color=C[m], edgecolor='white', linewidth=1.2, zorder=4)
            ax.text(1.02, yy, r.side_label, transform=ax.get_yaxis_transform(), va='center', ha='left', fontsize=8.5, color='#0b0b0b')
        ax.axvline(1, color='#52514e', lw=1, ls='--', zorder=1); ax.set_xscale('log'); ax.set_xlim(lo, hi)
        ax.xaxis.set_major_locator(FixedLocator([0.25, 0.5, 1, 2, 4])); ax.xaxis.set_minor_locator(NullLocator()); ax.set_xticklabels(['0.25', '0.5', '1', '2', '4'])
        ax.set_ylim(-0.6, len(MODELS) - 0.4); ax.set_yticks(range(len(MODELS))); ax.set_yticklabels([LABEL_MODEL[m] for m in MODELS[::-1]] if ci == 0 else [])
        ax.grid(axis='x', color='#e6e5e1', lw=0.6); [ax.spines[k].set_visible(False) for k in ('top', 'right')]
        ax.set_title(f'{slab}\n{rlab}' if ri == 0 else rlab, fontsize=9, loc='left', pad=6, fontweight='bold' if ri == 0 else 'normal')
for ax in axes[-1]: ax.set_xlabel('Held-out loss / constant-model loss — Lower is better')
from matplotlib.lines import Line2D
hand = [Line2D([], [], marker='o', ls='', mfc='white', mec='#52514e', label='fold ratio (six spatial folds)'), Line2D([], [], marker='D', ls='', color='#52514e', ms=8, label='pooled R = Σ n_f·loss_f / Σ n_f·loss_const,f'),
        Line2D([], [], color='#52514e', ls='--', label='R = 1 (constant model)')]
fig.legend(handles=hand, loc='lower center', ncol=3, frameon=False, fontsize=8.5, bbox_to_anchor=(0.5, -0.005))
fig.text(0.5, 1.0, 'Side labels: error reduction 100·(1 − R) · folds with ratio < 1. Folds share training material; not independent replicates.', ha='center', va='top', fontsize=8.5, color='#52514e')
fig.tight_layout(rect=(0, 0.04, 0.95, 0.97), w_pad=7.0, h_pad=1.5)
for ext in ('png', 'svg', 'pdf'): fig.savefig(f'figures/fig6_predictive_ratios.{ext}', dpi=300 if ext == 'png' else None, bbox_inches='tight', metadata=({'Date': None} if ext == 'svg' else ({'CreationDate': None} if ext == 'pdf' else None)))
plt.close(fig); t = stage('Fig 6 rendering (PNG 300 dpi, SVG, PDF)', t)

# ---------------------------------------------------------------- 5. appearance audit arithmetic (no fitting)
P3 = pd.read_csv(f'{R}/{INPUTS["p3_folds"]}')
check('p3_identical_held_out_columns_across_models_within_fold', (P3.groupby('fold')['n_held_out_columns'].nunique() == 1).all())
pw = P3.pivot(index='fold', columns='model', values='mse'); nw = P3.drop_duplicates('fold').set_index('fold')['n_held_out_columns'].astype(float)
ap = []
for a, b, q in (('photo_3', 'constant', 'appearance-only vs constant'), ('position_linear', 'constant', 'position (linear) vs constant'), ('position_step', 'constant', 'position (step) vs constant'),
                ('photo_3_plus_step', 'constant', 'appearance + step vs constant'), ('photo_3_plus_step', 'photo_3', 'POSITION (step) BEYOND APPEARANCE: appearance+step vs appearance-only'),
                ('photo_3_plus_step', 'position_step', 'APPEARANCE BEYOND POSITION (step): appearance+step vs step-only')):
    r = pw[a] / pw[b]; ap.append(dict(comparison=q, model=a, reference=b, pooled_ratio_columns_weighted=float((nw * pw[a]).sum() / (nw * pw[b]).sum()), mean_fold_ratio=float(r.mean()),
                                      folds_improved=int((r < 1).sum()), n_folds=len(r), **{f'ratio_{f_}': float(r[f_]) for f_ in pw.index}, **{f'step_at_{f_}': P3[(P3.fold == f_) & (P3.model == 'photo_3_plus_step')]['step_at'].iloc[0] for f_ in pw.index}))
pd.DataFrame(ap).to_csv('tables/appearance_audit_derived_ratios.csv', index=False)
p3s = pd.read_csv(f'{R}/{INPUTS["p3_summary"]}').set_index('model')['mean_relative_to_constant']
check('p3_summary_mean_ratio_reproduced', all(abs(p3s[x['model']] - x['mean_fold_ratio']) < 1e-12 for x in ap[:4]))
t = stage('appearance audit arithmetic on existing fold rows', t)

# ---------------------------------------------------------------- integrity, metadata
MA = manifest('after'); check('inputs_unchanged_after_execution', (MA.sha256.values == MB.sha256.values).all(), f'{len(MA)} files')
t = stage('hash inputs (after)', t)
json.dump(CHECKS, open('evidence/consistency_checks.json', 'w'), indent=1)
meta = dict(package='manuscript_evidence_v001_20261011T065820Z', kind='post-review consolidation of existing outputs', script_start_utc=START, script_end_utc=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()),
            script_wall_s=round(time.perf_counter() - T0w, 3), script_cpu_s=round(time.process_time() - T0c, 3), stages=STAGES,
            what_was_timed='this script only: input hashing before/after, v004 S4 step reproduction and corrected closed-form fits, Fig 6 tables and rendering, appearance-audit arithmetic, checks. Not timed: manual reading of runs and writing of the markdown reports.',
            seeds='none: no random numbers are drawn', threads={k: os.environ.get(k) for k in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS')},
            python=sys.version, platform=platform.platform(), processor=platform.processor(), cpu_count=os.cpu_count(),
            packages=dict(numpy=np.__version__, pandas=pd.__version__, scipy=scipy.__version__, matplotlib=matplotlib.__version__),
            code_sha256={x: sha(f'code/{x}') for x in os.listdir('code') if x.endswith('.py')}, plan_sha256=sha('analysis_plan.md'),
            all_checks_passed=all(v['passed'] for v in CHECKS.values()), n_checks=len(CHECKS))
json.dump(meta, open('run_metadata.json', 'w'), indent=1)
print('all checks passed:', meta['all_checks_passed'], '| n checks', len(CHECKS), '| wall', meta['script_wall_s'])
