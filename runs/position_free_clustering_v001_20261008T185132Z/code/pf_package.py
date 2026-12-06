"""Finalise provenance: integrity after, metadata update, runtime, manifest.sha256, review ZIP."""
import hashlib, json, os, re, subprocess, time, zipfile
RUN = os.path.basename(os.getcwd()); sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
lines = []
for r in ['wikimedia_matched_20261005T150210Z', 'zenodo_isaiah_20261005T142538Z', 'isaiah_run_20261005T112916Z']:
    ok = subprocess.run(['sha256sum', '-c', '--quiet', 'SHA256SUMS.txt'], cwd=f'../{r}', capture_output=True).returncode == 0; lines.append(f'{r} {"verifies" if ok else "FAILS"}')
man = [l.strip().split(',') for l in open('evidence/input_manifest.csv').read().strip().splitlines()[1:]]
lines += [f'{p} {"unchanged" if sha(p if p.startswith("../") else "../" + p) == h else "CHANGED"}' for p, h in man]
open('evidence/integrity_after.txt', 'w').write('\n'.join(lines) + '\n'); print('\n'.join(lines))
t = open('evidence/gnu_time.txt').read(); g = lambda k: re.search(k + r'.*?:\s*([\d:.]+)', t).group(1)
meta = json.load(open('run_metadata.json'))
meta['code_sha256'] = {f: sha(f'code/{f}') for f in sorted(os.listdir('code')) if f.endswith('.py')}
meta['plan_sha256_at_execution'] = meta.pop('plan_sha256'); meta['plan_sha256_final_with_deviations'] = sha('analysis_plan.md')
meta['runtime'] = dict(timings_utc=open('evidence/timings.txt').read().strip().splitlines(), gnu_time_user_s=float(g('User time')), gnu_time_system_s=float(g('System time')), gnu_time_elapsed=g('Elapsed'), peak_rss_kb=int(g('Maximum resident')), peak_rss_method='GNU time ru_maxrss of the single analysis process (no multiprocessing used)', cpu='Intel Core i7-12700F, 12 cores / 20 threads, 32 GB RAM', os=open('/etc/os-release').read().split('PRETTY_NAME=')[1].split('\n')[0].strip('"'), gpu='not used')
meta['postfit_diagnostics'] = 'code/pf_postfit_diagnostics.py run after the main script on tables/line_assignments.csv (plan deviation 2)'
json.dump(meta, open('run_metadata.json', 'w'), indent=1)
subprocess.run(['/home/roy/FS/miniconda3/bin/python', '-m', 'pip', 'freeze'], stdout=open('evidence/pip_freeze.txt', 'w'), stderr=subprocess.DEVNULL)
skip = {'manifest.sha256', f'{RUN}_review.zip', f'{RUN}_review.zip.sha256'}
files = sorted(os.path.join(d, f)[2:] for d, _, fs in os.walk('.') for f in fs if '__pycache__' not in d and f not in skip)
open('manifest.sha256', 'w').write(''.join(f'{sha(p)}  {p}\n' for p in files))
pkg = [p for p in files if p.split('/')[0] in ('code', 'tables', 'figures', 'checks') or p in ('README.md', 'analysis_plan.md', 'comparison_report.md', 'run_metadata.json', 'config.json', 'manifest.sha256', 'evidence/input_manifest.csv', 'evidence/integrity_before.txt', 'evidence/integrity_after.txt', 'evidence/timings.txt', 'evidence/console_log.txt', 'evidence/gnu_time.txt', 'evidence/pip_freeze.txt')] + ['manifest.sha256']
open('evidence/EXCLUDED_FROM_REVIEW.md', 'w').write('Excluded from the review ZIP: nothing from this run except __pycache__. Reproducibility dependencies not included (frozen runs, with hashes in evidence/input_manifest.csv): the Wikimedia descriptor cache isaiah_run_20261005T112916Z/results/cache/letters_c12.npz (a59b9835…), the Zenodo local imagery under zenodo_isaiah_20261005T142538Z/acquisition/extracted/images (dataset terms forbid redistribution; the re-extracted measurements were verified against the frozen component table c90f24e2…), and the frozen line/component/cut tables of both source runs.\n'); pkg.append('evidence/EXCLUDED_FROM_REVIEW.md')
z = f'{RUN}_review.zip'
with zipfile.ZipFile(z, 'w', zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
    for p in sorted(set(pkg)): zf.write(p, f'{RUN}/{p}')
with zipfile.ZipFile(z) as zf: assert zf.testzip() is None; n = len(zf.namelist())
open(z + '.sha256', 'w').write(f'{sha(z)}  {z}\n'); print(f'ZIP {z} {os.path.getsize(z)/1e6:.2f} MB, {n} files, sha256 {sha(z)}')
