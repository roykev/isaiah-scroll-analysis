"""
Workstream B2/B3: conditional calibration of the ordered-cut scan and its column-block permutation test under
explicit data-generating scenarios, in the frozen fixed representation of the matched Wikimedia run.
Simulated data only. Replicate-level results are saved and the run is resumable.
"""
import json, os, sys, time, yaml, numpy as np, pandas as pd
from multiprocessing import Pool
from sklearn.covariance import LedoitWolf
sys.path.insert(0, 'code'); import scroll_lines as base
OUT = 'calibration'; R = '../wikimedia_matched_20261005T150210Z/results'
plan = yaml.safe_load(open('analysis_plan.yaml'))['workstream_B']
N_REP, N_PERM, SEED = plan['B2_replicates'], plan['B2_permutations'], plan['B2_seed']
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
nuis = {}
for f, y in Y.items():
    cm = np.array([y[cols == c].mean(0) for c in col_ids]); resid = y - cm[np.searchsorted(col_ids, cols)]
    Sw = LedoitWolf().fit(resid).covariance_
    off = cm - smooth_trend(cm, col_pos); Sc = LedoitWolf().fit(off).covariance_
    adj = [(i, i + 1) for i in range(len(col_ids) - 1) if col_ids[i + 1] == col_ids[i] + 1]
    rho_c = np.mean([np.corrcoef(off[i], off[j])[0, 1] if off.shape[1] > 1 else off[i, 0] * off[j, 0] / off[:, 0].var() for i, j in adj])
    rl = []
    for c in col_ids:
        r = resid[cols == c]
        if len(r) > 2: rl.append(np.mean([np.corrcoef(r[:-1, j], r[1:, j])[0, 1] for j in range(r.shape[1])]))
    rho_l = float(np.nanmean(rl))
    nuis[f] = dict(d=int(y.shape[1]), Sigma_within=Sw, Sigma_column=Sc, rho_column_lag1=float(rho_c), rho_line_lag1=rho_l,
                   within_total_var=float(np.trace(Sw)), column_offset_total_var=float(np.trace(Sc)))
json.dump({f: {k: v for k, v in n.items() if not isinstance(v, np.ndarray)} for f, n in nuis.items()}, open(f'{OUT}/b2_nuisance_estimates.json', 'w'), indent=1)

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
patterns = [('constant', None), ('linear_drift', None), ('nonlinear_drift', None), ('step', 12), ('step', 27), ('step', 42), ('linear_drift_plus_step', 27)]
dependence = {'independent': dict(offsets=False, rho_c=0.0, rho_l=0.0), 'column_offsets': dict(offsets=True, rho_c=0.0, rho_l=0.0), 'correlated': dict(offsets=True, rho_c=0.5, rho_l=0.3)}
scenarios = [dict(scenario_id=f'{p}{"" if s is None else "_after" + str(s)}__{dname}', pattern=p, step_after_column=s, dependence=dname, amplitude_sd=1.0, **dcfg)
             for p, s in patterns for dname, dcfg in dependence.items()]
pd.DataFrame(scenarios).to_csv(f'{OUT}/b2_scenarios.csv', index=False)
# observed-scale context: between-part separation along the observed axis, in residual SD units (context only, not a simulation input)
context = {}
for f, y in Y.items():
    cut = {'stroke_width': first_line_after(28), 'shape_raw': first_line_after(25), 'shape_stroke_normalized': first_line_after(25)}[f]
    diff = y[cut:].mean(0) - y[:cut].mean(0); u = diff / np.linalg.norm(diff)
    context[f] = dict(observed_separation_sd_units=float(np.linalg.norm(diff) / np.sqrt(u @ nuis[f]['Sigma_within'] @ u)), sigma_along_simulated_direction=sigma_u[f])
json.dump(context, open(f'{OUT}/b2_observed_scale_context.json', 'w'), indent=1)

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
        y = y + (o @ Lc[f].T)[col_index]
    return y + np.outer(mean_curve(sc['pattern'], sc['step_after_column']) * sc['amplitude_sd'] * sigma_u[f], direction[f])
def replicate(args):
    f, sc, rep = args; rng = np.random.default_rng([SEED, hash(sc['scenario_id']) % (2 ** 31), FEATURES.index(f), rep])
    y = generate(f, sc, rng); units = base.make_units(y * counts[:, None], counts, table)   # line means weighted by component counts, as in the frozen scan
    c, fmax, curve = base.strongest_cut(units, margin)
    t = base.block_permutation_test(units, units['column'], margin, fmax, N_PERM, rng)
    left = int(units['last_line'][c - 1]); true = first_line_after(sc['step_after_column']) - 1 if sc['pattern'] == 'step' else (first_line_after(27) - 1 if 'step' in sc['pattern'] else None)
    return dict(feature=f, scenario_id=sc['scenario_id'], replicate=rep, F_like_max=fmax, p=t['p'], cut_left_global_line=left, cut_left_column=int(cols[left]), cut_left_line=int(lines['line'][left]),
                true_step_left_global_line=true, cut_error_lines=(left - true) if true is not None else np.nan, status='ok')
if __name__ == '__main__':
    path = f'{OUT}/b2_replicates.csv'; done = pd.read_csv(path) if os.path.exists(path) else pd.DataFrame(columns=['feature', 'scenario_id', 'replicate'])
    have = set(zip(done['feature'], done['scenario_id'], done['replicate'])) if len(done) else set()
    jobs = [(f, sc, r) for f in FEATURES for sc in scenarios for r in range(N_REP) if (f, sc['scenario_id'], r) not in have]
    print(f'{len(jobs)} replicates to run ({len(have)} done)', flush=True); t0 = time.time()
    with Pool(16) as pool:
        for k, row in enumerate(pool.imap_unordered(replicate, jobs, chunksize=4)):
            done = pd.concat([done, pd.DataFrame([row])], ignore_index=True)
            if k % 200 == 199: done.to_csv(path, index=False); print(f'{k + 1}/{len(jobs)} {time.time() - t0:.0f}s', flush=True)
    done.to_csv(path, index=False); print('done', time.time() - t0)
