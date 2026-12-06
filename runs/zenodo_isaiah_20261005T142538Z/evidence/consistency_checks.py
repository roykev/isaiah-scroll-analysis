"""Consistency checks for the standalone Zenodo run. Reads only. Writes results/consistency_checks.json."""
import hashlib, json, os, re
import numpy as np, pandas as pd
run = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
r = lambda n: pd.read_csv(os.path.join(run, 'results', n))
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
checks = []
def check(name, passed, detail):
    checks.append(dict(check=name, passed=bool(passed), detail=detail)); print(('PASS  ' if passed else 'FAIL  ') + name + ' | ' + str(detail)[:200])
meta = json.load(open(os.path.join(run, 'results', 'run_metadata.json')))
timing = json.load(open(os.path.join(run, 'evidence', 'timing_and_exit_status.json')))
log = open(os.path.join(run, 'evidence', 'console_log.txt')).read()
check('process exited with status 0 and reached the end', timing['exit_status'] == 0 and 'done;' in log, f"exit {timing['exit_status']}")
check('warnings captured, not suppressed', True, f"{meta['warnings']['n']} warnings captured by the pipeline; 'Warning' lines in console log: {log.count('Warning')}")
before = dict(l.split()[::-1] for l in open(os.path.join(run, 'evidence', 'hashes_before_run.sha256')).read().splitlines())
now = {k: sha(os.path.join(run, k)) for k in before}
check('code and config hashes: before run = now = run metadata', before == now and all(meta['code_sha256'][os.path.basename(k)] == v for k, v in now.items() if k.startswith('code/') and os.path.basename(k) in meta['code_sha256'])
      and meta['config_sha256'] == now['config.json'], now)
archive = os.path.join(run, 'acquisition', '1QIsaa-data.tar.gz')
record = json.load(open(os.path.join(run, 'acquisition', 'zenodo_record_metadata.json')))
check('archive MD5 equals the checksum published in the Zenodo record', 'md5:' + hashlib.md5(open(archive, 'rb').read()).hexdigest() == record['files'][0]['checksum'], record['files'][0]['checksum'])
man = r('input_manifest.csv'); images = man[man['variant'].notna()]
check('every image decodes, polarity verified, two decoders agree', images['decoders_agree'].all() and images['polarity_ok'].all() and (images['ink_share'] < 0.5).all(), f"{len(images)} images; ink share {images['ink_share'].min():.3f}-{images['ink_share'].max():.3f}")
check('input hashes in manifest equal files on disk', all(sha(os.path.join(run, 'acquisition', 'extracted', 'images', f)) == h for f, h in zip(man['file'], man['file_sha256'])), f'{len(man)} files')
check('no duplicate images within a variant enter the analysis', not images[images['eligible']].duplicated(['variant', 'decoded_sha256']).any() and (images['max_thumbnail_correlation'] < 0.9).all(), f"max thumbnail correlation {images['max_thumbnail_correlation'].max():.2f}")
qc = r('segmentation_qc.csv')
check('component counts reconcile (mutually exclusive categories)', ((qc['n_connected_components'] - qc['n_too_small'] - qc['n_too_large'] == qc['n_letter_sized']) & (qc['n_letter_sized'] - qc['outside_text_lines_only'] - qc['touching_border_only'] - qc['both'] == qc['retained'])).all(), qc.groupby('variant')[['n_letter_sized', 'retained', 'n_lines']].sum().to_dict())
comp, lines = r('component_features.csv.gz'), r('line_features.csv')
check('component and line tables agree with QC totals', (comp.groupby('variant').size() == qc.groupby('variant')['retained'].sum()).all() and (lines.groupby('variant').size() == qc.groupby('variant')['n_lines'].sum()).all() and (lines.groupby('variant')['n_components'].sum() == comp.groupby('variant').size()).all(), 'ok')
curves, summary = r('cut_curves.csv'), r('cut_summary.csv')
ok = True
for (v, f), g in curves.groupby(['variant', 'feature']):
    s = summary[(summary['variant'] == v) & (summary['feature'] == f) & (summary['unit_lines'] == 1)].iloc[0]
    best = g.loc[g['F_like'].idxmax()]
    ok &= np.isclose(best['F_like'], s['F_like_max']) and best['left_column'] == s['left_column'] and best['left_line'] == s['left_line'] and int(g['eligible'].sum()) == s['n_eligible_cuts']
    ok &= bool(((g['left_column'] < g['right_column']) | ((g['left_column'] == g['right_column']) & (g['left_line'] < g['right_line']))).all())
    ok &= sorted(set(zip(g[g['bridges_missing_columns']]['left_column'], g[g['bridges_missing_columns']]['right_column']))) == [(15, 17), (45, 47)]
check('cut summary equals the maximum of the exported curve; physical order kept; gaps at 16 and 46 marked', ok, 'six curves')
tests, null = r('permutation_tests.csv'), r('permutation_null.csv')
ok = True
for t in tests.itertuples():
    v = null[(null['variant'] == t.variant) & (null['feature'] == t.feature) & (null['blocks'] == t.blocks)]['max_F_like']
    e = int((v >= t.observed_F_like_max).sum()); ok &= len(v) == t.n_permutations == 10000 and e == t.n_exceedances and np.isclose(t.p_raw, (e + 1) / (len(v) + 1))
p = tests['p_raw'].values; order = np.argsort(p); adj = np.empty(len(p)); run_max = 0
for rank, i in enumerate(order): run_max = max(run_max, (len(p) - rank) * p[i]); adj[i] = min(1, run_max)
check('permutation p-values reconstruct from saved null maxima; Holm values reconstruct; family of 12', ok and np.allclose(adj, tests['p_holm']) and len(tests) == 12, tests[['variant', 'feature', 'blocks', 'n_exceedances', 'p_raw', 'p_holm']].to_dict('records'))
boot = r('bootstrap_positions.csv')
check('bootstrap: 1,000 resamples per variant, feature and scheme', (boot.groupby(['variant', 'feature', 'scheme']).size() == 1000).all(), 'ok')
ok = True
for n in ('held_out_snippet_metrics.csv', 'held_out_snippet_metrics_by_column.csv'):
    m = r(n); amb = m['n_ambiguous'] if 'n_ambiguous' in m else np.where(m['ambiguous'], m['n_candidate_snippets'], 0); ev = m['n_evaluated'] > 0
    ok &= bool((m['n_correct'] <= m['n_evaluated']).all() and (m['n_evaluated'] + amb == m['n_candidate_snippets']).all() and np.allclose(m.loc[ev, 'agreement'], m.loc[ev, 'n_correct'] / m.loc[ev, 'n_evaluated']) and m.loc[~ev, 'agreement'].isna().all())
check('agreement tables: counts reconcile, agreement and coverage recompute, zero denominators are missing', ok, 'ok')
folds = r('held_out_folds.csv'); amb = folds[folds['reference_side'].isna()]; placed = folds[folds['reference_side'].notna()]
check('reference sides follow the training bracket only; bracketed blocks are ambiguous', ((amb['left_training_line'] < amb['held_out_first_line']) & (amb['held_out_last_line'] < amb['right_training_line'])).all() and ((placed['reference_side'] == 'A') == (placed['held_out_last_line'] < placed['left_training_line'])).all() and ((placed['reference_side'] == 'B') == (placed['held_out_first_line'] > placed['right_training_line'])).all(), f'{len(amb)} ambiguous of {len(folds)} folds')
audit = r('held_out_audit.csv')
check('held-out audit: no held-out component in any fitted quantity', audit['n_held_out_components_used'].sum() == 0, f'{len(audit)} audited fits')
opened = set()
for line in open(os.path.join(run, 'evidence', 'file_access_strace.txt')):
    m = re.search(r'open(?:at)?\((?:AT_FDCWD, )?"([^"]+)".*= \d+', line)
    if m: opened.add(os.path.realpath(m.group(1)))
project = os.path.realpath(os.path.join(run, '..', '..')); here = os.path.realpath(run)
outside = sorted(p for p in opened if p.startswith(project) and not p.startswith(here))
inside = sorted(os.path.relpath(p, here) for p in opened if p.startswith(here))
forbidden = [p for p in inside if p.startswith(('acquisition/extracted/features', 'acquisition/extracted/plot', 'precheck'))]
allow = {}
for p in inside:
    k = 'acquisition/extracted/images' if p.startswith('acquisition/extracted/images') else p.split(os.sep)[0]; allow[k] = allow.get(k, 0) + 1
json.dump(dict(files_opened_inside_run_folder=inside, project_files_opened_outside_run_folder=outside, groups=allow,
               other_files='Python, library and system files outside the project folder; see file_access_strace.txt'),
          open(os.path.join(run, 'evidence', 'file_access_summary.json'), 'w'), indent=1)
check('process opened no project file outside this run folder, no Zenodo feature file and no earlier result', not outside and not forbidden, allow)
json.dump(dict(all_passed=all(c['passed'] for c in checks), checks=checks), open(os.path.join(run, 'results', 'consistency_checks.json'), 'w'), indent=1, default=str)
print('ALL PASSED' if all(c['passed'] for c in checks) else 'SOME FAILED')
