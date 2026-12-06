import hashlib, json, os, subprocess, zipfile
RUN = os.path.basename(os.getcwd()); sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
lines = []
for r in ['wikimedia_matched_20261005T150210Z', 'zenodo_isaiah_20261005T142538Z', 'isaiah_run_20261005T112916Z']:
    ok = subprocess.run(['sha256sum', '-c', '--quiet', 'SHA256SUMS.txt'], cwd=f'../{r}', capture_output=True).returncode == 0; lines.append(f'{r} {"verifies" if ok else "FAILS"}')
man = [l.strip().split(',') for l in open('evidence/input_manifest.csv').read().strip().splitlines()[1:]]
lines += [f'{p} {"unchanged" if sha(p) == h else "CHANGED"}' for p, h in man]
open('evidence/integrity_after.txt', 'w').write('\n'.join(lines) + '\n'); print('\n'.join(lines))
meta = json.load(open('run_metadata.json')); meta['code_sha256'] = {f: sha(f'code/{f}') for f in sorted(os.listdir('code')) if f.endswith('.py')}; meta['plan_sha256_final_with_deviations'] = sha('analysis_plan.md')
meta['runtime'] = dict(timings=open('evidence/timings.txt').read().strip().splitlines(), gnu_time=[l.strip() for l in open('evidence/gnu_time.txt') if any(k in l for k in ('Elapsed', 'Maximum resident', 'User time', 'System time'))], peak_rss_method='GNU time ru_maxrss, single process', cpu='Intel Core i7-12700F, 12 cores / 20 threads, 32 GB RAM')
json.dump(meta, open('run_metadata.json', 'w'), indent=1)
skip = {'manifest.sha256', f'{RUN}_review.zip', f'{RUN}_review.zip.sha256'}
files = sorted(os.path.join(d, f)[2:] for d, _, fs in os.walk('.') for f in fs if '__pycache__' not in d and f not in skip)
open('manifest.sha256', 'w').write(''.join(f'{sha(p)}  {p}\n' for p in files))
z = f'{RUN}_review.zip'
with zipfile.ZipFile(z, 'w', zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
    for p in files + ['manifest.sha256']: zf.write(p, f'{RUN}/{p}')
with zipfile.ZipFile(z) as zf: assert zf.testzip() is None; n = len(zf.namelist())
open(z + '.sha256', 'w').write(f'{sha(z)}  {z}\n'); print(f'ZIP {z} {os.path.getsize(z)/1e6:.2f} MB, {n} files, sha256 {sha(z)}')
