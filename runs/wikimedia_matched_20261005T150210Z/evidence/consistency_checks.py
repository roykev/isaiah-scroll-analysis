"""Consistency checks for the matched-column run. Reads only; writes results/consistency_checks.json."""
import json, os, hashlib, numpy as np, pandas as pd
run = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); r = lambda n: pd.read_csv(os.path.join(run, 'results', n))
checks = []
def check(name, ok, detail=''):
    checks.append(dict(check=name, passed=bool(ok), detail=str(detail))); print(('PASS  ' if ok else 'FAIL  ') + name, '|', str(detail)[:150])
t = json.load(open(os.path.join(run, 'evidence', 'timing_and_exit_status.json'))); log = open(os.path.join(run, 'evidence', 'console_log.txt')).read()
check('exit status 0, run reached the end, no warnings in the log', t['exit_status'] == 0 and 'done' in log and 'arning' not in log)
lines, comp = r('line_features.csv'), r('component_features.csv.gz')
cols = sorted(lines['physical_column'].unique())
check('fitted columns are 1-54 without 16 and 46; physical numbers kept', cols == [c for c in range(1, 55) if c not in (16, 46)], f'{len(cols)} columns')
check('excluded columns appear in no table and no fit', r('fitted_object_exclusion_audit.csv')['rows_from_excluded_columns'].sum() == 0)
ident = r('raw_measurement_identity_audit.csv')
check('raw measurements equal the full run for every column', ident['positions_identical'].all() and (ident['retained_now'] == ident['retained_in_full_run']).all(), f"{int(ident['retained_now'].sum())} components")
check('retained counts reconcile: full run minus the two excluded columns', len(comp) == ident[ident['kept_in_matched_run']]['retained_now'].sum() and lines['n_components'].sum() == len(comp), len(comp))
check('adapter reproduces the full run scan maxima on 54 columns', r('adapter_check_on_54_columns.csv')['equal'].all())
curves, summary = r('cut_curves.csv'), r('cut_summary.csv'); ok = True
for f, g in curves.groupby('feature'):
    s = summary[(summary['feature'] == f) & (summary['unit_lines'] == 1)].iloc[0]; b = g.loc[g['F_like'].idxmax()]
    ok &= np.isclose(b['F_like'], s['F_like_max']) and (b['left_column'], b['left_line'], b['right_column'], b['right_line']) == (s['left_column'], s['left_line'], s['right_column'], s['right_line'])
    ok &= sorted(set(zip(g[g['bridges_missing_columns']]['left_column'], g[g['bridges_missing_columns']]['right_column']))) == [(15, 17), (45, 47)]
    ok &= bool((g['right_line'][g['left_column'] == g['right_column']] == g['left_line'][g['left_column'] == g['right_column']] + 1).all())
check('cut indexing: summary = curve maximum; left is the last line before the cut, right the first after; gaps 15|17 and 45|47 labelled', ok)
tests, null = r('permutation_tests.csv'), r('permutation_null.csv'); ok = len(tests) == 6
for x in tests.itertuples():
    v = null[(null['feature'] == x.feature) & (null['blocks'] == x.blocks)]['max_F_like']; e = int((v >= x.observed_F_like_max).sum())
    ok &= len(v) == 10000 and e == x.n_exceedances and np.isclose(x.p_raw, (e + 1) / 10001)
check('six permutation tests; p-values recompute from stored null maxima', ok, tests[['feature', 'blocks', 'n_exceedances']].values.tolist())
check('bootstrap: 1,000 resamples per feature and scheme', (r('bootstrap_positions.csv').groupby(['feature', 'scheme']).size() == 1000).all())
ok = True
for n in ('held_out_snippet_metrics.csv', 'held_out_snippet_metrics_by_column.csv'):
    m = r(n); amb = m['n_ambiguous'] if 'n_ambiguous' in m else np.where(m['ambiguous'], m['n_candidate_snippets'], 0); ev = m['n_evaluated'] > 0
    ok &= bool((m['n_correct'] <= m['n_evaluated']).all() and (m['n_evaluated'] + amb == m['n_candidate_snippets']).all() and np.allclose(m.loc[ev, 'agreement'], m.loc[ev, 'n_correct'] / m.loc[ev, 'n_evaluated']) and m.loc[~ev, 'agreement'].isna().all())
check('agreement counts reconcile; ambiguous folds are in coverage, not in agreement', ok)
f = r('held_out_folds.csv'); a = f[f['reference_side'].isna()]
check('reference sides from the training bracket only', ((a['left_training_line'] < a['held_out_first_line']) & (a['held_out_last_line'] < a['right_training_line'])).all(), f'{len(a)} ambiguous of {len(f)} folds')
check('no held-out component in any fold fit', r('held_out_audit.csv')['n_held_out_components_used'].sum() == 0, f"{len(r('held_out_audit.csv'))} fits")
json.dump(dict(all_passed=all(c['passed'] for c in checks), checks=checks), open(os.path.join(run, 'results', 'consistency_checks.json'), 'w'), indent=1)
print('ALL PASSED' if all(c['passed'] for c in checks) else 'SOME FAILED')
