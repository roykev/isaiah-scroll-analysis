"""Cross-line periodicity of component width / darkness (ink-replenishment hypothesis). Run from this folder (parent runs at ../):
OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 python code/periodicity.py"""
import sys; sys.dont_write_bytecode = True
import hashlib, json, os, platform, resource, time
T0w, T0c, START = time.perf_counter(), time.process_time(), time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())
import numpy as np, pandas as pd, cv2, scipy, matplotlib
from skimage.morphology import skeletonize
matplotlib.use('Agg'); import matplotlib.pyplot as plt

W = '../isaiah_run_20261005T112916Z'; Z = '../zenodo_isaiah_20261005T142538Z'; MASTER = 20261012
LINE_LAGS = np.arange(1, 13); LINE_P = np.arange(2.0, 15.01, 0.5); COMP_LAGS = np.arange(1, 301); COMP_P = np.geomspace(40, 300, 60)
N_LINE, N_COMP, N_SIM = 999, 499, 100; RING, HALO, MIN_RING = 8, 2, 30
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); CHECKS, STAGES = {}, []
def check(name, ok, detail=''):
    CHECKS[name] = dict(passed=bool(ok), detail=str(detail)); print(f'[check] {"PASS" if ok else "FAIL"} {name} {detail}', flush=True)
    if not ok: raise SystemExit(name)
def stage(name, t):
    STAGES.append(dict(stage=name, wall_s=round(time.perf_counter() - t[0], 2), cpu_s=round(time.process_time() - t[1], 2))); print('[stage]', STAGES[-1], flush=True); return (time.perf_counter(), time.process_time())
INPUTS = {'wikimedia.letter_features': f'{W}/results/letter_features.csv.gz', 'wikimedia.cache_signature': f'{W}/results/cache/letters_c12.npz', 'zenodo.component_features': f'{Z}/results/component_features.csv.gz',
          **{f'wikimedia.crop_{c:02d}': f'{W}/columns/col_{c:02d}.png' for c in range(1, 55)}}
def manifest(tag):
    d = pd.DataFrame([dict(role=k, path='runs/' + v[3:], bytes=os.path.getsize(v), sha256=sha(v)) for k, v in INPUTS.items()]); d.to_csv(f'evidence/input_manifest_{tag}.csv', index=False); return d
t = (time.perf_counter(), time.process_time()); MB = manifest('before')
sig = dict(json.loads(str(np.load(INPUTS['wikimedia.cache_signature'], allow_pickle=True)['signature']))['crops'])
check('wikimedia_crops_equal_frozen_cache_signature', all(sig[f'col_{c:02d}.png'] == MB.set_index('role').loc[f'wikimedia.crop_{c:02d}', 'sha256'] for c in range(1, 55)))
t = stage('hash inputs', t)

# ------------------------------------------------------------------ data: Wikimedia (width, darkness, ink grey) and Zenodo (width)
LF = pd.read_csv(INPUTS['wikimedia.letter_features']); rows = []
for c in range(1, 55):
    img = cv2.imread(INPUTS[f'wikimedia.crop_{c:02d}'], cv2.IMREAD_GRAYSCALE); H, Wd = img.shape
    parch = cv2.erode((cv2.GaussianBlur(img, (0, 0), 15) > 90).astype(np.uint8), np.ones((41, 41), np.uint8))
    th = cv2.adaptiveThreshold(cv2.GaussianBlur(img, (3, 3), 0), 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY_INV, 25, 12); th[parch == 0] = 0
    n, lab, stats, _ = cv2.connectedComponentsWithStats(th, connectivity=8); key = {tuple(stats[i]): i for i in range(1, n)}
    ink_any = cv2.dilate((th > 0).astype(np.uint8), np.ones((2 * HALO + 1,) * 2, np.uint8)) > 0; miss = 0
    for r in LF[LF.column == c].itertuples():
        i = key.get((r.x, r.y, r.w, r.h, r.area))
        if i is None: miss += 1; continue
        m = lab[r.y:r.y + r.h, r.x:r.x + r.w] == i; y0, y1, x0, x1 = max(0, r.y - RING), min(H, r.y + r.h + RING), max(0, r.x - RING), min(Wd, r.x + r.w + RING)
        bg = (parch[y0:y1, x0:x1] > 0) & ~ink_any[y0:y1, x0:x1]; I = float(img[r.y:r.y + r.h, r.x:r.x + r.w][m].mean()); B = float(np.median(img[y0:y1, x0:x1][bg])) if bg.sum() >= MIN_RING else np.nan
        rows.append(dict(idx=r.Index, ink_grey=I, background_grey=B, darkness=B - I))
    check(f'wikimedia_col{c:02d}_all_components_matched', miss == 0, f'{(LF.column == c).sum()} comps')
WK = LF.join(pd.DataFrame(rows).set_index('idx'), how='left'); WK = WK.rename(columns={'column': 'col'}); WK['line0'] = WK.line
ZC = pd.read_csv(INPUTS['zenodo.component_features']); ZC = ZC[ZC.variant == 'binet_cleaned'].rename(columns={'physical_column': 'col'}); ZC['line0'] = ZC.line - 1
nan_dark = int(WK.darkness.isna().sum()); print('darkness NaN', nan_dark)
t = stage('Wikimedia darkness for all 54 columns (exact mask match)', t)

def prepare(df, y):
    """Per column: size/type residual e; reading order; within-line relative position decile. Returns dict col -> arrays."""
    out = {}
    for c, g in df.groupby('col'):
        g = g[np.isfinite(g[y])].copy(); g['cx'] = g.x + g.w / 2; g = g.sort_values(['line0', 'cx'], ascending=[True, False], kind='stable')
        X = np.column_stack([pd.get_dummies(g.type_raw).values.astype(float), np.log(g.area), np.log(g.w), np.log(g.h)]); e = g[y].values - X @ np.linalg.lstsq(X, g[y].values, rcond=None)[0]
        _, line_idx = np.unique(g.line0.values, return_inverse=True); rank = g.groupby('line0').cumcount().values; nin = g.groupby('line0')[y].transform('size').values
        dec = np.minimum((rank / np.maximum(nin - 1, 1) * 10).astype(int), 9)
        nl = line_idx.max() + 1; out[c] = dict(e=e, line=line_idx, dec=dec, n_lines=nl, members=[np.where(line_idx == l)[0] for l in range(nl)], counts=np.bincount(line_idx))
    return out
def detrend(v):
    i = np.arange(len(v)); return v - np.polyval(np.polyfit(i, v, 1), i)
def build(d, e=None, order=None, want=('comp', 'line')):
    """component series (position profile removed, column trend removed) and line series (line means, linear trend removed); order = permutation of lines."""
    e = d['e'] if e is None else e; L = d['line']; comp = line = None
    if 'line' in want:
        lm = np.bincount(L, weights=e) / d['counts']; line = detrend(lm if order is None else lm[order])
    if 'comp' in want:
        prof = np.bincount(d['dec'], weights=e, minlength=10) / np.maximum(np.bincount(d['dec'], minlength=10), 1); ec = e - prof[d['dec']]
        if order is not None: ec = ec[np.concatenate([d['members'][l] for l in order])]
        comp = detrend(ec)
    return comp, line
def acf_pool(series, lags):
    num = np.zeros(len(lags)); den = 0.0; cnt = np.zeros(len(lags), int)
    for x in series:
        n = len(x); f = np.fft.rfft(x, 2 * n); ac = np.fft.irfft(f * np.conj(f))[:n]; den += ac[0]
        ok = lags < n; num[ok] += ac[lags[ok]]; cnt[ok] += n - lags[ok]
    return num / den, cnt
_E = {}
def spec_pool(series, periods):
    p = np.zeros(len(periods))
    for x in series:
        k = (len(x), id(periods))
        if k not in _E: _E[k] = np.exp(-2j * np.pi * np.outer(1 / periods, np.arange(len(x))))
        p += np.abs(_E[k] @ x) ** 2 / len(x)
    return p / len(series)
def ar1_sim(x, rng):
    phi = np.corrcoef(x[:-1], x[1:])[0, 1]; s = np.std(x) * np.sqrt(max(1 - phi ** 2, 1e-9)); y = np.empty(len(x)); y[0] = rng.normal(0, np.std(x))
    for i in range(1, len(x)): y[i] = phi * y[i - 1] + rng.normal(0, s)
    return detrend(y)

MEAS = [('wikimedia', 'width', WK, 'stroke_px'), ('wikimedia', 'darkness', WK, 'darkness'), ('wikimedia', 'ink_grey', WK, 'ink_grey'), ('zenodo', 'width', ZC, 'stroke_px')]
ss = np.random.SeedSequence(MASTER); kids = iter(ss.spawn(len(MEAS) * 3 + 1)); extra = iter(ss.spawn(len(MEAS) + 1))   # extra: N3 per series, then N2/N3-based power check (added after run 1)
RES, ROWS_ACF_L, ROWS_SP_L, ROWS_ACF_C, ROWS_SP_C, SUMM, PREP = {}, [], [], [], [], [], {}
for src, mname, df, y in MEAS:
    tag = f'{src}_{mname}'; D = prepare(df, y); PREP[tag] = D; cols = sorted(D)
    obs = {c: build(D[c]) for c in cols}; cs, ls = [obs[c][0] for c in cols], [obs[c][1] for c in cols]
    aL, cL = acf_pool(ls, LINE_LAGS); sL = spec_pool(ls, LINE_P); aC, cC = acf_pool(cs, COMP_LAGS); sC = spec_pool(cs, COMP_P)
    r1, r2, r3 = (np.random.default_rng(next(kids)) for _ in range(3))
    nAL, nSL = np.empty((N_LINE, len(LINE_LAGS))), np.empty((N_LINE, len(LINE_P))); aAL, aSL = np.empty_like(nAL), np.empty_like(nSL)
    for b in range(N_LINE):
        sh = [build(D[c], order=r1.permutation(D[c]['n_lines']), want=('line',))[1] for c in cols]; nAL[b] = acf_pool(sh, LINE_LAGS)[0]; nSL[b] = spec_pool(sh, LINE_P)
        ar = [ar1_sim(l, r2) for l in ls]; aAL[b] = acf_pool(ar, LINE_LAGS)[0]; aSL[b] = spec_pool(ar, LINE_P)
    nAC, nSC = np.empty((N_COMP, len(COMP_LAGS))), np.empty((N_COMP, len(COMP_P)))
    for b in range(N_COMP):
        sh = [build(D[c], order=r3.permutation(D[c]['n_lines']), want=('comp',))[0] for c in cols]; nAC[b] = acf_pool(sh, COMP_LAGS)[0]; nSC[b] = spec_pool(sh, COMP_P)
    def n3_comp(d, rng):
        """within-line deviations kept in place; line means replaced by an AR(1) series fitted to the detrended observed line means"""
        prof = np.bincount(d['dec'], weights=d['e'], minlength=10) / np.maximum(np.bincount(d['dec'], minlength=10), 1); ec = d['e'] - prof[d['dec']]
        lm = np.bincount(d['line'], weights=ec) / d['counts']; dev = ec - lm[d['line']]; sim = ar1_sim(detrend(lm), rng)
        return detrend(dev + sim[d['line']])
    def maxstat(obs_s, null_s, ref):  # max over periods of power / null mean (ref = null used for the mean)
        mu = ref.mean(0); o = (obs_s / mu).max(); nn = (null_s / mu).max(1); return float(o), float((1 + (nn >= o).sum()) / (len(nn) + 1)), float(np.percentile(nn, 95)), mu
    oL1, pL1, critL1, muL1 = maxstat(sL, nSL, nSL); oL2, pL2, _, muL2 = maxstat(sL, aSL, aSL); oC, pC, critC, muC = maxstat(sC, nSC, nSC)
    r4 = np.random.default_rng(next(extra)); nSC3 = np.array([spec_pool([n3_comp(D[c], r4) for c in cols], COMP_P) for _ in range(N_COMP)])
    oC3, pC3, critC3, muC3 = maxstat(sC, nSC3, nSC3)
    WL, WC = (LINE_P >= 2.5) & (LINE_P <= 4.5), (COMP_P >= 80) & (COMP_P <= 125)
    def winstat(obs_s, null_s, mu, w): o = (obs_s[w] / mu[w]).max(); nn = (null_s[:, w] / mu[w]).max(1); return float(o), float((1 + (nn >= o).sum()) / (len(nn) + 1)), float(np.percentile(nn, 95))
    oLw, pLw, critLw = winstat(sL, aSL, muL2, WL); oCw, pCw, critCw = winstat(sC, nSC3, muC3, WC)
    RES[tag] = dict(critL1=critL1, muL1=muL1, critC=critC, muC=muC, cols=cols, critL2=float(np.percentile((aSL / muL2).max(1), 95)), muL2=muL2, critC3=critC3, muC3=muC3, critLw=critLw, critCw=critCw, nSC3=nSC3)
    med_len = float(np.median(np.concatenate([np.bincount(D[c]['line']) for c in cols])))
    for i, k in enumerate(LINE_LAGS):
        ROWS_ACF_L.append(dict(series=tag, lag_lines=int(k), r=aL[i], n_pairs=int(cL[i]), N1_lo=np.percentile(nAL[:, i], 2.5), N1_hi=np.percentile(nAL[:, i], 97.5), N1_mean=nAL[:, i].mean(),
                               N2_lo=np.percentile(aAL[:, i], 2.5), N2_hi=np.percentile(aAL[:, i], 97.5), N2_mean=aAL[:, i].mean()))
    for i, P in enumerate(LINE_P):
        ROWS_SP_L.append(dict(series=tag, period_lines=float(P), power=sL[i], N1_mean=muL1[i], N1_hi=np.percentile(nSL[:, i], 97.5), N2_mean=muL2[i], N2_hi=np.percentile(aSL[:, i], 97.5), ratio_N1=sL[i] / muL1[i], ratio_N2=sL[i] / muL2[i]))
    for i, k in enumerate(COMP_LAGS):
        ROWS_ACF_C.append(dict(series=tag, lag_components=int(k), r=aC[i], n_pairs=int(cC[i]), N1_lo=np.percentile(nAC[:, i], 2.5), N1_hi=np.percentile(nAC[:, i], 97.5), N1_mean=nAC[:, i].mean()))
    for i, P in enumerate(COMP_P):
        ROWS_SP_C.append(dict(series=tag, period_components=float(P), power=sC[i], N1_mean=muC[i], N1_hi=np.percentile(nSC[:, i], 97.5), ratio_N1=sC[i] / muC[i], N3_mean=muC3[i], N3_hi=np.percentile(nSC3[:, i], 97.5), ratio_N3=sC[i] / muC3[i]))
    iL, iC = int(np.argmax(sL / muL1)), int(np.argmax(sC / muC))
    SUMM.append(dict(series=tag, n_columns=len(cols), n_lines=int(sum(D[c]['n_lines'] for c in cols)), n_components=int(sum(len(D[c]['e']) for c in cols)), median_components_per_line=med_len,
                     line_acf_lag1=aL[0], line_acf_lag1_N1_band=f'[{np.percentile(nAL[:, 0], 2.5):.3f}, {np.percentile(nAL[:, 0], 97.5):.3f}]', line_acf_lag1_N2_band=f'[{np.percentile(aAL[:, 0], 2.5):.3f}, {np.percentile(aAL[:, 0], 97.5):.3f}]',
                     line_spec_peak_period=float(LINE_P[iL]), line_spec_max_ratio_N1=oL1, p_family_N1=pL1, line_spec_max_ratio_N2=oL2, p_family_N2=pL2,
                     comp_spec_peak_period=float(COMP_P[iC]), comp_spec_max_ratio_N1=oC, p_family_comp_N1=pC,
                     comp_spec_peak_period_vs_N3=float(COMP_P[int(np.argmax(sC / muC3))]), comp_spec_max_ratio_N3=oC3, p_family_comp_N3=pC3,
                     window_line_2p5_4p5_max_ratio_N2=oLw, p_window_line_N2=pLw, window_comp_80_125_max_ratio_N3=oCw, p_window_comp_N3=pCw,
                     line_acf_lags_above_N1=json.dumps([int(k) for i, k in enumerate(LINE_LAGS) if aL[i] > np.percentile(nAL[:, i], 97.5)]),
                     line_acf_lags_above_N2=json.dumps([int(k) for i, k in enumerate(LINE_LAGS) if aL[i] > np.percentile(aAL[:, i], 97.5)])))
    t = stage(f'{tag}: observed + nulls', t)
pd.DataFrame(ROWS_ACF_L).to_csv('tables/line_acf.csv', index=False); pd.DataFrame(ROWS_SP_L).to_csv('tables/line_spectrum.csv', index=False)
pd.DataFrame(ROWS_ACF_C).to_csv('tables/component_acf.csv', index=False); pd.DataFrame(ROWS_SP_C).to_csv('tables/component_spectrum.csv', index=False); SUM = pd.DataFrame(SUMM); SUM.to_csv('tables/summary.csv', index=False)
check('component_acf_pairs_positive_all_lags', (pd.DataFrame(ROWS_ACF_C).n_pairs > 0).all())

# ------------------------------------------------------------------ power check: sawtooth injected into Wikimedia darkness
D = PREP['wikimedia_darkness']; Rr = RES['wikimedia_darkness']; rng = np.random.default_rng(next(kids)); pw = []
def sawtooth(n, N, jitter, rng):
    out, pos = np.empty(n), -rng.uniform(0, N)          # random phase
    starts = []
    while pos < n:
        L = N if jitter == 0 else max(40, rng.normal(N, jitter)); starts.append((pos, L)); pos += L
    i = np.arange(n)
    for s, L in starts:
        m = (i >= s) & (i < s + L); out[m] = 1 - 2 * (i[m] - s) / L     # +1 -> -1 then reset
    return out
for amp in (0.1, 0.2, 0.4):
    for jit in (0, 20):
        hitC = hitL = winC = winL = 0
        for _ in range(N_SIM):
            cs, ls = [], []
            for c in Rr['cols']:
                d = D[c]; e = d['e'] + amp * np.std(d['e']) * sawtooth(len(d['e']), 100, jit, rng); a, b = build(d, e=e); cs.append(a); ls.append(b)
            rC = spec_pool(cs, COMP_P) / Rr['muC']; rL = spec_pool(ls, LINE_P) / Rr['muL1']
            hitC += rC.max() > Rr['critC']; winC += (rC.max() > Rr['critC']) and 80 <= COMP_P[np.argmax(rC)] <= 125
            hitL += rL.max() > Rr['critL1']; winL += (rL.max() > Rr['critL1']) and 2.5 <= LINE_P[np.argmax(rL)] <= 4.5
        pw.append(dict(amplitude_sd=amp, jitter_sd_components=jit, n_sim=N_SIM, detect_component_spectrum=hitC / N_SIM, detect_component_peak_in_80_125=winC / N_SIM,
                       detect_line_spectrum=hitL / N_SIM, detect_line_peak_in_2p5_4p5_lines=winL / N_SIM))
        print('[power]', pw[-1], flush=True)
PW = pd.DataFrame(pw); PW.to_csv('tables/power_sawtooth_darkness.csv', index=False)
rngb = np.random.default_rng(next(extra)); pw2 = []; WL, WC = (LINE_P >= 2.5) & (LINE_P <= 4.5), (COMP_P >= 80) & (COMP_P <= 125)
for amp in (0.0, 0.1, 0.2, 0.3, 0.4):
    for jit in (0, 20):
        h = dict(cF=0, cW=0, lF=0, lW=0)
        for _ in range(N_SIM):
            cs, ls = [], []
            for c in Rr['cols']:
                d = D[c]; e = d['e'] + amp * np.std(d['e']) * sawtooth(len(d['e']), 100, jit, rngb); a, b = build(d, e=e); cs.append(a); ls.append(b)
            rC = spec_pool(cs, COMP_P) / Rr['muC3']; rL = spec_pool(ls, LINE_P) / Rr['muL2']
            h['cF'] += rC.max() > Rr['critC3']; h['cW'] += rC[WC].max() > Rr['critCw']; h['lF'] += rL.max() > Rr['critL2']; h['lW'] += rL[WL].max() > Rr['critLw']
        pw2.append(dict(amplitude_sd=amp, jitter_sd_components=jit, n_sim=N_SIM, component_all_periods_vs_N3=h['cF'] / N_SIM, component_window_80_125_vs_N3=h['cW'] / N_SIM,
                        line_all_periods_vs_N2=h['lF'] / N_SIM, line_window_2p5_4p5_vs_N2=h['lW'] / N_SIM)); print('[power2]', pw2[-1], flush=True)
PW2 = pd.DataFrame(pw2); PW2.to_csv('tables/power_sawtooth_darkness_v2_fair_nulls.csv', index=False)
t = stage('power check', t)

# ------------------------------------------------------------------ figures
plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 8.5, 'svg.fonttype': 'none', 'axes.spines.top': False, 'axes.spines.right': False})
TAGS = [m[0] + '_' + m[1] for m in MEAS]; TITLE = {'wikimedia_width': 'Wikimedia — width (stroke_px)', 'wikimedia_darkness': 'Wikimedia — darkness (B − I)', 'wikimedia_ink_grey': 'Wikimedia — ink grey I (higher = lighter)', 'zenodo_width': 'Zenodo cleaned — width (stroke_px)'}
CLR, GB, HYP = '#2a78d6', '#d9d8d4', '#eda100'
def save(fig, name): fig.tight_layout(rect=(0, 0, 1, 0.95)); [fig.savefig(f'figures/{name}.{e}', dpi=200 if e == 'png' else None, metadata={'Date': None} if e == 'svg' else None) for e in ('png', 'svg')]; plt.close(fig)
A, S, AC, SC = (pd.DataFrame(x) for x in (ROWS_ACF_L, ROWS_SP_L, ROWS_ACF_C, ROWS_SP_C))
fig, axs = plt.subplots(2, 2, figsize=(11, 7), sharex=True, sharey=True)
for ax, tg in zip(axs.flat, TAGS):
    g = A[A.series == tg]; ax.fill_between(g.lag_lines, g.N1_lo, g.N1_hi, color=GB, lw=0, label='N1 line-shuffle 95 %'); ax.plot(g.lag_lines, g.N2_lo, '--', color='#52514e', lw=0.8, label='N2 AR(1) 95 %'); ax.plot(g.lag_lines, g.N2_hi, '--', color='#52514e', lw=0.8)
    ax.axhline(0, color='#9a9994', lw=0.6); ax.plot(g.lag_lines, g.r, '-o', color=CLR, ms=4, label='observed'); ax.set_title(TITLE[tg], fontsize=9.5)
for ax in axs[-1]: ax.set_xlabel('Lag (lines, same column)')
for ax in axs[:, 0]: ax.set_ylabel('r(k) of detrended line means')
axs[0, 0].legend(frameon=False, fontsize=7.5); fig.suptitle('A. Line-level autocorrelation (size/type-adjusted line means, linear trend removed per column)', fontsize=10, x=0.01, ha='left'); save(fig, 'A_line_acf')
fig, axs = plt.subplots(2, 2, figsize=(11, 7), sharex=True)
for ax, tg in zip(axs.flat, TAGS):
    g = S[S.series == tg]; ax.fill_between(g.period_lines, 0, g.N1_hi / g.N1_mean, color=GB, lw=0, label='N1 pointwise 97.5 %'); ax.plot(g.period_lines, g.N2_hi / g.N1_mean, '--', color='#52514e', lw=0.8, label='N2 AR(1) 97.5 % (same scale)')
    ax.axhline(RES[tg]['critL1'], color='#b3261e', lw=0.8, ls=':', label='N1 family-wise 95 % (max over periods)')
    ax.plot(g.period_lines, g.power / g.N1_mean, '-o', color=CLR, ms=3.5, label='observed'); ax.set_title(TITLE[tg], fontsize=9.5); ax.set_ylim(0, None)
for ax in axs[-1]: ax.set_xlabel('Period (lines)')
for ax in axs[:, 0]: ax.set_ylabel('Mean power / N1 null mean')
axs[0, 0].legend(frameon=False, fontsize=7.5); fig.suptitle('B. Line-level periodogram averaged over columns (1 = what shuffled line order gives)', fontsize=10, x=0.01, ha='left'); save(fig, 'B_line_spectrum')
fig, axs = plt.subplots(4, 1, figsize=(12, 10), sharex=True)
for ax, tg in zip(axs, TAGS):
    g = AC[AC.series == tg]; ml = SUM.set_index('series').loc[tg, 'median_components_per_line']
    ax.fill_between(g.lag_components, g.N1_lo, g.N1_hi, color=GB, lw=0, label='N1 line-shuffle 95 % (pointwise)');
    for j in range(1, 11): ax.axvline(j * ml, color='#9a9994', lw=0.5, ls=':')
    ax.axhline(0, color='#9a9994', lw=0.6); ax.plot(g.lag_components, g.r, color=CLR, lw=1); ax.set_title(f'{TITLE[tg]} — dotted: multiples of the median line length ({ml:.0f} components)', fontsize=9); ax.set_ylabel('r(k)'); ax.set_ylim(-0.1, 0.3)
axs[0].legend(frameon=False, fontsize=7.5); axs[-1].set_xlabel('Lag (components in reading order, same column; crosses line boundaries)')
fig.suptitle('C. Component-level autocorrelation over 300 components (position-in-line profile and column trend removed)', fontsize=10, x=0.01, ha='left'); save(fig, 'C_component_acf')
fig, axs = plt.subplots(2, 2, figsize=(11, 7), sharex=True)
for ax, tg in zip(axs.flat, TAGS):
    g = SC[SC.series == tg]; ax.fill_between(g.period_components, 0, g.N1_hi / g.N1_mean, color=GB, lw=0, label='N1 pointwise 97.5 %'); ax.axhline(RES[tg]['critC'], color='#b3261e', lw=0.8, ls=':', label='N1 family-wise 95 %')
    ax.plot(g.period_components, g.power / g.N1_mean, '-o', color=CLR, ms=3, label='observed / N1 mean'); ax.plot(g.period_components, g.power / g.N3_mean, '-s', color='#eb6834', ms=3, label='observed / N3 mean')
    ax.plot(g.period_components, g.N3_hi / g.N3_mean, '--', color='#eb6834', lw=0.8, label='N3 pointwise 97.5 %'); ax.axhline(RES[tg]['critC3'], color='#eb6834', lw=0.8, ls=':', label='N3 family-wise 95 %'); ax.set_xscale('log'); ax.set_title(TITLE[tg], fontsize=9.5); ax.set_ylim(0, None)
    ax.set_xticks([40, 60, 100, 150, 200, 300]); ax.set_xticklabels(['40', '60', '100', '150', '200', '300'])
for ax in axs[-1]: ax.set_xlabel('Period (components)')
for ax in axs[:, 0]: ax.set_ylabel('Mean power / N1 null mean')
axs[0, 0].legend(frameon=False, fontsize=7.5); fig.suptitle('D. Component-level periodogram averaged over columns, periods 40–300 components\nN1: line shuffle (conservative); N3: real within-line structure + AR(1) line-to-line drift (fair reference)', fontsize=10, x=0.01, ha='left'); save(fig, 'D_component_spectrum')
fig, axs = plt.subplots(1, 2, figsize=(11, 4), sharey=True)
for ax, (cw, cf, lab) in zip(axs, (('component_window_80_125_vs_N3', 'component_all_periods_vs_N3', 'Component spectrum vs N3'), ('line_window_2p5_4p5_vs_N2', 'line_all_periods_vs_N2', 'Line spectrum vs N2 (AR(1))'))):
    for jit, ls_ in ((0, '-'), (20, '--')):
        g = PW2[PW2.jitter_sd_components == jit]; ax.plot(g.amplitude_sd, g[cw], ls_, marker='o', color=CLR, label=f'window test, cycle 100{" ± 20" if jit else ""}'); ax.plot(g.amplitude_sd, g[cf], ls_, marker='s', color='#eb6834', label=f'all-periods test, cycle 100{" ± 20" if jit else ""}')
    ax.axhline(0.05, color='#9a9994', lw=0.6, ls=':'); ax.set_xlabel('Injected sawtooth half-amplitude (× SD of darkness residual)'); ax.set_title(lab, fontsize=9.5); ax.set_xticks([0, 0.1, 0.2, 0.3, 0.4])
axs[0].set_ylabel('Detection rate (95 % threshold)'); axs[0].legend(frameon=False, fontsize=7.5); axs[0].set_ylim(0, 1.02)
fig.suptitle('E. Power check: decline-and-reset cycle of ~100 components injected into the observed Wikimedia darkness series (100 simulations each; amplitude 0 = false-positive rate)', fontsize=10, x=0.01, ha='left'); save(fig, 'E_power')
t = stage('figures', t)

MA = manifest('after'); check('frozen_inputs_unchanged', (MA.sha256.values == MB.sha256.values).all(), f'{len(MA)} files')
json.dump(CHECKS, open('evidence/validation_checks.json', 'w'), indent=1); u = resource.getrusage(resource.RUSAGE_SELF)
json.dump(dict(run_id=os.path.basename(os.getcwd()), script_start_utc=START, script_end_utc=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), wall_s=round(time.perf_counter() - T0w, 1), cpu_process_s=round(time.process_time() - T0c, 1),
               cpu_user_s=u.ru_utime, cpu_system_s=u.ru_stime, peak_rss_kb=u.ru_maxrss, stages=STAGES, darkness_nan=nan_dark, n_null=dict(line=N_LINE, component=N_COMP), n_sim=N_SIM,
               seeds=f'SeedSequence({MASTER}).spawn({len(MEAS) * 3 + 1}) consumed in order: per series (wikimedia width, darkness, ink_grey, zenodo width) N1-line, N2-AR1, N1-component; last child = planned power check. Then .spawn({len(MEAS) + 1}) (added after run 1): N3 per series in the same order, last child = power check v2',
               threads={k: os.environ.get(k, 'unset') for k in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS')}, cpu_count=os.cpu_count(), python=sys.version, platform=platform.platform(),
               packages=dict(numpy=np.__version__, pandas=pd.__version__, scipy=scipy.__version__, opencv=cv2.__version__, matplotlib=matplotlib.__version__),
               code_sha256={f: sha(f'code/{f}') for f in os.listdir('code') if f.endswith('.py')}, plan_sha256=sha('analysis_plan.md'), all_checks_passed=all(v['passed'] for v in CHECKS.values())), open('run_metadata.json', 'w'), indent=1)
print('done')
