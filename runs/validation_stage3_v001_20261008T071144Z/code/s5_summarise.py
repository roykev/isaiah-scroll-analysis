"""Section 5 summaries: rejection rates with Clopper-Pearson intervals, cut localisation, and the descriptive step-vs-spline ratio by scenario (simulated data only)."""
import numpy as np, pandas as pd, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from scipy.stats import beta
rep = pd.read_csv('calibration/s5_replicates.csv'); sc = pd.read_csv('calibration/s5_scenarios.csv').set_index('scenario_id')
assert len(rep) == 54000 and not rep.duplicated(['feature', 'scenario_id', 'replicate']).any()
ci = lambda k, n: ((0.0 if k == 0 else beta.ppf(0.025, k, n - k + 1)), (1.0 if k == n else beta.ppf(0.975, k + 1, n - k)))
rows = []
for (f, s), g in rep.groupby(['feature', 'scenario_id']):
    n = len(g); k5, k1 = int((g['p'] <= 0.05).sum()), int((g['p'] <= 0.01).sum()); e = g['cut_error_lines'].dropna(); pat = sc.loc[s, 'pattern']
    rows.append(dict(feature=f, scenario_id=s, pattern=pat, amplitude_sd=sc.loc[s, 'amplitude_sd'], dependence=sc.loc[s, 'dependence'], step_after_column=sc.loc[s, 'step_after_column'], n_replicates=n, n_failed=int((g['status'] != 'ok').sum()),
                     reject_0_05=k5 / n, ci_low_0_05=ci(k5, n)[0], ci_high_0_05=ci(k5, n)[1], reject_0_01=k1 / n, ci_low_0_01=ci(k1, n)[0], ci_high_0_01=ci(k1, n)[1], p_resolution='199 permutations: minimum p = 0.005; the 0.01 level is coarse',
                     cut_column_median=float(g['cut_left_column'].median()), cut_column_q10=float(g['cut_left_column'].quantile(0.1)), cut_column_q90=float(g['cut_left_column'].quantile(0.9)),
                     cut_within_1_column_of_step=float((e.abs() <= 30).mean()) if len(e) else np.nan, step_vs_spline_ratio_median=float(g['step_vs_spline_rss_ratio'].median()), step_vs_spline_ratio_q10=float(g['step_vs_spline_rss_ratio'].quantile(0.1)), step_vs_spline_ratio_q90=float(g['step_vs_spline_rss_ratio'].quantile(0.9)),
                     claim_evaluated='A: exchangeable-block null (rejection = false positive)' if pat == 'constant' else ('A: non-exchangeable structure (rejection correct for A); B: no abrupt change (rejection wrong for B)' if 'step' not in pat else 'A and B: step present (rejection correct; localisation measured)')))
S = pd.DataFrame(rows); S.to_csv('calibration/s5_calibration_summary.csv', index=False)
sep = []
for f in rep['feature'].unique():
    for d in ('D0', 'D1', 'D2'):
        g = rep[(rep['feature'] == f) & rep['scenario_id'].str.endswith(d)]; pat = g['scenario_id'].str.split('_amp').str[0]
        drift = g[pat.isin(['linear_drift', 'nonlinear_drift'])]['step_vs_spline_rss_ratio']; step = g[pat.str.startswith('step_after') & g['scenario_id'].str.contains('amp1.0')]['step_vs_spline_rss_ratio']; step05 = g[pat.str.startswith('step_after') & g['scenario_id'].str.contains('amp0.5')]['step_vs_spline_rss_ratio']
        thr = drift.quantile(0.05)
        sep.append(dict(feature=f, dependence=d, drift_ratio_median=drift.median(), step_1sd_ratio_median=step.median(), step_0_5sd_ratio_median=step05.median(), threshold_5pct_of_drift=thr, share_step_1sd_below_threshold=float((step < thr).mean()), share_step_0_5sd_below_threshold=float((step05 < thr).mean()), note='descriptive separation of a candidate statistic; not a calibrated test'))
pd.DataFrame(sep).to_csv('calibration/s5_step_vs_spline_separation.csv', index=False)
pd.set_option('display.width', 250)
print(S.pivot_table(index=['pattern', 'amplitude_sd', 'step_after_column'], columns=['feature', 'dependence'], values='reject_0_05').round(2).to_string())
print(S[S['pattern'] == 'step'].pivot_table(index=['amplitude_sd', 'step_after_column'], columns=['feature', 'dependence'], values='cut_within_1_column_of_step').round(2).to_string())
print(pd.DataFrame(sep).round(3).to_string())
feats = ['stroke_width', 'shape_raw', 'shape_stroke_normalized']; fig, axes = plt.subplots(2, 3, figsize=(17, 9))
order = ['constant_amp0.0', 'linear_drift_amp0.5', 'linear_drift_amp1.0', 'nonlinear_drift_amp0.5', 'nonlinear_drift_amp1.0', 'step_after12_amp0.5', 'step_after12_amp1.0', 'step_after27_amp0.5', 'step_after27_amp1.0', 'step_after42_amp0.5', 'step_after42_amp1.0', 'linear_drift_plus_step_after27_amp1.0']
for j, f in enumerate(feats):
    ax = axes[0, j]
    for k, d in enumerate(['D0', 'D1', 'D2']):
        y = [S[(S['feature'] == f) & (S['scenario_id'] == f'{o}__{d}')].iloc[0] for o in order]
        ax.errorbar(np.arange(len(order)) + (k - 1) * 0.25, [r['reject_0_05'] for r in y], yerr=[[r['reject_0_05'] - r['ci_low_0_05'] for r in y], [r['ci_high_0_05'] - r['reject_0_05'] for r in y]], fmt='o', ms=4, capsize=2, color=f'C{k}', label=d)
    ax.axhline(0.05, color='k', ls=':', lw=0.8); ax.set_xticks(range(len(order))); ax.set_xticklabels(order, rotation=70, fontsize=7); ax.set_ylim(0, 1.02); ax.set_title(f'SIMULATED, {f}: rejection rate at 0.05 (95% CP interval)', fontsize=9)
    if j == 0: ax.legend(fontsize=8); ax.set_ylabel('rejection rate, column-block permutation test')
    ax = axes[1, j]
    for k, d in enumerate(['D0', 'D1', 'D2']):
        g = rep[(rep['feature'] == f) & rep['scenario_id'].str.endswith(d)]; pat = g['scenario_id'].str.split('__').str[0]
        for o_i, o in enumerate(order):
            v = g[pat == o]['step_vs_spline_rss_ratio']; ax.scatter(np.full(len(v), o_i + (k - 1) * 0.25) + np.random.default_rng(o_i).uniform(-0.08, 0.08, len(v)), v, s=3, alpha=0.2, color=f'C{k}')
    ax.axhline(1, color='k', lw=0.6); ax.set_xticks(range(len(order))); ax.set_xticklabels(order, rotation=70, fontsize=7); ax.set_title(f'SIMULATED, {f}: best-step RSS / natural-spline RSS per replicate (descriptive)', fontsize=9)
    if j == 0: ax.set_ylabel('best-step RSS / spline RSS')
fig.suptitle('Figure 3. Calibration under dependence and drift, conditional on the fixed matched-Wikimedia representation (tables: calibration/s5_calibration_summary.csv, s5_replicates.csv). D0 independent; D1 estimated offsets; D2 twice the offsets, lag correlations 0.5 (columns) and 0.3 (lines).')
fig.tight_layout(); fig.savefig('figures/fig3_calibration_dependence_drift.png', dpi=110)
