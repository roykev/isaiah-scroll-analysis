"""
Section 5 (stage 3): dependence-aware calibration, conditional on the fixed matched-Wikimedia representation.
Derived from required_validation B2. Adds detrended dependence diagnostics, an explicit dependence grid, two amplitudes,
199 permutations, 500 replicates, and a descriptive step-vs-spline fit ratio per replicate.
Original header: Workstream B2/B3: conditional calibration of the ordered-cut scan and its column-block permutation test under
explicit data-generating scenarios, in the frozen fixed representation of the matched Wikimedia run.
Simulated data only. Replicate-level results are saved and the run is resumable.
"""
import json, os, sys, time, numpy as np, pandas as pd
from multiprocessing import Pool
from sklearn.covariance import LedoitWolf
sys.path.insert(0, 'code'); import scroll_lines as base
OUT = 'calibration'; R = '../wikimedia_matched_20261005T150210Z/results'
CFG = json.load(open('config.json'))['calibration']
N_REP, N_PERM, SEED = CFG['replicates'], CFG['permutations'], 0
FEATURES = ('stroke_width', 'shape_raw', 'shape_stroke_normalized')

# ---------- frozen geometry and line-level vectors
lines = pd.read_csv(f'{R}/line_features.csv'); comp = pd.read_csv(f'{R}/component_features.csv.gz')
# the matched run exported no shape-vector file; its representation is refitted here from the verified measurement cache
# (same letters, seed 0, same settings) and checked against the run's own scan maximum
cache = np.load('../isaiah_run_20261005T112916Z/results/cache/letters_c12.npz', allow_pickle=True)
cached = pd.DataFrame({k: cache[k] for k in cache['meta_columns']}); keep_cols = sorted(lines['physical_column'].unique())
li_all, _ = base.index_lines(cached); used = (li_all >= 0) & cached['column'].isin(keep_cols).values
assert used.sum() == len(comp) and (cached.loc[used, 'x'].values == comp['x'].values).all()
hog_raw, hog_norm = cache['hog_raw'][used], cache['hog_thin'][used]
vec = {'shape_raw': base.apply_letter_model(hog_raw, base.fit_letter_model(hog_raw, seed=0))[1], 'shape_stroke_normalized': base.apply_letter_model(hog_norm, base.fit_letter_model(hog_norm, seed=0))[1]}
n_lines = len(lines); gl = comp['global_line'].values; counts = np.bincount(gl, minlength=n_lines).astype(float)
assert (counts == lines['n_components'].values).all()
table = lines[['physical_column', 'line']].rename(columns={'physical_column': 'column'}).assign(line=lambda d: d['line'] - 1)
cols = lines['physical_column'].values
_cs = pd.read_csv(f'{R}/cut_summary.csv'); _cs = _cs[_cs['unit_lines'] == 1].set_index('feature')
def line_means(x):
    s = np.stack([np.bincount(gl, weights=x[:, j], minlength=n_lines) for j in range(x.shape[1])], 1); return s / counts[:, None]
w = comp['stroke_rel'].values
Y = {'stroke_width': line_means(((w - w.mean()) / w.std())[:, None]), 'shape_raw': line_means(vec['shape_raw']), 'shape_stroke_normalized': line_means(vec['shape_stroke_normalized'])}
for _f, _y in Y.items():   # representation check: the recomputed scan maximum equals the frozen run's
    _u = base.make_units(_y * counts[:, None], counts, table); _m = base.margin_for(_u)
    assert np.isclose(base.strongest_cut(_u, _m)[1], _cs.loc[_f, 'F_like_max']), (_f, base.strongest_cut(_u, _m)[1], _cs.loc[_f, 'F_like_max'])

# ---------- nuisance estimates (within-column residuals, column offsets after a smooth trend, lag correlations)
def smooth_trend(y, pos, df=4):
    knots = np.quantile(pos, np.linspace(0, 1, df + 1)[1:-1]); X = np.column_stack([np.ones_like(pos), pos] + [np.maximum(pos - k, 0) ** 3 for k in knots])
    beta = np.linalg.lstsq(X, y, rcond=None)[0]; return X @ beta
col_ids = np.unique(cols); col_pos = np.array([np.mean(np.where(cols == c)[0]) for c in col_ids]) / n_lines
def ncs_basis(t, knots):
    K = len(knots); d = lambda k: (np.maximum(t - knots[k], 0) ** 3 - np.maximum(t - knots[-1], 0) ** 3) / (knots[-1] - knots[k]); dK = d(K - 2)
    return np.column_stack([np.ones_like(t), t] + [d(k) - dK for k in range(K - 2)])
def detrend(cm, pos, how):
    if how == 'none': return cm - cm.mean(0)
    X = np.column_stack([np.ones_like(pos), pos]) if how == 'linear' else ncs_basis(pos, np.quantile(pos, [0, 1 / 3, 2 / 3, 1]))
    return cm - X @ np.linalg.lstsq(X, cm, rcond=None)[0]
nuis, diag_rows = {}, []
for f, y in Y.items():
    cm = np.array([y[cols == c].mean(0) for c in col_ids]); resid = y - cm[np.searchsorted(col_ids, cols)]
    Sw = LedoitWolf().fit(resid).covariance_
    adj = [(i, i + 1) for i in range(len(col_ids) - 1) if col_ids[i + 1] == col_ids[i] + 1]
    rl = []
    for c in col_ids:
        r = resid[cols == c]
        if len(r) > 2: rl.append(np.mean([np.corrcoef(r[:-1, j], r[1:, j])[0, 1] for j in range(r.shape[1])]))
    rho_l = float(np.nanmean(rl))
    for how in ('none', 'linear', 'spline'):
        off = detrend(cm, col_pos, how); Sc = LedoitWolf().fit(off).covariance_
        rho_c = float(np.mean([np.corrcoef(off[i], off[j])[0, 1] if off.shape[1] > 1 else off[i, 0] * off[j, 0] / off[:, 0].var() for i, j in adj]))
        diag_rows.append(dict(feature=f, detrending=how, column_offset_total_var=float(np.trace(Sc)), offset_to_within_ratio=float(np.trace(Sc) / np.trace(Sw)), rho_column_lag1=rho_c, rho_line_lag1=rho_l, n_adjacent_pairs=len(adj)))
        if how == 'spline': nuis[f] = dict(d=int(y.shape[1]), Sigma_within=Sw, Sigma_column=Sc, rho_column_lag1=rho_c, rho_line_lag1=rho_l, within_total_var=float(np.trace(Sw)), column_offset_total_var=float(np.trace(Sc)), offsets_estimated_after='spline detrending (4 df)')
pd.DataFrame(diag_rows).to_csv(f'{OUT}/s5_dependence_diagnostics.csv', index=False)
json.dump({f: {k: v for k, v in n.items() if not isinstance(v, np.ndarray)} for f, n in nuis.items()}, open(f'{OUT}/s5_nuisance_estimates.json', 'w'), indent=1)

# ---------- scenario grid (frozen in the plan)
rng0 = np.random.default_rng(SEED)
direction = {f: (lambda v: v / np.linalg.norm(v))(rng0.normal(size=nuis[f]['d'])) for f in FEATURES}
sigma_u = {f: float(np.sqrt(direction[f] @ nuis[f]['Sigma_within'] @ direction[f])) for f in FEATURES}
pos = np.arange(n_lines) / (n_lines - 1)
first_line_after = lambda c: int(np.where(cols > c)[0][0])
def mean_curve(pattern, step_col):
    if pattern == 'constant': return np.zeros(n_lines)
    if pattern == 'linear_drift': return pos
    if pattern == 'nonlinear_drift': return np.sin(np.pi * pos)
    if pattern == 'step': return (np.arange(n_lines) >= first_line_after(step_col)).astype(float)
    if pattern == 'linear_drift_plus_step': return 0.5 * pos + 0.5 * (np.arange(n_lines) >= first_line_after(27))
patterns = [('constant', None, 0.0)] + [(p, None, a) for p in ('linear_drift', 'nonlinear_drift') for a in CFG['amplitudes_sd']] + [('step', c, a) for c in (12, 27, 42) for a in CFG['amplitudes_sd']] + [('linear_drift_plus_step', 27, 1.0)]
dependence = {k: dict(offsets=v['offsets'] > 0, offset_scale=v['offsets'], rho_c=v['rho_c'], rho_l=v['rho_l']) for k, v in CFG['dependence'].items()}
scenarios = [dict(scenario_id=f'{p}{"" if c is None else "_after" + str(c)}_amp{a}__{dname}', pattern=p, step_after_column=c, dependence=dname, amplitude_sd=a, **dcfg)
             for p, c, a in patterns for dname, dcfg in dependence.items()]
pd.DataFrame(scenarios).to_csv(f'{OUT}/s5_scenarios.csv', index=False)
# observed-scale context: between-part separation along the observed axis, in residual SD units (context only, not a simulation input)
context = {}
for f, y in Y.items():
    cut = {'stroke_width': first_line_after(28), 'shape_raw': first_line_after(25), 'shape_stroke_normalized': first_line_after(25)}[f]
    diff = y[cut:].mean(0) - y[:cut].mean(0); u = diff / np.linalg.norm(diff)
    context[f] = dict(observed_separation_sd_units=float(np.linalg.norm(diff) / np.sqrt(u @ nuis[f]['Sigma_within'] @ u)), sigma_along_simulated_direction=sigma_u[f])
json.dump(context, open(f'{OUT}/s5_observed_scale_context.json', 'w'), indent=1)

# ---------- generator and one replicate
Lw = {f: np.linalg.cholesky(nuis[f]['Sigma_within'] + 1e-9 * np.eye(nuis[f]['d'])) for f in FEATURES}
Lc = {f: np.linalg.cholesky(nuis[f]['Sigma_column'] + 1e-9 * np.eye(nuis[f]['d'])) for f in FEATURES}
col_index = np.searchsorted(col_ids, cols); margin = base.margin_for(dict(counts=counts, column=cols))
def generate(f, sc, rng):
    d = nuis[f]['d']; e = rng.normal(size=(n_lines, d))
    if sc['rho_l'] > 0:
        for c in col_ids:
            idx = np.where(cols == c)[0]
            for k in range(1, len(idx)): e[idx[k]] = sc['rho_l'] * e[idx[k - 1]] + np.sqrt(1 - sc['rho_l'] ** 2) * e[idx[k]]
    y = e @ Lw[f].T
    if sc['offsets']:
        o = rng.normal(size=(len(col_ids), d))
        if sc['rho_c'] > 0:
            for k in range(1, len(col_ids)): o[k] = sc['rho_c'] * o[k - 1] + np.sqrt(1 - sc['rho_c'] ** 2) * o[k]
        y = y + sc['offset_scale'] * (o @ Lc[f].T)[col_index]
    return y + np.outer(mean_curve(sc['pattern'], sc['step_after_column']) * sc['amplitude_sd'] * sigma_u[f], direction[f])
knots_all = np.quantile(pos, [0, 1 / 3, 2 / 3, 1]); B_spline = ncs_basis(pos, knots_all)
def rss(X, y, w):
    sw = np.sqrt(w)[:, None]; b = np.linalg.lstsq(X * sw, y * sw, rcond=None)[0]; return float((((y - X @ b) ** 2) * w[:, None]).sum())
def step_vs_spline(y, w, margin):
    """Descriptive: best weighted step fit over all admissible cuts (closed form from cumulative sums) against the weighted natural-spline fit; ratio of residual sums of squares."""
    r_spline = rss(B_spline, y, w)
    ws = y * w[:, None]; S = np.cumsum(ws, 0); N = np.cumsum(w); tot = float((ws * y).sum())
    c = np.arange(margin, n_lines - margin); SA, NA = S[c - 1], N[c - 1]; SB, NB = S[-1] - SA, N[-1] - NA
    r_step = tot - ((SA ** 2).sum(1) / NA + (SB ** 2).sum(1) / NB)
    return float(r_step.min() / r_spline)
def replicate(args):
    f, sc, rep = args; rng = np.random.default_rng([SEED, hash(sc['scenario_id']) % (2 ** 31), FEATURES.index(f), rep])
    y = generate(f, sc, rng); units = base.make_units(y * counts[:, None], counts, table)
    c, fmax, curve = base.strongest_cut(units, margin)
    t = base.block_permutation_test(units, units['column'], margin, fmax, N_PERM, rng)
    left = int(units['last_line'][c - 1]); true = first_line_after(sc['step_after_column']) - 1 if sc['step_after_column'] is not None else None
    return dict(feature=f, scenario_id=sc['scenario_id'], replicate=rep, F_like_max=fmax, p=t['p'], cut_left_global_line=left, cut_left_column=int(cols[left]), cut_left_line=int(lines['line'][left]),
                true_step_left_global_line=true, cut_error_lines=(left - true) if true is not None else np.nan, step_vs_spline_rss_ratio=step_vs_spline(y, counts, margin), status='ok')
if __name__ == '__main__':
    pilot = '--pilot' in sys.argv; path = f'{OUT}/s5_replicates{"_pilot" if pilot else ""}.csv'; done = pd.read_csv(path) if os.path.exists(path) else pd.DataFrame(columns=['feature', 'scenario_id', 'replicate'])
    have = set(zip(done['feature'], done['scenario_id'], done['replicate'])) if len(done) else set()
    jobs = [(f, sc, r) for f in FEATURES for sc in scenarios for r in range(CFG['pilot_replicates'] if pilot else N_REP) if (f, sc['scenario_id'], r) not in have]
    print(f'{len(jobs)} replicates to run ({len(have)} done)', flush=True); t0 = time.time()
    new_rows = []
    with Pool(16) as pool:
        for k, row in enumerate(pool.imap_unordered(replicate, jobs, chunksize=4)):
            new_rows.append(row)
            if k % 2000 == 1999: pd.concat([done, pd.DataFrame(new_rows)], ignore_index=True).to_csv(path, index=False); print(f'{k + 1}/{len(jobs)} {time.time() - t0:.0f}s', flush=True)
    done = pd.concat([done, pd.DataFrame(new_rows)], ignore_index=True)
    done.to_csv(path, index=False); print('done', time.time() - t0)
