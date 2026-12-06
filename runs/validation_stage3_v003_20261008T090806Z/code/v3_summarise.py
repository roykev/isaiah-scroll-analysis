"""v003 calibration summaries: rejection rates with Clopper-Pearson intervals, explicit localisation metrics, per-scenario step-vs-spline diagnostic with a split-sample threshold evaluation."""
import numpy as np, pandas as pd, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from scipy.stats import beta
rep = pd.read_csv('calibration/replicates.csv', low_memory=False); rep['within_one_column'] = rep['within_one_column'].map({True: 1.0, False: 0.0, 'True': 1.0, 'False': 0.0}); rep['within_30_lines'] = rep['within_30_lines'].map({True: 1.0, False: 0.0, 'True': 1.0, 'False': 0.0}); sc = pd.read_csv('calibration/scenarios.csv').drop_duplicates('scenario_id').set_index('scenario_id')
assert len(rep) == 72000 and not rep.duplicated(['feature', 'scenario_id', 'replicate']).any() and (rep['status'] == 'ok').all()
ci = lambda k, n: ((0.0 if k == 0 else beta.ppf(0.025, k, n - k + 1)), (1.0 if k == n else beta.ppf(0.975, k + 1, n - k)))
rows = []
for (f, s), g in rep.groupby(['feature', 'scenario_id']):
    n = len(g); k5, k1 = int((g['p'] <= 0.05).sum()), int((g['p'] <= 0.01).sum()); pat = sc.loc[s, 'pattern']
    r = dict(feature=f, scenario_id=s, pattern=pat, amplitude_sd=sc.loc[s, 'amplitude_sd'], dependence=sc.loc[s, 'dependence'], step_after_column=sc.loc[s, 'step_after_column'], n_replicates=n,
             reject_0_05=k5 / n, ci_low_0_05=ci(k5, n)[0], ci_high_0_05=ci(k5, n)[1], reject_0_01=k1 / n, ci_low_0_01=ci(k1, n)[0], ci_high_0_01=ci(k1, n)[1], p_resolution='199 permutations; minimum p 0.005; 0.01 level coarse',
             cut_position_median=float(g['cut_position_columns'].median()), cut_position_q10=float(g['cut_position_columns'].quantile(0.1)), cut_position_q90=float(g['cut_position_columns'].quantile(0.9)),
             rss_ratio_median=float(g['step_vs_spline_rss_ratio'].median()), rss_ratio_q05=float(g['step_vs_spline_rss_ratio'].quantile(0.05)), rss_ratio_q95=float(g['step_vs_spline_rss_ratio'].quantile(0.95)),
             claim='A: exchangeable null; rejection = false positive' if pat == 'constant' else ('A: structure present, rejection correct; B: no abrupt change, rejection wrong for B' if 'step' not in pat else 'A and B: step present'))
    if pat in ('step', 'linear_drift_plus_step'):
        r.update(signed_error_lines_median=float(g['signed_error_lines'].median()), abs_error_lines_median=float(g['abs_error_lines'].median()), signed_error_columns_median=float(g['signed_error_columns'].median()), abs_error_columns_median=float(g['abs_error_columns'].median()),
                 within_one_column=float(g['within_one_column'].mean()), within_30_lines=float(g['within_30_lines'].mean()))
    rows.append(r)
S = pd.DataFrame(rows); S.to_csv('calibration/calibration_summary.csv', index=False)
# split-sample evaluation of the descriptive step-vs-spline statistic: threshold from drift replicates 0-249, evaluated on replicates 250-499 of every scenario separately
rows = []
for f in rep['feature'].unique():
    for d in sc['dependence'].unique():
        g = rep[(rep['feature'] == f) & (rep['scenario_id'].str.endswith(d))]; pat = g['scenario_id'].map(sc['pattern'])
        thr = g[pat.isin(['linear_drift', 'nonlinear_drift']) & (g['replicate'] < 250)]['step_vs_spline_rss_ratio'].quantile(0.05)
        for s, gs in g[g['replicate'] >= 250].groupby('scenario_id'):
            k = int((gs['step_vs_spline_rss_ratio'] < thr).sum()); n = len(gs)
            rows.append(dict(feature=f, dependence=d, scenario_id=s, pattern=sc.loc[s, 'pattern'], amplitude_sd=sc.loc[s, 'amplitude_sd'], threshold=thr, n_evaluated=n, share_below_threshold=k / n, ci_low=ci(k, n)[0], ci_high=ci(k, n)[1],
                             reading='false "step" call rate under this null' if sc.loc[s, 'pattern'] in ('constant', 'linear_drift', 'nonlinear_drift') else 'step recognised', note='candidate statistic, split-sample; conditional on the fixed representation and the seeded random signal direction'))
T = pd.DataFrame(rows); T.to_csv('calibration/step_vs_spline_split_sample.csv', index=False)
pd.set_option('display.width', 260)
print(S.pivot_table(index=['pattern', 'amplitude_sd', 'step_after_column'], columns=['feature', 'dependence'], values='reject_0_05').round(2).to_string())
print(S[S['pattern'] == 'step'].pivot_table(index=['amplitude_sd', 'step_after_column'], columns=['feature', 'dependence'], values='within_one_column').round(2).to_string())
print(T.pivot_table(index=['pattern', 'amplitude_sd'], columns=['feature', 'dependence'], values='share_below_threshold').round(2).to_string())
deps = list(sc['dependence'].unique()); feats = ['stroke_width', 'shape_raw', 'shape_stroke_normalized']
order = [s for s in sc.index if s.endswith(deps[0])]; labels = [s.replace('__' + deps[0], '') for s in order]
fig, axes = plt.subplots(2, 3, figsize=(18, 9))
for j, f in enumerate(feats):
    ax = axes[0, j]
    for k, d in enumerate(deps):
        y = [S[(S['feature'] == f) & (S['scenario_id'] == o.replace(deps[0], d))].iloc[0] for o in order]
        ax.errorbar(np.arange(len(order)) + (k - 1.5) * 0.2, [r['reject_0_05'] for r in y], yerr=[[r['reject_0_05'] - r['ci_low_0_05'] for r in y], [r['ci_high_0_05'] - r['reject_0_05'] for r in y]], fmt='o', ms=3.5, capsize=2, color=f'C{k}', label=d)
    ax.axhline(0.05, color='k', ls=':', lw=0.8); ax.set_xticks(range(len(order))); ax.set_xticklabels(labels, rotation=70, fontsize=7); ax.set_ylim(0, 1.02); ax.set_title(f'SIMULATED, {f}: rejection at 0.05 (95% CP)', fontsize=9)
    if j == 0: ax.legend(fontsize=7); ax.set_ylabel('rejection rate, column-block test')
    ax = axes[1, j]
    for k, d in enumerate(deps):
        y = [T[(T['feature'] == f) & (T['scenario_id'] == o.replace(deps[0], d))].iloc[0] for o in order]
        ax.errorbar(np.arange(len(order)) + (k - 1.5) * 0.2, [r['share_below_threshold'] for r in y], yerr=[[r['share_below_threshold'] - r['ci_low'] for r in y], [r['ci_high'] - r['share_below_threshold'] for r in y]], fmt='s', ms=3.5, capsize=2, color=f'C{k}')
    ax.axhline(0.05, color='k', ls=':', lw=0.8); ax.set_xticks(range(len(order))); ax.set_xticklabels(labels, rotation=70, fontsize=7); ax.set_ylim(0, 1.02); ax.set_title(f'SIMULATED, {f}: step-vs-spline statistic below the drift-derived threshold (split sample)', fontsize=8)
    if j == 0: ax.set_ylabel('share of held-out replicates called "step"')
fig.suptitle('v003 calibration, conditional on the fixed matched-Wikimedia representation (tables: calibration/calibration_summary.csv, step_vs_spline_split_sample.csv)'); fig.tight_layout(); fig.savefig('figures/fig_calibration_v003.png', dpi=110)
