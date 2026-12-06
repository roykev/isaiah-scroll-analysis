"""
Completion and internal-consistency checks for this run (procedure, section 6). Reads only; changes nothing in
results/. Writes evidence/consistency_checks.json and prints one line per check.
Optional argument: a previous v4 output folder, to compare result tables with.
"""
import hashlib, json, os, sys

import numpy as np
import pandas as pd

run = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
res = lambda name: os.path.join(run, 'results', name)
ev = lambda name: os.path.join(run, 'evidence', name)
checks = []


def sha(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


def check(name, passed, detail):
    checks.append(dict(check=name, passed=bool(passed), detail=detail))
    print(('PASS  ' if passed else 'FAIL  ') + name + ' | ' + str(detail))


meta = json.load(open(res('run_metadata.json')))
timing = json.load(open(ev('timing_and_exit_status.json')))
log = open(ev('console_log.txt')).read()

# 1 exit status and log
suspicious = [l for l in log.splitlines() if any(w in l for w in ('Traceback', 'Error', 'Warning', 'warning'))]
stages = [s['stage'].split(':')[0] for s in meta['stage_timings']]
check('python exited successfully; log has no errors or warnings; all stages ran',
      timing['exit_status'] == 0 and not suspicious and 'done; outputs in' in log and len(stages) == 11,
      f"exit status {timing['exit_status']}; {len(suspicious)} suspicious log lines; {len(stages)} stages; "
      "Python warnings were suppressed on the console with -W ignore")

# 2 script hashes
read_hashes = lambda f: {l.split()[1].replace('code/', ''): l.split()[0] for l in open(ev(f)).read().splitlines()}
before, after = read_hashes('script_hashes_before_run.sha256'), read_hashes('script_hashes_after_run.sha256')
now = {n: sha(os.path.join(run, 'code', n)) for n in before}
check('script hashes: before run = after run = now = run_metadata', before == after == now == meta['scripts_sha256'], before)

# 3 input hash
image_hash = sha(os.path.join(run, 'input', 'Great_Isaiah_Scroll.jpg'))
expected = '093dee0b11bfff857edd495d7ba702ea168b81cc6d5de409dee614d01041d0a2'
check('input image hash = run_metadata = verified Wikimedia hash', image_hash == meta['image_sha256'] == expected, image_hash)
check('run used the image in input/', os.path.samefile(meta['paths']['image'], os.path.join(run, 'input', 'Great_Isaiah_Scroll.jpg')), meta['paths']['image'])

# 4 crops
crops = sorted(f for f in os.listdir(os.path.join(run, 'columns')) if f.endswith('.png'))
crop_hashes = {f: sha(os.path.join(run, 'columns', f)) for f in crops}
check('54 crops; hashes equal those recorded by the pipeline', len(crops) == 54 and crop_hashes == meta['crops_sha256'], f'{len(crops)} crops')

# 5 clean scope
import time, calendar
start = calendar.timegm(time.strptime(timing['start_utc'], '%Y-%m-%dT%H:%M:%SZ'))
regenerated = all(os.path.getmtime(os.path.join(run, 'columns', f)) >= start for f in crops)
check('clean scope: crops regenerated during this run; no feature cache reused',
      regenerated and not any(c['cache_hit'] for c in meta['caches']) and meta['run_kind'].startswith('clean')
      and 'נוצרו 54' in log,
      f"{len(meta['caches'])} caches, all misses: {[c['reason'] for c in meta['caches']]}; run_kind: {meta['run_kind']}")

# 6 permutation, bootstrap, seed
cfg = meta['configuration']
tests = pd.read_csv(res('permutation_tests.csv'))
null = pd.read_csv(res('permutation_null.csv'))
boot = pd.read_csv(res('bootstrap_cuts.csv'))
sim = pd.read_csv(res('thickness_simulation.csv'))
further = pd.read_csv(res('further_cuts.csv'))
main_ok = (tests['n_permutations'] == cfg['n_permutations']).all() and (null.groupby(['feature', 'blocks']).size() == cfg['n_permutations']).all()
boot_ok = (boot.groupby(['feature', 'scheme']).size() == cfg['n_bootstrap']).all()
small_min_p = 1 / (cfg['n_permutations_small'] + 1)
small_ok = np.isclose(further['p'].min(), small_min_p) and np.isclose(sim['p_columns_of_F_max_before'].min(), small_min_p)
check('permutation and bootstrap counts and seed match the configuration',
      main_ok and boot_ok and small_ok and meta['seed'] == 0 and not meta['fast_mode']
      and (cfg['n_permutations'], cfg['n_permutations_small'], cfg['n_bootstrap']) == (10000, 2000, 1000),
      f"main scans {cfg['n_permutations']} permutations (8 tests); further cuts and simulation scans {cfg['n_permutations_small']}; "
      f"bootstrap {cfg['n_bootstrap']} per feature and scheme; seed {meta['seed']}")

# 7 components
acc = pd.read_csv(res('component_accounting.csv'))
recon = (acc['total_extracted'] - acc['outside_text_lines_only'] - acc['clipped_at_border_only'] - acc['both'] == acc['retained']).all()
total = acc[acc['column'] == 'all'].iloc[0]
per_col = acc[acc['column'] != 'all'].drop(columns='column').sum()
check('component totals reconcile with mutually exclusive categories, overall and per column',
      recon and (per_col == total.drop('column').astype(int)).all(), total.drop('column').to_dict())

# 8-9 accuracy tables
details, ok_counts, ok_recompute, ok_zero = [], True, True, True
for f in ('column_held_out_window_accuracy.csv', 'sheet_held_out_snippet_accuracy.csv',
          'column_held_out_window_accuracy_by_column.csv', 'sheet_held_out_snippet_accuracy_by_column.csv'):
    t = pd.read_csv(res(f))
    ambiguous = t['n_ambiguous'] if 'n_ambiguous' in t else np.where(t['ambiguous'], t['n_candidate_snippets'], 0)
    ok_counts &= bool((t['n_correct'] <= t['n_evaluated']).all() and (t['n_evaluated'] + ambiguous == t['n_candidate_snippets']).all())
    evaluated = t['n_evaluated'] > 0
    ok_recompute &= bool(np.allclose(t.loc[evaluated, 'accuracy'], t.loc[evaluated, 'n_correct'] / t.loc[evaluated, 'n_evaluated']))
    if 'coverage' in t:
        ok_recompute &= bool(np.allclose(t['coverage'], t['n_evaluated'] / t['n_candidate_snippets']))
    ok_zero &= bool(t.loc[~evaluated, 'accuracy'].isna().all())
    details.append(f"{f}: {len(t)} rows, {int((~evaluated).sum())} with nothing evaluated")
check('accuracy tables: n_correct <= n_evaluated and n_evaluated + n_ambiguous = n_candidate_snippets', ok_counts, details)
check('accuracy and coverage recompute from counts; zero-denominator rows are missing, not zero', ok_recompute and ok_zero, details)

# 10 audit
audit = pd.read_csv(res('held_out_audit.csv'))
check('held-out audit: no held-out component entered a fitted quantity', audit['n_held_out_components_used'].sum() == 0,
      f"{len(audit)} audited fits; supplements, does not replace, reading the code")

# 11 permutation p-values
ok_p = True
for _, t in tests.iterrows():
    values = null[(null['feature'] == t['feature']) & (null['blocks'] == t['blocks'])]['max_F_like']
    exceed = int((values >= t['observed_F_like_max']).sum())
    ok_p &= exceed == t['n_exceedances'] and np.isclose(t['p'], (exceed + 1) / (len(values) + 1))
check('permutation p-values recompute from saved null maxima and exceedance counts', ok_p,
      tests[['feature', 'blocks', 'n_exceedances', 'p']].to_dict('records'))

# 12 summary against tables
summary = json.load(open(res('line_level_v4_summary.json')))
by_window = pd.read_csv(res('cut_by_window.csv'))
col_acc = pd.read_csv(res('column_held_out_window_accuracy.csv'))
sheet_acc = pd.read_csv(res('sheet_held_out_snippet_accuracy.csv'))
curves = pd.read_csv(res('cut_scan_curves.csv'))
ok_s = summary['components'] == {k: int(v) for k, v in total.drop('column').items()}
for name, s in summary['full_data_scan'].items():
    row = by_window[(by_window['feature'] == name) & (by_window['window_lines'] == 1)].iloc[0]
    ok_s &= np.isclose(s['strongest_cut']['F'], row['F']) and s['strongest_cut']['after_column'] == row['after_column']
    ok_s &= np.isclose(curves[f'F_like_{name}'].max(), row['F'])
    for blocks in ('columns', 'sheets'):
        t = tests[(tests['feature'] == name) & (tests['blocks'] == blocks)].iloc[0]
        ok_s &= s['permutation'][blocks]['n_exceedances'] == t['n_exceedances'] and np.isclose(s['permutation'][blocks]['p'], t['p'])
    table_rows = col_acc[col_acc['feature'] == name].set_index('window_lines')
    for r in summary['column_held_out']['window_accuracy'][name]:
        ok_s &= r['n_correct'] == table_rows.loc[r['window_lines'], 'n_correct']
ok_s &= len(summary['sheet_held_out']['snippet_accuracy']) == len(sheet_acc)
letters = pd.read_csv(res('letter_features.csv.gz'))
cut = summary['full_data_scan']['shape_raw']['strongest_cut']['after_column']
split = summary['stroke_width_split']['whole_columns']['relative']
ok_s &= np.allclose(split, [letters[letters['column'] <= cut]['stroke_rel'].mean(), letters[letters['column'] > cut]['stroke_rel'].mean()])
simulated = sim[sim['row_type'] == 'simulation']
ok_sim = bool(np.allclose(simulated['F_at_boundary_difference'], simulated['F_at_boundary_after'] - simulated['F_at_boundary_before'])
              and (sim['F_at_boundary_before'] <= sim['F_max_before'] + 1e-9).all()
              and (simulated['F_at_boundary_after'] <= simulated['F_max_after'] + 1e-9).all())
check('summary values match their tables; simulation boundary and maximum statistics are distinct and consistent',
      ok_s and ok_sim, 'strongest cuts, permutation counts, accuracy counts, component totals, stroke-width split; '
      'boundary value never exceeds the maximum of its scan; difference = after - before')

# 13 manifest
manifest = json.load(open(res('MANIFEST.json')))
missing, unreadable = [], []
for name, entry in manifest.items():
    path = res(name)
    if not os.path.exists(path):
        missing.append(name)
        continue
    try:
        if name.endswith('.json'):
            json.load(open(path))
            if 'NaN' in open(path).read():
                unreadable.append(name + ' (NaN literal)')
        elif name.endswith('.csv') or name.endswith('.csv.gz'):
            frame = pd.read_csv(path)
            if len(frame) != entry['rows'] or list(frame.columns) != entry['columns']:
                unreadable.append(name + ' (rows or columns differ from manifest)')
        elif name.endswith('.npz'):
            np.load(path).files
    except Exception as e:
        unreadable.append(f'{name}: {e}')
plots = os.listdir(res('plots'))
overlays = os.listdir(res('plots/line_overlays'))
unlisted = [f for f in os.listdir(os.path.join(run, 'results')) if f not in manifest and f not in ('plots', 'cache')]
check('every artifact in the output manifest exists and is readable', not missing and not unreadable and len(overlays) == 54,
      f"{len(manifest)} entries; missing {missing}; unreadable {unreadable}; {len(plots) - 1} figures and {len(overlays)} overlays; "
      f"files not listed in the manifest: {unlisted}")

# comparison with a previous v4 run (information, not a criterion)
comparison = None
if len(sys.argv) > 1 and os.path.isdir(sys.argv[1]):
    previous, same, different = sys.argv[1], [], []
    for name in sorted(manifest):
        if name.endswith('.csv') or name.endswith('.csv.gz'):
            other = os.path.join(previous, name)
            if os.path.exists(other):
                (same if pd.read_csv(res(name)).equals(pd.read_csv(other)) else different).append(name)
    prev_meta = json.load(open(os.path.join(previous, 'run_metadata.json')))
    comparison = dict(previous_run=previous, previous_finished=prev_meta['finished'],
                      previous_scripts_sha256=prev_meta['scripts_sha256'], scripts_identical=prev_meta['scripts_sha256'] == meta['scripts_sha256'],
                      crops_identical=prev_meta['crops_sha256'] == meta['crops_sha256'],
                      tables_identical=same, tables_different=different,
                      previous_total_seconds=prev_meta['total_seconds'], this_total_seconds=meta['total_seconds'])
    print(f"INFO  compared with {previous}: {len(same)} tables identical, {len(different)} different {different}; "
          f"scripts identical {comparison['scripts_identical']}; crops identical {comparison['crops_identical']}")

json.dump(dict(all_passed=all(c['passed'] for c in checks), checks=checks, comparison_with_previous_run=comparison,
               internal_timer_seconds=meta['total_seconds'], external_wall_clock_seconds=timing['wall_clock_seconds_monotonic']),
          open(ev('consistency_checks.json'), 'w'), indent=1, default=str)
print('ALL PASSED' if all(c['passed'] for c in checks) else 'SOME CHECKS FAILED')
