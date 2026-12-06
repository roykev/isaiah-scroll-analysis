"""Within-line autocorrelation of component width and local-background-adjusted ink darkness (six preselected columns, Wikimedia full run).
Run from this folder (parent runs at ../): OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 python code/component_acf.py"""
import sys; sys.dont_write_bytecode = True
import hashlib, json, os, platform, resource, time
T0w, T0c, START = time.perf_counter(), time.process_time(), time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())
import numpy as np, pandas as pd, cv2, scipy, matplotlib
from skimage.morphology import skeletonize
matplotlib.use('Agg'); import matplotlib.pyplot as plt

R = '../isaiah_run_20261005T112916Z'; COLS = [9 * i - 4 for i in range(1, 7)]; LAGS = np.arange(1, 16); NPERM = 999; MASTER = 20261011
RING, HALO, MIN_RING = 8, 2, 30
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
CHECKS, STAGES = {}, []
def check(name, ok, detail=''):
    CHECKS[name] = dict(passed=bool(ok), detail=str(detail)); print(f'[check] {"PASS" if ok else "FAIL"} {name} {detail}', flush=True)
    if not ok: raise SystemExit(f'check failed: {name}')
def stage(name, t):
    STAGES.append(dict(stage=name, wall_s=round(time.perf_counter() - t[0], 3), cpu_s=round(time.process_time() - t[1], 3))); print('[stage]', STAGES[-1], flush=True)
    return (time.perf_counter(), time.process_time())
INPUTS = {'letter_features': f'{R}/results/letter_features.csv.gz', 'scroll_lines.py': f'{R}/code/scroll_lines.py', 'cache_signature_source': f'{R}/results/cache/letters_c12.npz',
          **{f'crop_col_{c:02d}': f'{R}/columns/col_{c:02d}.png' for c in COLS}}
def manifest(tag):
    df = pd.DataFrame([dict(role=k, path='runs/' + v[3:], bytes=os.path.getsize(v), sha256=sha(v)) for k, v in INPUTS.items()]); df.to_csv(f'evidence/input_manifest_{tag}.csv', index=False); return df
t = (time.perf_counter(), time.process_time()); MB = manifest('before')
sig = json.loads(str(np.load(INPUTS['cache_signature_source'], allow_pickle=True)['signature'])); crops_sig = dict(sig['crops'])
check('crops_equal_hashes_in_frozen_cache_signature', all(crops_sig[f'col_{c:02d}.png'] == MB.set_index('role').loc[f'crop_col_{c:02d}', 'sha256'] for c in COLS))
src = open(INPUTS['scroll_lines.py']).read()
check('frozen_threshold_settings_as_assumed', all(s in src for s in ("cv2.GaussianBlur(img, (0, 0), 15) > 90", "np.ones((41, 41), np.uint8)", "cv2.ADAPTIVE_THRESH_GAUSSIAN_C", "cv2.THRESH_BINARY_INV, 25, threshold_c", "connectivity=8",
                                                                   "LETTER_SIZE = dict(min_size=(5, 8), max_size=(45, 40), min_area=25, patch_size=32)")))
LF = pd.read_csv(INPUTS['letter_features']); LF['cid'] = np.arange(len(LF)); comp = LF[LF.column.isin(COLS)].copy()
t = stage('hash inputs, checks', t)

# ------------------------------------------------------------------ 1. masks (frozen extract_letters steps) and darkness
rows = []
for c in COLS:
    img = cv2.imread(INPUTS[f'crop_col_{c:02d}'], cv2.IMREAD_GRAYSCALE); H, W = img.shape
    parchment = cv2.erode((cv2.GaussianBlur(img, (0, 0), 15) > 90).astype(np.uint8), np.ones((41, 41), np.uint8))
    thresh = cv2.adaptiveThreshold(cv2.GaussianBlur(img, (3, 3), 0), 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY_INV, 25, 12); thresh[parchment == 0] = 0
    n, lab, stats, _ = cv2.connectedComponentsWithStats(thresh, connectivity=8)
    key = {tuple(stats[i]): i for i in range(1, n)}
    ink_any = cv2.dilate((thresh > 0).astype(np.uint8), np.ones((2 * HALO + 1, 2 * HALO + 1), np.uint8)) > 0
    sub = comp[comp.column == c]; miss = 0
    for r in sub.itertuples():
        i = key.get((r.x, r.y, r.w, r.h, r.area))
        if i is None: miss += 1; continue
        m = lab[r.y:r.y + r.h, r.x:r.x + r.w] == i
        dist = cv2.distanceTransform(cv2.copyMakeBorder(m.astype(np.uint8), 1, 1, 1, 1, cv2.BORDER_CONSTANT), cv2.DIST_L2, 5)
        spx = 2 * dist[1:-1, 1:-1][skeletonize(m)].mean()
        y0, y1, x0, x1 = max(0, r.y - RING), min(H, r.y + r.h + RING), max(0, r.x - RING), min(W, r.x + r.w + RING)
        bg = (parchment[y0:y1, x0:x1] > 0) & ~ink_any[y0:y1, x0:x1]
        ink_mean = float(img[r.y:r.y + r.h, r.x:r.x + r.w][m].mean())
        B = float(np.median(img[y0:y1, x0:x1][bg])) if bg.sum() >= MIN_RING else np.nan
        rows.append(dict(cid=r.cid, stroke_px_recomputed=spx, ink_mean_grey=ink_mean, background_median_grey=B, background_ring_pixels=int(bg.sum()), darkness=B - ink_mean))
    check(f'col{c:02d}_every_frozen_component_matched_exactly', miss == 0, f'{len(sub)} components, {miss} unmatched')
M = comp.merge(pd.DataFrame(rows), on='cid', how='left', validate='one_to_one')
check('stroke_px_recomputed_equals_frozen', np.allclose(M.stroke_px_recomputed, M.stroke_px, rtol=0, atol=1e-5), f'max abs diff {np.abs(M.stroke_px_recomputed - M.stroke_px).max():.2e} (frozen CSV stores float32 precision)')
t = stage('mask re-derivation and darkness', t)

# ------------------------------------------------------------------ 2. ordering, adjustment, line-centring
M['line_id'] = M.column * 1000 + M.line
M['cx'] = M.x + M.w / 2; M = M.sort_values(['column', 'line', 'cx'], ascending=[True, True, False], kind='stable').reset_index(drop=True)
M['order_in_line'] = M.groupby('line_id').cumcount() + 1; M['n_in_line'] = M.groupby('line_id').order_in_line.transform('max')
check('order_strictly_right_to_left_within_lines', (M.groupby('line_id').cx.apply(lambda s: (np.diff(s.values) <= 0).all())).all())
MEAS = {'width': 'stroke_px', 'darkness': 'darkness', 'width_rel_sensitivity': 'stroke_rel'}
def adjust(df, y):
    ok = np.isfinite(df[y].values); X = np.column_stack([pd.get_dummies(df.type_raw).values.astype(float), np.log(df.area), np.log(df.w), np.log(df.h)])
    beta = np.linalg.lstsq(X[ok], df[y].values[ok], rcond=None)[0]; res = np.full(len(df), np.nan); res[ok] = df[y].values[ok] - X[ok] @ beta
    return res, 1 - np.nanvar(res) / np.nanvar(df[y].values[ok])
r2 = []
for m, y in MEAS.items():
    M[f'{m}_raw_lc'] = M[y] - M.groupby('line_id')[y].transform('mean')
    adj = np.full(len(M), np.nan)
    for c in COLS:
        idx = M.index[M.column == c]; res, rsq = adjust(M.loc[idx], y); adj[idx] = res; r2.append(dict(measure=m, column=c, r2_size_type=rsq, n=int(np.isfinite(M.loc[idx, y]).sum())))
    M[f'{m}_adj'] = adj; M[f'{m}_adj_lc'] = M[f'{m}_adj'] - M.groupby('line_id')[f'{m}_adj'].transform('mean')
pd.DataFrame(r2).to_csv('tables/adjustment_r2.csv', index=False)
t = stage('ordering, adjustment, centring', t)

# ------------------------------------------------------------------ 3. ACF with pair counts and within-line permutation bands
def pair_index(df):
    li = df.line_id.values; P = {}
    for k in LAGS:
        a = np.arange(len(df) - k); same = li[a] == li[a + k]; P[k] = (a[same], a[same] + k)
    return P
def acf(v, P):
    out, cnt = [], []
    for k in LAGS:
        a, b = P[k]; ok = np.isfinite(v[a]) & np.isfinite(v[b]); cnt.append(int(ok.sum())); out.append(np.corrcoef(v[a][ok], v[b][ok])[0, 1] if ok.sum() > 2 else np.nan)
    return np.array(out), np.array(cnt)
def shuffle_within(v, li, rng):
    """Permute the finite values of v within each line (rows are grouped by line); NaN positions stay fixed."""
    w = v.copy(); fin = np.where(np.isfinite(v))[0]
    shuffled = fin[np.lexsort((rng.random(len(fin)), li[fin]))]      # same lines, random order inside each line
    w[fin] = v[shuffled]; return w
ss = np.random.SeedSequence(MASTER); children = iter(ss.spawn(len(COLS + ['pooled']) * len(MEAS) * 2))
acf_rows, cons = [], []
for c in COLS + ['pooled']:
    D = M if c == 'pooled' else M[M.column == c].reset_index(drop=True); P = pair_index(D); li = D.line_id.values
    for m in MEAS:
        for ver in ('raw_lc', 'adj_lc'):
            v = D[f'{m}_{ver}'].values; obs, cnt = acf(v, P); rng = np.random.default_rng(next(children))
            null = np.array([acf(shuffle_within(v, li, rng), P)[0] for _ in range(NPERM)]); mu = null.mean(0)
            lo, hi = np.percentile(null, [2.5, 97.5], axis=0); sim = np.percentile(np.abs(null - mu).max(1), 95)
            p1 = (1 + (np.abs(null[:, 0] - mu[0]) >= abs(obs[0] - mu[0])).sum()) / (NPERM + 1)
            for i, k in enumerate(LAGS):
                acf_rows.append(dict(column=c, measure=m, version=ver, lag=int(k), r=obs[i], n_pairs=int(cnt[i]), null_mean=mu[i], band_pointwise_lo=lo[i], band_pointwise_hi=hi[i],
                                     band_simultaneous_lo=mu[i] - sim, band_simultaneous_hi=mu[i] + sim, outside_pointwise=bool(obs[i] < lo[i] or obs[i] > hi[i]), outside_simultaneous=bool(abs(obs[i] - mu[i]) > sim)))
            above = [int(k) for i, k in enumerate(LAGS) if obs[i] > hi[i]]
            periodic = [k for k in above if k >= 2 and 2 * k in above]
            peaks = [int(k) for i, k in enumerate(LAGS) if i >= 1 and obs[i] > hi[i] and obs[i] > obs[i - 1] and (i == len(LAGS) - 1 or obs[i] >= obs[i + 1])]
            cons.append(dict(column=c, measure=m, version=ver, n_components=int(np.isfinite(v).sum()), n_lines=int(D.line_id.nunique()), r_lag1=obs[0], null_mean_lag1=mu[0], p_lag1_two_sided=p1,
                             lag1_outside_simultaneous=bool(abs(obs[0] - mu[0]) > sim), lags_outside_simultaneous=json.dumps([int(k) for i, k in enumerate(LAGS) if abs(obs[i] - mu[i]) > sim]),
                             lags_above_pointwise=json.dumps(above), periodic_k_and_2k_above_pointwise=json.dumps(periodic), local_peaks_k_ge_2_above_pointwise=json.dumps(peaks), r_lags_2_5_mean=float(np.nanmean(obs[1:5])), r_lags_6_15_mean=float(np.nanmean(obs[5:]))))
        print(f'[acf] column {c} done', flush=True)
diag = []
for c in COLS + ['pooled']:                         # diagnostic added after first run: which term of D = B - I carries the persistence
    D = M if c == 'pooled' else M[M.column == c].reset_index(drop=True); P = pair_index(D); li = D.line_id.values
    for term in ('ink_mean_grey', 'background_median_grey'):
        v = (D[term] - D.groupby('line_id')[term].transform('mean')).values; obs, cnt = acf(v, P); rng = np.random.default_rng(ss.spawn(1)[0])
        null = np.array([acf(shuffle_within(v, li, rng), P)[0] for _ in range(NPERM)]); lo, hi = np.percentile(null, [2.5, 97.5], axis=0)
        diag += [dict(column=c, term=term, version='raw_lc', lag=int(k), r=obs[i], n_pairs=int(cnt[i]), null_mean=null[:, i].mean(), band_pointwise_lo=lo[i], band_pointwise_hi=hi[i]) for i, k in enumerate(LAGS)]
pd.DataFrame(diag).to_csv('tables/acf_diagnostic_ink_vs_background.csv', index=False)
A = pd.DataFrame(acf_rows); A.to_csv('tables/acf_by_lag.csv', index=False); CON = pd.DataFrame(cons); CON.to_csv('tables/acf_consistency.csv', index=False)
check('pairs_never_cross_lines_and_counts_positive', (A.n_pairs > 0).all() and all((M.line_id.values[a] == M.line_id.values[b]).all() for a, b in pair_index(M).values()))
nan_dark = M.groupby('column').darkness.apply(lambda s: int(s.isna().sum())); pd.DataFrame(dict(column=nan_dark.index, darkness_nan=nan_dark.values)).to_csv('tables/darkness_nan_counts.csv', index=False)
t = stage(f'ACF + {NPERM} within-line permutations per series', t)

# ------------------------------------------------------------------ 4. representative lines, exports
rep, med = {}, {}
for c in COLS:                                     # line whose component count is closest to the column median; ties -> lower line number
    sz = M[M.column == c].groupby('line').size(); med[c] = float(sz.median()); i = np.lexsort((sz.index.values, np.abs(sz.values - med[c])))[0]; rep[c] = int(sz.index.values[i])
M['representative_line'] = [rep[c] == l for c, l in zip(M.column, M.line)]
keep = ['cid', 'column', 'line', 'order_in_line', 'n_in_line', 'x', 'y', 'w', 'h', 'area', 'type_raw', 'stroke_px', 'stroke_rel', 'ink_mean_grey', 'background_median_grey', 'background_ring_pixels', 'darkness',
        'width_raw_lc', 'width_adj', 'width_adj_lc', 'darkness_raw_lc', 'darkness_adj', 'darkness_adj_lc', 'width_rel_sensitivity_raw_lc', 'width_rel_sensitivity_adj_lc', 'representative_line']
M[keep].rename(columns={'cid': 'component_row_in_letter_features', 'line': 'line_0based'}).to_csv('tables/components.csv', index=False)
json.dump({str(c): dict(line_0based=rep[c], line_1based=rep[c] + 1, n_components=int((M[(M.column == c) & (M.line == rep[c])]).shape[0]), column_median=float(med[c])) for c in COLS}, open('tables/representative_lines.json', 'w'), indent=1)
t = stage('exports', t)

# ------------------------------------------------------------------ 5. figures
CC = ['#2a78d6', '#eb6834', '#1baf7a', '#eda100', '#e87ba4', '#6250d6']; INK = '#0b0b0b'; GREY = '#52514e'
plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 8.5, 'svg.fonttype': 'none', 'axes.spines.top': False, 'axes.spines.right': False})
PANELS = [('width', 'raw_lc', 'Width, raw (line-centred)'), ('width', 'adj_lc', 'Width, size/type-adjusted'), ('darkness', 'raw_lc', 'Darkness, raw (line-centred)'), ('darkness', 'adj_lc', 'Darkness, size/type-adjusted')]
fig, axs = plt.subplots(7, 4, figsize=(14, 15), sharex=True, sharey=True)
for ri, c in enumerate(COLS + ['pooled']):
    for ci, (m, ver, title) in enumerate(PANELS):
        ax = axs[ri, ci]; g = A[(A.column == c) & (A.measure == m) & (A.version == ver)]
        ax.fill_between(g.lag, g.band_pointwise_lo, g.band_pointwise_hi, color='#d9d8d4', alpha=0.8, lw=0, label='within-line permutation 95 % (pointwise)')
        ax.plot(g.lag, g.band_simultaneous_lo, color=GREY, ls='--', lw=0.8, label='simultaneous 95 % over lags 1–15'); ax.plot(g.lag, g.band_simultaneous_hi, color=GREY, ls='--', lw=0.8)
        ax.axhline(0, color='#9a9994', lw=0.6); ax.plot(g.lag, g.r, '-o', color=CC[ri] if c != 'pooled' else INK, ms=3.5, lw=1.2, label='observed r(k)')
        if ri == 0: ax.set_title(title, fontsize=9.5)
        if ci == 0: ax.set_ylabel(f'Column {c}' if c != 'pooled' else 'Six columns pooled', fontsize=9)
for ax in axs[-1]: ax.set_xlabel('Lag k (components later, right-to-left, same line)'); ax.set_xticks([1, 3, 5, 7, 9, 11, 13, 15])
axs[0, 0].legend(fontsize=7, frameon=False, loc='upper right'); fig.suptitle('Within-line autocorrelation of unsmoothed component measurements — Wikimedia photograph, six preselected columns', fontsize=11, x=0.01, ha='left')
fig.tight_layout(rect=(0, 0, 1, 0.98)); [fig.savefig(f'figures/acf_grid.{e}', dpi=200 if e == 'png' else None, metadata={'Date': None} if e == 'svg' else None) for e in ('png', 'svg')]; plt.close(fig)
fig, ax = plt.subplots(figsize=(7.5, 4))
for i, c in enumerate(COLS):
    g = A[(A.column == c) & (A.measure == 'darkness') & (A.version == 'adj_lc')]; ax.plot(g.lag, g.n_pairs, '-o', color=CC[i], ms=3, lw=1.2, label=f'Column {c}')
ax.set_xlabel('Lag k'); ax.set_ylabel('Contributing within-line pairs (darkness, adjusted)'); ax.legend(frameon=False, fontsize=8, ncol=3); ax.set_ylim(0, None); ax.set_xticks(LAGS)
ax.set_title('Pairs contributing at each lag (all series in tables/acf_by_lag.csv)', fontsize=9.5); fig.tight_layout(); [fig.savefig(f'figures/pair_counts.{e}', dpi=200 if e == 'png' else None, metadata={'Date': None} if e == 'svg' else None) for e in ('png', 'svg')]; plt.close(fig)
TR = [('stroke_px', 'Width (stroke_px, source px)'), ('width_adj', 'Width, size/type residual'), ('darkness', 'Darkness B − I (grey levels)'), ('darkness_adj', 'Darkness, size/type residual')]
fig, axs = plt.subplots(6, 4, figsize=(14, 13), sharex='row')
for ri, c in enumerate(COLS):
    g = M[(M.column == c) & (M.line == rep[c])].sort_values('order_in_line')
    for ci, (f, lab) in enumerate(TR):
        ax = axs[ri, ci]; ax.plot(g.order_in_line, g[f], '-o', color=CC[ri], ms=3.2, lw=0.7)
        if 'adj' in f: ax.axhline(0, color='#9a9994', lw=0.6)
        else: ax.axhline(g[f].mean(), color='#9a9994', lw=0.6, ls=':')
        if ri == 0: ax.set_title(lab, fontsize=9.5)
        if ci == 0: ax.set_ylabel(f'Col {c}, line {rep[c] + 1}\n({len(g)} components)', fontsize=8.5)
        if ri == 5: ax.set_xlabel('Component order (1 = rightmost)')
fig.suptitle('Representative lines (rule: component count closest to the column median) — unsmoothed traces in writing order (right to left); dotted = line mean', fontsize=10.5, x=0.01, ha='left')
fig.tight_layout(rect=(0, 0, 1, 0.98)); [fig.savefig(f'figures/representative_traces.{e}', dpi=200 if e == 'png' else None, metadata={'Date': None} if e == 'svg' else None) for e in ('png', 'svg')]; plt.close(fig)
t = stage('figures', t)

MA = manifest('after'); check('frozen_inputs_unchanged', (MA.sha256.values == MB.sha256.values).all(), f'{len(MA)} files')
json.dump(CHECKS, open('evidence/validation_checks.json', 'w'), indent=1); u = resource.getrusage(resource.RUSAGE_SELF)
json.dump(dict(run_id=os.path.basename(os.getcwd()), script_start_utc=START, script_end_utc=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), wall_s=round(time.perf_counter() - T0w, 2),
               cpu_process_s=round(time.process_time() - T0c, 2), cpu_user_s=u.ru_utime, cpu_system_s=u.ru_stime, peak_rss_kb=u.ru_maxrss, stages=STAGES, columns=COLS, lags=LAGS.tolist(), n_perm=NPERM,
               master_seed=MASTER, seed_scheme='np.random.SeedSequence(20261011).spawn(42) consumed in order: columns 5,14,23,32,41,50,pooled x measures width,darkness,width_rel_sensitivity x versions raw_lc,adj_lc; then 14 further single spawns (keys 42-55) for the ink/background diagnostic in order columns x (ink_mean_grey, background_median_grey)',
               threads={k: os.environ.get(k, 'unset') for k in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS')}, cpu_count=os.cpu_count(), python=sys.version, platform=platform.platform(),
               packages=dict(numpy=np.__version__, pandas=pd.__version__, scipy=scipy.__version__, opencv=cv2.__version__, matplotlib=matplotlib.__version__),
               code_sha256={f: sha(f'code/{f}') for f in os.listdir('code') if f.endswith('.py')}, plan_sha256=sha('analysis_plan.md'), all_checks_passed=all(v['passed'] for v in CHECKS.values())), open('run_metadata.json', 'w'), indent=1)
print('done; checks', len(CHECKS))
