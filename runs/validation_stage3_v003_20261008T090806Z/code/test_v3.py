"""Automated checks: seed stability, deterministic restart, physical-column localisation."""
import hashlib, json, os, subprocess, sys, numpy as np, pandas as pd
sys.path.insert(0, 'code'); import v3_calibration as v3
PY = sys.executable
def table_hash(df): return hashlib.sha256(pd.util.hash_pandas_object(df.sort_values(['feature', 'scenario_id', 'replicate']).reset_index(drop=True)[['feature', 'scenario_id', 'replicate', 'F_like_max', 'p', 'cut_left_global_line', 'step_vs_spline_rss_ratio']].round(10), index=False).values).hexdigest()
def test_seed_mapping_is_stable_and_distinct():
    e1 = v3.seed_entropy('a__D1', 'shape_raw', 3); assert e1 == v3.seed_entropy('a__D1', 'shape_raw', 3) and e1 != v3.seed_entropy('a__D1', 'shape_raw', 4) and e1 != v3.seed_entropy('a__D1', 'stroke_width', 3)
    r1, p1 = v3.streams('x', 'shape_raw', 0); r2, p2 = v3.streams('x', 'shape_raw', 0); assert r1.random() == r2.random() and p1.random() == p2.random() and r1.random() != p1.random()
def test_localisation_metrics_on_synthetic_examples():
    # a cut right after the last line of column 12 has position 13.0 = the planted boundary "after column 12" -> error 0
    last_of_12 = int(np.where(v3.cols == 12)[0][-1]); assert np.isclose(v3.cut_position(last_of_12), 13.0)
    first_of_13 = int(np.where(v3.cols == 13)[0][0]); assert abs(v3.cut_position(first_of_13) - 13.0 - 1 / v3.lines_in[first_of_13]) < 1e-9     # one line into column 13
    last_of_15 = int(np.where(v3.cols == 15)[0][-1]); assert np.isclose(v3.cut_position(last_of_15), 16.0)   # boundary before the missing column 16 is 16.0; the first line of 17 is at 17.0 + 1/n
    mid_of_27 = int(np.where(v3.cols == 27)[0][len(np.where(v3.cols == 27)[0]) // 2]); assert 27.4 < v3.cut_position(mid_of_27) < 27.6
    assert abs(v3.cut_position(mid_of_27) - 28.0) <= 1.0 and abs(v3.cut_position(int(np.where(v3.cols == 25)[0][0])) - 28.0) > 1.0
def test_gap_aware_offsets():
    sc = dict(pattern='constant', step_after_column=None, amplitude_sd=0.0, offset_scale=50.0, rho_c=0.9, rho_l=0.0)   # offsets scaled up so they dominate line noise in this check
    rng = np.random.default_rng(1); y = v3.generate('stroke_width', sc, rng)
    cm = pd.Series(y[:, 0]).groupby(v3.cols).mean()
    # with rho 0.9 adjacent present columns correlate strongly; the 15->17 pair spans two steps (rho^2): checked over many draws
    a = []; b = []
    for k in range(2000):
        y = v3.generate('stroke_width', sc, np.random.default_rng(k)); cm = pd.Series(y[:, 0]).groupby(v3.cols).mean(); a.append(cm[14] * cm[15]); b.append(cm[15] * cm[17])
    ra, rb = np.mean(a), np.mean(b); assert ra > rb > 0 and 0.8 < rb / ra < 0.97, (ra, rb)   # expected ratio rho^2 / rho = 0.9 for a two-step gap
def test_determinism_separate_launch_and_pool_sizes(tmp='calibration/_determinism'):
    os.makedirs(tmp, exist_ok=True); sel = [[f, s, r] for f in v3.FEATURES for s in ('constant_amp0.0__D1_independent_offsets_estimated_cov', 'step_after27_amp1.0__D2lin_serial_linear_detrended', 'linear_drift_amp0.5__D3_stress', 'nonlinear_drift_amp1.0__D2spl_serial_spline_detrended') for r in [7]]
    json.dump(sel, open(f'{tmp}/sel.json', 'w')); hashes = {}
    for name, workers in (('launch1_w16', 16), ('launch2_w1', 1)):
        out = f'{tmp}/{name}.csv'; os.path.exists(out) and os.remove(out)
        subprocess.run([PY, 'code/v3_calibration.py', '--only', f'{tmp}/sel.json', '--workers', str(workers), '--out', out], check=True, capture_output=True); hashes[name] = table_hash(pd.read_csv(out))
    # interrupted then resumed
    out = f'{tmp}/resume.csv'; os.path.exists(out) and os.remove(out)
    subprocess.run([PY, 'code/v3_calibration.py', '--only', f'{tmp}/sel.json', '--workers', '4', '--out', out, '--stop-after', '5'], capture_output=True)
    n_partial = len(pd.read_csv(out)); subprocess.run([PY, 'code/v3_calibration.py', '--only', f'{tmp}/sel.json', '--workers', '4', '--out', out], check=True, capture_output=True); hashes['interrupted_resumed'] = table_hash(pd.read_csv(out))
    assert len(set(hashes.values())) == 1 and len(pd.read_csv(out)) == 12 and 0 < n_partial < 12, hashes
    json.dump(dict(hashes=hashes, n_partial_before_resume=n_partial, identical=True), open('calibration/determinism_check.json', 'w'), indent=1)
if __name__ == '__main__':
    for n, t in sorted(globals().items()):
        if n.startswith('test_'): t(); print('passed', n, flush=True)
