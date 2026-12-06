"""v003 calibration: stable seeds, gap-aware AR(1) column offsets over physical column numbers, corrected dependence grid, explicit localisation metrics.
Conditional on the fixed matched-Wikimedia representation (line means of the frozen fitted representation). Simulated data only."""
import hashlib, json, os, sys, time, numpy as np, pandas as pd
from multiprocessing import Pool
from sklearn.covariance import LedoitWolf
sys.path.insert(0, 'code'); import scroll_lines as base
CFG = json.load(open('config.json')); CAL = CFG['calibration']; MASTER = CFG['master_seed']; OUT = 'calibration'
FEATURES = ('stroke_width', 'shape_raw', 'shape_stroke_normalized')
R = '../wikimedia_matched_20261005T150210Z/results'

# ---------- frozen geometry and representation (identical construction to v001; checked against the frozen scan maxima)
lines = pd.read_csv(f'{R}/line_features.csv'); comp = pd.read_csv(f'{R}/component_features.csv.gz')
cache = np.load('../isaiah_run_20261005T112916Z/results/cache/letters_c12.npz', allow_pickle=True); cached = pd.DataFrame({k: cache[k] for k in cache['meta_columns']})
keep_cols = sorted(lines['physical_column'].unique()); li_all, _ = base.index_lines(cached); used = (li_all >= 0) & cached['column'].isin(keep_cols).values
hog = {'shape_raw': cache['hog_raw'][used], 'shape_stroke_normalized': cache['hog_thin'][used]}
n_lines = len(lines); gl = comp['global_line'].values; counts = np.bincount(gl, minlength=n_lines).astype(float); cols = lines['physical_column'].values
table = lines[['physical_column', 'line']].rename(columns={'physical_column': 'column'}).assign(line=lambda d: d['line'] - 1)
lm = lambda x: np.stack([np.bincount(gl, weights=x[:, j], minlength=n_lines) for j in range(x.shape[1])], 1) / counts[:, None]
w = comp['stroke_rel'].values; Y = {'stroke_width': lm(((w - w.mean()) / w.std())[:, None])}
for f, h in hog.items(): Y[f] = lm(base.apply_letter_model(h, base.fit_letter_model(h, seed=0))[1])
cs = pd.read_csv(f'{R}/cut_summary.csv'); cs = cs[cs['unit_lines'] == 1].set_index('feature'); margin = base.margin_for(dict(counts=counts, column=cols))
for f, y in Y.items():
    assert np.isclose(base.strongest_cut(base.make_units(y * counts[:, None], counts, table), margin)[1], cs.loc[f, 'F_like_max'])
col_ids = np.unique(cols); col_pos = np.array([np.mean(np.where(cols == c)[0]) for c in col_ids]) / n_lines; col_index = np.searchsorted(col_ids, cols)
lines_in = lines.groupby('physical_column')['line'].transform('max').values

# ---------- nuisance: spline-detrended offsets covariance; serial parameters from the audit table
def ncs(t, k):
    d = lambda j: (np.maximum(t - k[j], 0) ** 3 - np.maximum(t - k[-1], 0) ** 3) / (k[-1] - k[j]); dK = d(len(k) - 2); return np.column_stack([np.ones_like(t), t] + [d(j) - dK for j in range(len(k) - 2)])
audit = pd.read_csv(f'{OUT}/dependence_audit.csv').set_index(['feature', 'detrending'])
nuis = {}
for f, y in Y.items():
    cm = np.array([y[cols == c].mean(0) for c in col_ids]); resid = y - cm[col_index]; Sw = LedoitWolf().fit(resid).covariance_
    X = ncs(col_pos, np.quantile(col_pos, [0, 1 / 3, 2 / 3, 1])); off = cm - X @ np.linalg.lstsq(X, cm, rcond=None)[0]; Sc = LedoitWolf().fit(off).covariance_
    nuis[f] = dict(d=int(y.shape[1]), Sigma_within=Sw, Sigma_column=Sc, within_total_var=float(np.trace(Sw)), column_offset_total_var=float(np.trace(Sc)),
                   rho_c_linear=float(audit.loc[(f, 'linear'), 'pooled_per_dimension_lag1']), rho_c_spline=float(audit.loc[(f, 'spline'), 'pooled_per_dimension_lag1']), rho_l=float(audit.loc[(f, 'spline'), 'within_column_line_lag1_pooled']))
json.dump({f: {k: v for k, v in n.items() if not isinstance(v, np.ndarray)} for f, n in nuis.items()}, open(f'{OUT}/nuisance_estimates.json', 'w'), indent=1)
Lw = {f: np.linalg.cholesky(nuis[f]['Sigma_within'] + 1e-9 * np.eye(nuis[f]['d'])) for f in FEATURES}; Lc = {f: np.linalg.cholesky(nuis[f]['Sigma_column'] + 1e-9 * np.eye(nuis[f]['d'])) for f in FEATURES}

# ---------- scenarios
def dep_settings(f):
    return {'D1_independent_offsets_estimated_cov': dict(offset_scale=1.0, rho_c=0.0, rho_l=0.0), 'D2lin_serial_linear_detrended': dict(offset_scale=1.0, rho_c=nuis[f]['rho_c_linear'], rho_l=nuis[f]['rho_l']),
            'D2spl_serial_spline_detrended': dict(offset_scale=1.0, rho_c=nuis[f]['rho_c_spline'], rho_l=nuis[f]['rho_l']), 'D3_stress': dict(offset_scale=2.0, rho_c=0.5, rho_l=0.3)}
patterns = [('constant', None, 0.0)] + [(p, None, a) for p in ('linear_drift', 'nonlinear_drift') for a in CAL['amplitudes_sd']] + [('step', c, a) for c in (12, 27, 42) for a in CAL['amplitudes_sd']] + [('linear_drift_plus_step', 27, 1.0)]
scenarios = [dict(scenario_id=f'{p}{"" if c is None else "_after" + str(c)}_amp{a}__{d}', pattern=p, step_after_column=c, dependence=d, amplitude_sd=a) for p, c, a in patterns for d in dep_settings('stroke_width')]
rows = [dict(s, feature=f, **dep_settings(f)[s['dependence']]) for s in scenarios for f in FEATURES]; pd.DataFrame(rows).to_csv(f'{OUT}/scenarios.csv', index=False)
rng0 = np.random.default_rng(MASTER); direction = {f: (lambda v: v / np.linalg.norm(v))(rng0.normal(size=nuis[f]['d'])) for f in FEATURES}
sigma_u = {f: float(np.sqrt(direction[f] @ nuis[f]['Sigma_within'] @ direction[f])) for f in FEATURES}
np.savez(f'{OUT}/signal_directions.npz', **direction); json.dump({f: dict(sigma_along_direction=sigma_u[f], definition='seeded random unit vector in the representation; amplitude unit = residual SD along it') for f in FEATURES}, open(f'{OUT}/signal_definition.json', 'w'), indent=1)
pos = np.arange(n_lines) / (n_lines - 1); first_line_after = lambda c: int(np.where(cols > c)[0][0])
def mean_curve(pattern, step_col):
    if pattern == 'constant': return np.zeros(n_lines)
    if pattern == 'linear_drift': return pos
    if pattern == 'nonlinear_drift': return np.sin(np.pi * pos)
    if pattern == 'step': return (np.arange(n_lines) >= first_line_after(step_col)).astype(float)
    return 0.5 * pos + 0.5 * (np.arange(n_lines) >= first_line_after(27)).astype(float)

# ---------- seeds
def seed_entropy(scenario_id, feature, rep):
    return int(hashlib.sha256(f'{MASTER}|{scenario_id}|{feature}|{rep}'.encode()).hexdigest()[:32], 16)
def streams(scenario_id, feature, rep):
    ss = np.random.SeedSequence(seed_entropy(scenario_id, feature, rep)); a, b = ss.spawn(2); return np.random.default_rng(a), np.random.default_rng(b)

# ---------- generator: AR(1) offsets over physical column numbers 1..54 (gaps count as steps), AR(1) lines within columns
def generate(f, sc, rng):
    d = nuis[f]['d']; e = rng.normal(size=(n_lines, d)); rl = sc['rho_l']
    if rl != 0:
        for c in col_ids:
            idx = np.where(cols == c)[0]
            for k in range(1, len(idx)): e[idx[k]] = rl * e[idx[k - 1]] + np.sqrt(1 - rl ** 2) * e[idx[k]]
    y = e @ Lw[f].T
    if sc['offset_scale'] > 0:
        o = rng.normal(size=(54, d)); rc = sc['rho_c']
        if rc != 0:
            for k in range(1, 54): o[k] = rc * o[k - 1] + np.sqrt(1 - rc ** 2) * o[k]
        y = y + sc['offset_scale'] * (o @ Lc[f].T)[cols - 1]
    return y + np.outer(mean_curve(sc['pattern'], sc['step_after_column']) * sc['amplitude_sd'] * sigma_u[f], direction[f])

knots_all = np.quantile(pos, [0, 1 / 3, 2 / 3, 1]); B_spline = ncs(pos, knots_all)
def rss(X, y, w): sw = np.sqrt(w)[:, None]; b = np.linalg.lstsq(X * sw, y * sw, rcond=None)[0]; return float((((y - X @ b) ** 2) * w[:, None]).sum())
def step_vs_spline(y, w):
    r_spline = rss(B_spline, y, w); ws = y * w[:, None]; S = np.cumsum(ws, 0); N = np.cumsum(w); tot = float((ws * y).sum())
    c = np.arange(margin, n_lines - margin); SA, NA = S[c - 1], N[c - 1]; SB, NB = S[-1] - SA, N[-1] - NA
    return float((tot - ((SA ** 2).sum(1) / NA + (SB ** 2).sum(1) / NB)).min() / r_spline)
def cut_position(left_global):
    return float(cols[left_global] + lines['line'].values[left_global] / lines_in[left_global])
def replicate(args):
    f, sc, rep = args; sc = dict(sc, **dep_settings(f)[sc['dependence']]); rng_data, rng_perm = streams(sc['scenario_id'], f, rep)
    y = generate(f, sc, rng_data); units = base.make_units(y * counts[:, None], counts, table); c, fmax, curve = base.strongest_cut(units, margin)
    t = base.block_permutation_test(units, units['column'], margin, fmax, CAL['permutations'], rng_perm)
    left = int(units['last_line'][c - 1]); cutpos = cut_position(left)
    out = dict(feature=f, scenario_id=sc['scenario_id'], replicate=rep, F_like_max=fmax, p=t['p'], cut_left_global_line=left, cut_left_column=int(cols[left]), cut_left_line=int(lines['line'][left]), cut_position_columns=cutpos, step_vs_spline_rss_ratio=step_vs_spline(y, counts), status='ok')
    if sc['step_after_column'] is not None:
        true_left = first_line_after(sc['step_after_column']) - 1; bpos = float(sc['step_after_column'] + 1)
        out.update(planted_boundary_position_columns=bpos, planted_left_global_line=true_left, signed_error_lines=left - true_left, abs_error_lines=abs(left - true_left), signed_error_columns=cutpos - bpos, abs_error_columns=abs(cutpos - bpos), within_one_column=abs(cutpos - bpos) <= 1.0, within_30_lines=abs(left - true_left) <= 30)
    return out

if __name__ == '__main__':
    pilot = '--pilot' in sys.argv; workers = int(sys.argv[sys.argv.index('--workers') + 1]) if '--workers' in sys.argv else CAL['workers']; stop_after = int(sys.argv[sys.argv.index('--stop-after') + 1]) if '--stop-after' in sys.argv else None
    path = sys.argv[sys.argv.index('--out') + 1] if '--out' in sys.argv else f'{OUT}/replicates{"_pilot" if pilot else ""}.csv'
    done = pd.read_csv(path) if os.path.exists(path) else pd.DataFrame(columns=['feature', 'scenario_id', 'replicate']); have = set(zip(done['feature'], done['scenario_id'], done['replicate'])) if len(done) else set()
    n_rep = CAL['pilot_replicates'] if pilot else CAL['replicates']
    jobs = [(f, sc, r) for f in FEATURES for sc in scenarios for r in range(n_rep) if (f, sc['scenario_id'], r) not in have]
    if '--only' in sys.argv:
        sel = json.load(open(sys.argv[sys.argv.index('--only') + 1])); jobs = [(f, sc, r) for f, sc, r in jobs if [f, sc['scenario_id'], r] in sel]
    pd.DataFrame([dict(feature=f, scenario_id=sc['scenario_id'], replicate=r, entropy_hex=hex(seed_entropy(sc['scenario_id'], f, r))) for f, sc, r in jobs[:2000]]).to_csv(f'{OUT}/seed_mapping_sample.csv', index=False)
    print(f'{len(jobs)} replicates to run ({len(have)} done), workers {workers}', flush=True); t0 = time.time(); new = []
    with Pool(workers) as pool:
        for k, row in enumerate(pool.imap_unordered(replicate, jobs, chunksize=4)):
            new.append(row)
            if k % 2000 == 1999 or (stop_after and k + 1 >= stop_after):
                pd.concat([done, pd.DataFrame(new)], ignore_index=True).sort_values(['feature', 'scenario_id', 'replicate']).to_csv(path, index=False); print(f'{k + 1}/{len(jobs)} {time.time() - t0:.0f}s', flush=True)
                if stop_after and k + 1 >= stop_after: print('stopped early by request', flush=True); pool.terminate(); sys.exit(0)
    pd.concat([done, pd.DataFrame(new)], ignore_index=True).sort_values(['feature', 'scenario_id', 'replicate']).to_csv(path, index=False); print('done', time.time() - t0, flush=True)
