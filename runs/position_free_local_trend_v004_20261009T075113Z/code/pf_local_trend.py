"""v004: local trends along the scroll with column-block and sheet-block permutation nulls. Run from the run directory."""
import hashlib, json, os, sys, time, zipfile
import numpy as np, pandas as pd, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from scipy.stats import rankdata
T0 = time.time(); N_PERM = int(os.environ.get('PF_NPERM', 9999)); N_BOOT = int(os.environ.get('PF_NBOOT', 999)); MASTER = 20261009; KS = (3, 5); WINDOWS = (10, 5)
P = '../position_free_units_v002_20261009T061328Z'; S = pd.read_csv(f'{P}/tables/unit_scores.csv')
SHEETS = {'wikimedia_matched': '../wikimedia_matched_20261005T150210Z/results/sheet_map_used.csv', 'zenodo_cleaned': '../zenodo_isaiah_20261005T142538Z/results/sheet_map_used.csv'}

def spearman_abs(y, c):  # |Spearman| via ranks (fast, no ties handling needed beyond rankdata average)
    r1, r2 = rankdata(y), rankdata(c); return abs(np.corrcoef(r1, r2)[0, 1])

class Series:
    def __init__(self, t, sheet_map):
        self.col = t['physical_column'].values; lic = t.groupby('physical_column')['last_line'].transform('max').values
        self.x = self.col + (t['first_line'].values - 1) / lic; self.Y = t[['pc1', 'pc2', 'pc3']].values
        self.cols = np.unique(self.col); self.ci = np.searchsorted(self.cols, self.col); self.nc = len(self.cols); self.n = len(t)
        sm = pd.read_csv(sheet_map); sm = sm[sm['variant'].isin(['wikimedia_matched', 'binet_cleaned'])]
        self.sheet_of_col = {c: int(s) for s, cs in zip(sm['sheet'], sm['available_columns']) for c in json.loads(cs)}
        self.sheets = sorted(set(self.sheet_of_col.values())); self.sheet_cols = [[c for c in self.cols if self.sheet_of_col[c] == s] for s in self.sheets]
        assert sum(len(v) for v in self.sheet_cols) == self.nc
        # LOWESS weights at the data points (for robustifying) and at the column centres (for slopes): tricube over the k nearest units, computed once per permutation of x
    def stats(self, x, ci, y):
        """all statistics for scores y at positions x (unit column index ci); returns dict with profiles."""
        m = np.bincount(ci, weights=y, minlength=self.nc) / np.bincount(ci, minlength=self.nc)
        out = {}
        for k in KS:
            cs = np.cumsum(np.r_[0, m]); after = (cs[k + np.arange(self.nc - 2 * k + 1) + k] - cs[k + np.arange(self.nc - 2 * k + 1)]) / k; before = (cs[np.arange(self.nc - 2 * k + 1) + k] - cs[np.arange(self.nc - 2 * k + 1)]) / k
            out[f'contrast_k{k}'] = after - before                                # boundary after present column index k-1 .. nc-k-1
        out['slope'] = self.lowess_slope(x, y); return out
    def lowess_slope(self, x, y):
        n = len(x); k = int(np.ceil(0.3 * n)); xc = self.cols.astype(float) + 0.5
        d = np.abs(x[None, :] - x[:, None]); h = np.sort(d, 1)[:, k - 1]; W = np.clip(1 - (d / h[:, None]) ** 3, 0, 1) ** 3; rw = np.ones(n)
        for it in range(3):
            w = W * rw[None, :]; fit = self.wls(w, x, y, x)[0]
            if it < 2: r = y - fit; s6 = 6 * np.median(np.abs(r)) or 1e-9; rw = np.clip(1 - (r / s6) ** 2, 0, 1) ** 2
        dc = np.abs(x[None, :] - xc[:, None]); hc = np.sort(dc, 1)[:, k - 1]; Wc = np.clip(1 - (dc / hc[:, None]) ** 3, 0, 1) ** 3 * rw[None, :]
        return self.wls(Wc, x, y, xc)[1]
    @staticmethod
    def wls(w, x, y, x0):
        """vectorised local-linear weighted least squares: rows = evaluation points; returns (fitted value, slope)."""
        sw = w.sum(1); sx = (w * x).sum(1) / sw; sy = (w * y).sum(1) / sw; dx = x[None, :] - sx[:, None]
        sxx = (w * dx ** 2).sum(1); sxy = (w * dx * (y[None, :] - sy[:, None])).sum(1); b = sxy / np.where(sxx > 0, sxx, np.nan); a = sy + b * (x0 - sx)
        return a, b
    def select_and_stats(self, perm_cols):
        """perm_cols: array mapping present-column index -> new present-column index (identity = observed). Axis chosen by |Spearman| after the permutation."""
        ci = perm_cols[self.ci]; col = self.cols[ci]; x = col + (self.x - self.col)       # units keep their within-column offset
        sp = [spearman_abs(self.Y[:, j], col) for j in range(3)]; j = int(np.argmax(sp)); o = np.argsort(x)
        st = self.stats(x[o], ci[o], self.Y[o, j]); st['spearman'] = sp[j]; st['axis'] = j + 1; return st

def perm_columns(rng, ser, kind):
    if kind == 'column_block': return rng.permutation(ser.nc)
    order = rng.permutation(len(ser.sheets)); new = np.concatenate([ser.sheet_cols[i] for i in order]); return np.searchsorted(ser.cols, new).argsort()  # column at old index -> new index

def transition_fits(x, y, cols, rng):
    """constant / linear / step / flat-ramp-flat by least squares; breakpoints by grid; bootstrap within columns."""
    def rss_step(x, y):
        best = (np.inf, None)
        for b in (cols[:-1] + cols[1:]) / 2:
            X = np.column_stack([np.ones_like(x), x >= b]); r = y - X @ np.linalg.lstsq(X, y, rcond=None)[0]; best = min(best, (r @ r, b), key=lambda t: t[0])
        return best
    g = np.arange(cols.min() + 0.5, cols.max() + 0.5, 0.5); pairs = np.array([(a, b) for i, a in enumerate(g) for b in g[i + 2:]])
    Z = np.clip((x[None, :] - pairs[:, :1]) / (pairs[:, 1:] - pairs[:, :1]), 0, 1)        # ramp regressor for every (a, b) pair, every unit
    def rss_ramp(x, y, idx=None):
        """RSS of y ~ 1 + ramp(a, b) for all pairs at once (closed form of the two-parameter regression); idx = bootstrap indices into the precomputed regressors."""
        Zs = Z if idx is None else Z[:, idx]; yc = y - y.mean(); Zc = Zs - Zs.mean(1, keepdims=True); szz = (Zc ** 2).sum(1); szy = Zc @ yc
        rss = yc @ yc - np.where(szz > 0, szy ** 2 / np.where(szz > 0, szz, 1), 0); i = int(np.argmin(rss)); return rss[i], pairs[i, 0], pairs[i, 1]
    c = y - y.mean(); rss_c = c @ c; X = np.column_stack([np.ones_like(x), x]); r = y - X @ np.linalg.lstsq(X, y, rcond=None)[0]; rss_l = r @ r
    rs, cut = rss_step(x, y); rr, a, b = rss_ramp(x, y)
    boots = []
    ci = np.searchsorted(cols, np.floor(x)); idx_by_col = [np.where(ci == i)[0] for i in range(len(cols))]
    for _ in range(N_BOOT):
        idx = np.concatenate([rng.choice(g, len(g), replace=True) for g in idx_by_col]); _, a_, b_ = rss_ramp(x[idx], y[idx], idx); boots.append((a_, b_, b_ - a_))
    B = np.array(boots); q = lambda v: np.percentile(v, [2.5, 97.5])
    return dict(rss_constant=rss_c, rss_linear=rss_l, rss_step=rs, step_cut=cut, rss_ramp=rr, ramp_start=a, ramp_end=b, ramp_width=b - a, ramp_start_ci=q(B[:, 0]).tolist(), ramp_end_ci=q(B[:, 1]).tolist(), ramp_width_ci=q(B[:, 2]).tolist(), ramp_vs_step_rss_ratio=rr / rs, step_vs_constant=rs / rss_c, ramp_vs_constant=rr / rss_c)

tests, profiles, fits = [], [], []
cases = [(s, f, w) for s in ('wikimedia_matched', 'zenodo_cleaned') for f in ('shape_raw', 'shape_stroke_normalized') for w in WINDOWS]
ss_master = np.random.SeedSequence(MASTER); children = ss_master.spawn(len(cases) * 3)
for ic, (s, f, w) in enumerate(cases):
    t = S[(S.source == s) & (S.family == f) & (S.window == w)].reset_index(drop=True); ser = Series(t, SHEETS[s]); obs = ser.select_and_stats(np.arange(ser.nc))
    row = dict(source=s, family=f, window=w, n_units=ser.n, axis=f'pc{obs["axis"]}', spearman=obs['spearman'], **{f'max_abs_contrast_k{k}': float(np.abs(obs[f'contrast_k{k}']).max()) for k in KS}, max_abs_slope=float(np.nanmax(np.abs(obs['slope']))))
    for inull, kind in enumerate(('column_block', 'sheet_block')):
        rng = np.random.default_rng(children[ic * 3 + inull]); null = {f'contrast_k{k}': np.empty(N_PERM) for k in KS}; null['slope'] = np.empty(N_PERM); null['spearman'] = np.empty(N_PERM)
        for p in range(N_PERM):
            st = ser.select_and_stats(perm_columns(rng, ser, kind))
            for k in KS: null[f'contrast_k{k}'][p] = np.abs(st[f'contrast_k{k}']).max()
            null['slope'][p] = np.nanmax(np.abs(st['slope'])); null['spearman'][p] = st['spearman']
        pv = lambda name, o: float((1 + (null[name] >= o).sum()) / (N_PERM + 1))
        row[f'p_spearman_{kind}'] = pv('spearman', obs['spearman']); row[f'p_slope_{kind}'] = pv('slope', row['max_abs_slope'])
        for k in KS: row[f'p_contrast_k{k}_{kind}'] = pv(f'contrast_k{k}', row[f'max_abs_contrast_k{k}']); row[f'band95_contrast_k{k}_{kind}'] = float(np.percentile(null[f'contrast_k{k}'], 95))
        row[f'band95_slope_{kind}'] = float(np.percentile(null['slope'], 95)); row[f'null_spearman_95_{kind}'] = float(np.percentile(null['spearman'], 95))
        print(f'[{time.time()-T0:7.1f}s] {s} {f} w{w} {kind}: p spearman {row[f"p_spearman_{kind}"]:.4f} slope {row[f"p_slope_{kind}"]:.4f} contrast k3 {row[f"p_contrast_k3_{kind}"]:.4f} k5 {row[f"p_contrast_k5_{kind}"]:.4f}', flush=True)
    tests.append(row)
    for k in KS:
        bnd = ser.cols[k - 1: ser.nc - k]                       # boundary after this present column
        for i, v in enumerate(obs[f'contrast_k{k}']): profiles.append(dict(source=s, family=f, window=w, statistic=f'contrast_k{k}', position=float((ser.cols[k - 1 + i] + ser.cols[k + i]) / 2), after_column=int(bnd[i]), value=float(v), band95_column_block=row[f'band95_contrast_k{k}_column_block'], band95_sheet_block=row[f'band95_contrast_k{k}_sheet_block']))
    for c, v in zip(ser.cols, obs['slope']): profiles.append(dict(source=s, family=f, window=w, statistic='slope', position=float(c + 0.5), after_column=int(c), value=float(v), band95_column_block=row['band95_slope_column_block'], band95_sheet_block=row['band95_slope_sheet_block']))
    if w == 10:
        rng = np.random.default_rng(children[ic * 3 + 2]); o = np.argsort(ser.x); fr = transition_fits(ser.x[o], ser.Y[o, obs['axis'] - 1], ser.cols.astype(float), rng); fits.append(dict(source=s, family=f, window=w, axis=f'pc{obs["axis"]}', **fr))
        print(f'[{time.time()-T0:7.1f}s] fits: step at {fr["step_cut"]}, ramp {fr["ramp_start"]:.1f}-{fr["ramp_end"]:.1f} (width CI {fr["ramp_width_ci"]}), ramp/step RSS {fr["ramp_vs_step_rss_ratio"]:.3f}', flush=True)
TT = pd.DataFrame(tests); TT.to_csv('tables/local_trend_tests.csv', index=False); PR = pd.DataFrame(profiles); PR.to_csv('tables/profiles.csv', index=False); FT = pd.DataFrame(fits); FT.to_csv('tables/transition_fits.csv', index=False)

# figure: for the 10-line units, contrast k=3 and slope profiles with both bands
cases10 = [c for c in cases if c[2] == 10]; fig, axes = plt.subplots(len(cases10), 2, figsize=(18, 3.8 * len(cases10)), sharex=True)
for i, (s, f, w) in enumerate(cases10):
    for j, stat in enumerate(('contrast_k3', 'slope')):
        g = PR[(PR.source == s) & (PR.family == f) & (PR.window == w) & (PR.statistic == stat)]; ax = axes[i, j]; r = TT[(TT.source == s) & (TT.family == f) & (TT.window == w)].iloc[0]
        ax.plot(g['position'], g['value'], 'k-o', ms=3, lw=1.2); ax.axhline(0, color='0.5', lw=0.6)
        for b, c_, lab in ((g['band95_column_block'].iloc[0], 'C0', 'column-block 95% simultaneous band'), (g['band95_sheet_block'].iloc[0], 'C3', 'sheet-block 95% simultaneous band')): ax.axhline(b, color=c_, ls='--', lw=1, label=lab); ax.axhline(-b, color=c_, ls='--', lw=1)
        for gcol in (16, 46): ax.axvspan(gcol - 0.5, gcol + 0.5, color='0.9', lw=0)
        pcb, psb = (r['p_contrast_k3_column_block'], r['p_contrast_k3_sheet_block']) if stat == 'contrast_k3' else (r['p_slope_column_block'], r['p_slope_sheet_block'])
        ax.set_title(f'{s} | {f} | 10-line units, {r["axis"]} | {"window contrast k=3 (next 3 cols − previous 3)" if stat == "contrast_k3" else "LOWESS local slope at column centres"} | p(max) column-block {pcb:.4f}, sheet-block {psb:.4f}', fontsize=8)
        if i == 0 and j == 0: ax.legend(fontsize=7)
for ax in axes[-1]: ax.set_xlabel('position (physical column)'); ax.set_xticks(range(1, 55, 3))
fig.suptitle('Local trend statistics along the scroll with block-permutation bands (9,999 permutations each; axis re-selected inside every permutation; conditional on the fixed representation)', fontsize=10); fig.tight_layout(); fig.savefig('figures/local_trends.png', dpi=100); plt.close(fig)
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); RUN = os.path.basename(os.getcwd())
json.dump(dict(run_id=RUN, parent='position_free_units_v002_20261009T061328Z', n_perm=N_PERM, n_boot=N_BOOT, master_seed=MASTER, code_sha256={x: sha(f'code/{x}') for x in os.listdir('code') if x.endswith('.py')}, plan_sha256=sha('analysis_plan.md'), python=sys.version, numpy=np.__version__, pandas=pd.__version__, seconds=round(time.time() - T0, 1), finished_utc=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())), open('run_metadata.json', 'w'), indent=1)
print('done', round(time.time() - T0, 1))
