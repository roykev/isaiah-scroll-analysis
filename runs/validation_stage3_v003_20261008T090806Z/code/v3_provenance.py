"""Provenance, runtime record, manifests, integrity check, checksums and the compact review ZIP for v003.
Run from the run directory after the summariser and the report: python code/v3_provenance.py"""
import hashlib, json, os, platform, re, subprocess, sys, time, zipfile
import numpy as np, pandas as pd, scipy, sklearn

RUN = os.path.basename(os.getcwd()); PARENTS = ['validation_stage3_v001_20261008T071144Z', 'validation_stage3_v002_20261008T080424Z']
INPUT_RUNS = ['validation_stage3_v001_20261008T071144Z', 'validation_stage3_v002_20261008T080424Z', 'wikimedia_matched_20261005T150210Z', 'zenodo_isaiah_20261005T142538Z',
              'isaiah_run_20261005T112916Z', 'layout_features_20261008T063718Z', 'followup_validation_20261008T062105Z', 'required_validation_b4_20261006T210729Z']
INPUT_FILES = ['../followup_validation_20261008T062105Z/shape_prediction/p1_fold_losses.csv', '../followup_validation_20261008T062105Z/shape_prediction/p1_summary.csv',
               '../isaiah_run_20261005T112916Z/results/cache/letters_c12.npz', '../required_validation_b4_20261006T210729Z/model_comparison/b4_fold_losses.csv',
               '../wikimedia_matched_20261005T150210Z/results/line_features.csv', '../wikimedia_matched_20261005T150210Z/results/component_features.csv.gz',
               '../zenodo_isaiah_20261005T142538Z/results/line_features.csv', '../zenodo_isaiah_20261005T142538Z/results/component_features.csv.gz',
               '../validation_stage3_v001_20261008T071144Z/comparison_report.md', '../validation_stage3_v002_20261008T080424Z/comparison_report.md']
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
t0 = time.time()

# 1. integrity of the frozen inputs after this run
lines = []
for r in INPUT_RUNS:
    if os.path.exists(f'../{r}/SHA256SUMS.txt'):
        ok = subprocess.run(['sha256sum', '-c', '--quiet', 'SHA256SUMS.txt'], cwd=f'../{r}', capture_output=True, text=True).returncode == 0
        lines.append(f'{r} {"verifies" if ok else "FAILS"}')
    else:
        lines.append(f'{r} no SHA256SUMS.txt (checked by file hashes in input_manifest.csv only)')
open('evidence/integrity_after.txt', 'w').write('\n'.join(lines) + '\n'); print('\n'.join(lines))

# 2. input manifest
pd.DataFrame([dict(path=p, sha256=sha(p), bytes=os.path.getsize(p)) for p in INPUT_FILES if os.path.exists(p)]).to_csv('evidence/input_manifest.csv', index=False)

# 3. runtime record from the external timing log and GNU time files
tim = open('evidence/timings.txt').read()
def gnu(p):
    if not os.path.exists(p) or os.path.getsize(p) == 0: return None
    t = open(p).read(); g = lambda k: re.search(k + r'.*?:\s*([\d:.]+)', t)
    el = g('Elapsed').group(1); parts = [float(x) for x in el.split(':')]; secs = parts[-1] + 60 * parts[-2] + (3600 * parts[-3] if len(parts) == 3 else 0)
    return dict(user_s=float(g('User time').group(1)), system_s=float(g('System time').group(1)), elapsed_s=secs, peak_rss_kb=int(g('Maximum resident').group(1)), exit=int(g('Exit status').group(1)))
stages = {k: gnu(f'evidence/{k}_gnu_time.txt') for k in ['tests', 'pilot', 'cut_interval', 'full', 'full_part2', 'full_part3', 'full_part4']}
full_start = re.search(r'full start (\S+)', tim).group(1); full_end = re.search(r'full end (\S+)', tim); full_end = full_end.group(1) if full_end else None
iso = lambda s: time.mktime(time.strptime(s, '%Y-%m-%dT%H:%M:%SZ'))
runtime = dict(run_id=RUN, timing_log='evidence/timings.txt (UTC, written by the launcher before and after each stage)',
               stages_external_wall_clock={'tests (4 launches; first three failed on test assertions, see tests_log)': '2026-10-08T09:09:59Z to 2026-10-08T09:11:41Z',
                                           'pilot (2 replicates per scenario)': '2026-10-08T09:12:14Z to 2026-10-08T09:12:33Z (18.7 s)',
                                           'cut_interval (concurrent with the full calibration)': '2026-10-08T09:12:33Z to 2026-10-08T09:44:17Z (1904.7 s)',
                                           'full calibration (72,000 replicates, four launches, resumable from the saved table)': f'{full_start} to {full_end} ({(iso(full_end) - iso(full_start)) if full_end else None:.0f} s including the three interruptions)',
                                           'summarise + report + packaging': 'see summarise_log.txt and packaging_seconds below'},
               gnu_time_per_launch=stages, gnu_time_note='GNU time files for the three killed launches of the full calibration are empty (the parent was killed before writing); CPU time for those launches is not recorded. CPU user time for cut_interval (8280 s in 1905 s wall) reflects default BLAS threading.',
               peak_rss_method='GNU time ru_maxrss of the parent process of each launch (largest single process, not a sum over the 16 worker processes)',
               cpu='Intel Core i7-12700F, 12 cores / 20 threads, 32 GB', gpu='not used', workers=16,
               thread_settings='tests, pilot, cut_interval and the first full launch: no thread variables (default OpenBLAS threads; the first full launch oversubscribed the CPU, load average ~90); launches 2-4 of the full calibration: OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1. Results are deterministic per replicate (seeded; determinism verified across worker counts and interrupted resume, calibration/determinism_check.json), so the thread change does not affect the values.',
               interruptions=[l for l in tim.splitlines() if 'interrupted' in l or 'killed' in l],
               python=sys.version, numpy=np.__version__, pandas=pd.__version__, scipy=scipy.__version__, sklearn=sklearn.__version__, platform=platform.platform())
json.dump(runtime, open('evidence/runtime.json', 'w'), indent=1)

# 4. run metadata
code = sorted(f for f in os.listdir('code') if f.endswith('.py'))
meta = dict(run_id=RUN, analysis_version='stage3 v003 (correction of v001 calibration; cut-interval sensitivity)', parent_runs=PARENTS, code_version='not a git repository; snapshot hashes',
            code_sha256={f: sha(f'code/{f}') for f in code}, configuration_sha256=sha('config.json'), plan_sha256=sha('analysis_plan.md'), output_schema_version=1,
            seeds=dict(master_seed=json.load(open('config.json'))['master_seed'], scheme='SHA-256 of "master|scenario_id|feature|replicate" -> 128-bit entropy -> numpy SeedSequence; two spawned children (data, permutations); representation seed 0 (frozen runs)'),
            commands=['python code/test_v3.py', 'python code/v3_calibration.py --pilot', 'python code/v3_cut_interval.py', 'python code/v3_calibration.py --workers 16 (resumable; four launches)', 'python code/v3_summarise.py', 'python code/v3_provenance.py'],
            environment=dict(python=sys.version, platform=platform.platform(), numpy=np.__version__, pandas=pd.__version__, scipy=scipy.__version__, sklearn=sklearn.__version__),
            warnings='not suppressed; see evidence logs', finished_utc=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()))
json.dump(meta, open('evidence/run_metadata.json', 'w'), indent=1)
subprocess.run([sys.executable, '-m', 'pip', 'freeze'], stdout=open('evidence/pip_freeze.txt', 'w'), stderr=subprocess.DEVNULL)

# 5. compressed replicate table for the package
import gzip, shutil
with open('calibration/replicates.csv', 'rb') as fi, gzip.open('calibration/replicates.csv.gz', 'wb', compresslevel=9) as fo: shutil.copyfileobj(fi, fo)  # byte-identical content

# 6. output manifest of the analysis outputs (before packaging files are added)
skip = {'SHA256SUMS.txt', f'{RUN}_review.zip', f'{RUN}_review.zip.sha256'}
files = sorted(os.path.join(d, f)[2:] for d, _, fs in os.walk('.') for f in fs if '__pycache__' not in d and f not in skip and not f.startswith('.'))
pd.DataFrame([dict(path=p, sha256=sha(p), bytes=os.path.getsize(p)) for p in files]).to_csv('evidence/output_manifest.csv', index=False)

# 7. compact review ZIP
pkg = {'START_HERE.md': 'START_HERE.md', 'README.md': 'README.md', 'analysis_plan.md': 'analysis_plan.md', 'comparison_report.md': 'comparison_report.md', 'tables_data_dictionary.md': 'tables_data_dictionary.md', 'code/config.json': 'config.json'}
pkg.update({f'code/{f}': f'code/{f}' for f in code}); pkg['code/pip_freeze.txt'] = 'evidence/pip_freeze.txt'
for f in ['run_metadata.json', 'runtime.json', 'input_manifest.csv', 'output_manifest.csv', 'integrity_before.txt', 'integrity_after.txt', 'timings.txt', 'tests_log.txt', 'pilot_log.txt', 'summarise_log.txt']:
    if os.path.exists(f'evidence/{f}'): pkg[f'provenance/{f}'] = f'evidence/{f}'
for f in ['scenarios.csv', 'calibration_summary.csv', 'step_vs_spline_split_sample.csv', 'dependence_audit.csv', 'nuisance_estimates.json', 'signal_definition.json', 'seed_mapping_sample.csv', 'determinism_check.json', 'replicates.csv.gz', 'replicates_pilot.csv']:
    pkg[f'calibration/{f}'] = f'calibration/{f}'
for f in os.listdir('cut_interval'): pkg[f'cut_interval/{f}'] = f'cut_interval/{f}'
for f in os.listdir('figures'): pkg[f'figures/{f}'] = f'figures/{f}'
open('evidence/OMITTED_FROM_REVIEW.md', 'w').write(f'Omitted from the review ZIP: the uncompressed replicate table (calibration/replicates.csv, identical content to replicates.csv.gz), the full-calibration console logs and GNU time files (progress lines only; no warnings), the determinism scratch outputs (calibration/_determinism/) and signal_directions.npz (reproducible from the seeds). Full archive: runs/{RUN}/. Not independently executable without the frozen parent runs listed in provenance/input_manifest.csv.\n')
pkg['provenance/OMITTED_FROM_REVIEW.md'] = 'evidence/OMITTED_FROM_REVIEW.md'
man = ''.join(f'{sha(src)}  {dst}\n' for dst, src in sorted(pkg.items())); open('evidence/PACKAGE_SHA256SUMS.txt', 'w').write(man); pkg['provenance/PACKAGE_SHA256SUMS.txt'] = 'evidence/PACKAGE_SHA256SUMS.txt'
zname = f'{RUN}_review.zip'
with zipfile.ZipFile(zname, 'w', zipfile.ZIP_DEFLATED, compresslevel=9) as z:
    for dst, src in sorted(pkg.items()): z.write(src, f'{RUN}/{dst}')
with zipfile.ZipFile(zname) as z:
    assert z.testzip() is None; names = set(z.namelist())
    for dst, src in pkg.items():
        assert f'{RUN}/{dst}' in names and hashlib.sha256(z.read(f'{RUN}/{dst}')).hexdigest() == sha(src), dst
zsha = sha(zname); open(zname + '.sha256', 'w').write(f'{zsha}  {zname}\n')
open('evidence/runtime_packaging.txt', 'w').write(f'packaging seconds: {time.time() - t0:.0f}\n')
# 8. run checksums over everything except the ZIP, its sha file and the checksum file itself
files = sorted(os.path.join(d, f)[2:] for d, _, fs in os.walk('.') for f in fs if '__pycache__' not in d and f not in skip and not f.startswith('.'))
open('SHA256SUMS.txt', 'w').write(''.join(f'{sha(p)}  ./{p}\n' for p in files))
print(f'ZIP {zname} {os.path.getsize(zname)/1e6:.2f} MB sha256 {zsha}; {len(pkg)} files; package validated')
