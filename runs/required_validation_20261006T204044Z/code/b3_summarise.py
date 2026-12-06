"""Workstream B3: calibration summaries with binomial Monte Carlo intervals (simulated data only)."""
import numpy as np, pandas as pd
from scipy.stats import beta
rep = pd.read_csv('calibration/b2_replicates.csv'); sc = pd.read_csv('calibration/b2_scenarios.csv').set_index('scenario_id')
def ci(k, n):  # Clopper-Pearson 95%
    return (0.0 if k == 0 else beta.ppf(0.025, k, n - k + 1)), (1.0 if k == n else beta.ppf(0.975, k + 1, n - k))
rows = []
for (f, s), g in rep.groupby(['feature', 'scenario_id']):
    n = len(g); r05 = int((g['p'] <= 0.05).sum()); r01 = int((g['p'] <= 0.01).sum())
    row = dict(feature=f, scenario_id=s, pattern=sc.loc[s, 'pattern'], dependence=sc.loc[s, 'dependence'], step_after_column=sc.loc[s, 'step_after_column'], n_replicates=n, n_failed=int((g['status'] != 'ok').sum()),
               reject_0_05=r05 / n, reject_0_05_ci_low=ci(r05, n)[0], reject_0_05_ci_high=ci(r05, n)[1], reject_0_01=r01 / n, reject_0_01_ci_low=ci(r01, n)[0], reject_0_01_ci_high=ci(r01, n)[1],
               p_resolution_note='100 permutations: minimum p = 1/101 = 0.0099, so the 0.01 level is at the resolution floor and is not calibrated here',
               cut_column_median=float(g['cut_left_column'].median()), cut_column_q10=float(g['cut_left_column'].quantile(0.1)), cut_column_q90=float(g['cut_left_column'].quantile(0.9)),
               F_like_max_median=float(g['F_like_max'].median()))
    if g['cut_error_lines'].notna().any():
        e = g['cut_error_lines'].dropna(); row.update(cut_error_lines_median_abs=float(e.abs().median()), cut_error_within_30_lines=float((e.abs() <= 30).mean()), cut_error_within_1_column=float((e.abs() <= 30).mean()))
    row['interpretation'] = ('exchangeable null: rejection is a false positive for the block-permutation test' if row['pattern'] == 'constant' and row['dependence'] == 'independent' else
                             'constant mean with dependence: stress test outside the exchangeability assumption' if row['pattern'] == 'constant' else
                             'smooth drift: a rejection correctly detects non-exchangeable structure; it is a false localized-transition claim only for a procedure claiming to distinguish a step from drift' if 'drift' in row['pattern'] and 'step' not in row['pattern'] else
                             'step present: rejection is a correct detection; the cut error measures localization')
    rows.append(row)
summary = pd.DataFrame(rows); summary.to_csv('calibration/b3_calibration_summary.csv', index=False)
pd.set_option('display.width', 250)
print(summary[['feature', 'pattern', 'dependence', 'step_after_column', 'reject_0_05', 'reject_0_05_ci_low', 'reject_0_05_ci_high', 'cut_column_median', 'cut_column_q10', 'cut_column_q90', 'cut_error_within_1_column']].round(2).to_string())
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
fig, axes = plt.subplots(3, 1, figsize=(14, 11), sharex=True)
for ax, f in zip(axes, ('stroke_width', 'shape_raw', 'shape_stroke_normalized')):
    g = rep[rep['feature'] == f]
    for i, (s, d) in enumerate(g.groupby('scenario_id')):
        ax.scatter(d['cut_left_column'] + np.random.default_rng(i).uniform(-0.3, 0.3, len(d)), np.full(len(d), i), s=6, alpha=0.5, color='C0' if 'step' in s else 'C3')
        if 'step_after' in s: ax.axvline(int(s.split('after')[1].split('__')[0]) + 0.5, color='k', lw=0.3)
    ax.set_yticks(range(g['scenario_id'].nunique())); ax.set_yticklabels(sorted(g['scenario_id'].unique()), fontsize=7); ax.set_title(f'SIMULATED DATA ({f}): location of the strongest cut per replicate (blue = step present, red = no step)', fontsize=10)
    for c in (16, 46): ax.axvspan(c - 0.5, c + 0.5, color='k', alpha=0.1)
axes[-1].set_xlabel('physical column of the last line before the strongest cut'); axes[-1].set_xlim(0, 55); fig.tight_layout(); fig.savefig('calibration/b3_cut_locations_simulated.png', dpi=110)
