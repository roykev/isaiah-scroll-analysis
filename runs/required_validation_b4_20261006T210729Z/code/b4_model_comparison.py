"""
Workstream B4, corrected (see b4_corrections_frozen.md). Held-out comparison of constant, linear, natural-cubic-spline,
step and linear-plus-step models of the line-level representation along the scroll, with contiguous held-out column
blocks and a one-column buffer.
"""
import json, os, sys, numpy as np, pandas as pd
sys.path.insert(0, 'code'); import scroll_lines as base
FEATURES = ('stroke_width', 'shape_raw', 'shape_stroke_normalized')
MODELS = ('constant', 'linear', 'smooth', 'step', 'linear_plus_step')
FOLDS = [(1, 9), (10, 18), (19, 27), (28, 36), (37, 45), (47, 54)]
OUT = 'model_comparison'


# ---------- natural cubic spline, df = 4 (ESL eq. 5.4-5.5): boundary knots + 2 interior knots, linear beyond the boundary
def natural_spline_basis(t, knots):
    """knots: sorted array [b0, k1, k2, b1]. Returns the N x 4 basis: 1, t, N3, N4."""
    t = np.asarray(t, float); K = len(knots); xi_K, xi_Km1 = knots[-1], knots[-2]
    d = lambda k: (np.maximum(t - knots[k], 0) ** 3 - np.maximum(t - xi_K, 0) ** 3) / (xi_K - knots[k])
    dKm1 = d(K - 2)
    return np.column_stack([np.ones_like(t), t] + [d(k) - dKm1 for k in range(K - 2)])


def verify_natural_spline():
    rng = np.random.default_rng(1); knots = np.array([0.0, 0.3, 0.7, 1.0]); t = np.linspace(-0.5, 1.5, 2001); B = natural_spline_basis(t, knots)
    out = {}
    coef = np.linalg.lstsq(natural_spline_basis(np.linspace(0, 1, 50), knots), 2 + 3 * np.linspace(0, 1, 50), rcond=None)[0]
    out['reproduces_linear_function_exactly'] = bool(np.allclose(B @ coef, 2 + 3 * t))
    y = B @ rng.normal(size=4); h = t[1] - t[0]; d2 = np.gradient(np.gradient(y, h), h)
    out['second_derivative_zero_outside_boundary_knots'] = bool(np.abs(d2[(t < -0.05) | (t > 1.05)]).max() < 1e-6)
    out['linear_extrapolation_left_and_right'] = bool(np.allclose(np.diff(y[t < -0.05]), np.diff(y[t < -0.05])[0]) and np.allclose(np.diff(y[t > 1.05]), np.diff(y[t > 1.05])[0]))
    # second-derivative continuity: the change of the finite-difference second derivative across a knot must be of the same size as
    # elsewhere (third derivative x step), not a jump; compare the largest change within 3 samples of each interior knot with the largest change elsewhere
    dd = np.abs(np.diff(d2)); near = np.zeros(len(dd), bool)
    for k in knots[1:-1]: i = np.argmin(np.abs(t - k)); near[max(0, i - 3): i + 3] = True
    inside = (t[:-1] > 0.05) & (t[:-1] < 0.95)
    out['second_derivative_continuous_at_interior_knots'] = bool(dd[near].max() <= 3 * dd[inside & ~near].max())
    out['basis_dimension'] = int(B.shape[1]); out['rank'] = int(np.linalg.matrix_rank(B))
    return out


# ---------- data
def load_wikimedia():
    R = '../wikimedia_matched_20261005T150210Z/results'; lines = pd.read_csv(f'{R}/line_features.csv'); comp = pd.read_csv(f'{R}/component_features.csv.gz')
    cache = np.load('../isaiah_run_20261005T112916Z/results/cache/letters_c12.npz', allow_pickle=True); cached = pd.DataFrame({k: cache[k] for k in cache['meta_columns']})
    # identity check: the matched run numbered components within the cache restricted to its 52 columns (matched_run.py:
    # pre = letters[keep].reset_index(drop=True); component_id = 'wikimedia_matched:<row in pre>'); rebuild that frame and compare every field, in order
    shared = sorted(lines['physical_column'].unique()); pre = cached[cached['column'].isin(shared)].reset_index(drop=True)
    rows_pre = comp['component_id'].str.split(':').str[1].astype(int).values
    assert comp['component_id'].str.startswith('wikimedia_matched:').all() and (np.diff(rows_pre) > 0).all()
    sub = pre.iloc[rows_pre]
    for col in ('x', 'y', 'w', 'h', 'area', 'stroke_px', 'stroke_rel'):
        assert np.allclose(sub[col].values.astype(float), comp[col].values.astype(float)), col
    assert (sub['line'].values + 1 == comp['line'].values).all()         # export is 1-based, cache 0-based
    assert (sub['column'].values == comp['physical_column'].values).all()
    rows = pre.index.values[rows_pre]                                  # not needed for slicing below; positions in `pre`
    hog_raw_pre, hog_thin_pre = cache['hog_raw'][cached['column'].isin(shared).values], cache['hog_thin'][cached['column'].isin(shared).values]
    assert len(hog_raw_pre) == len(pre)
    check = dict(n_components=len(comp), cache_rows_matched_in_order=True, id_convention='row index within the cache restricted to the 52 shared columns (as in matched_run.py)', fields_compared=['x', 'y', 'w', 'h', 'area', 'line', 'column', 'stroke_px', 'stroke_rel'])
    return dict(lines=lines, comp=comp, hog=dict(shape_raw=hog_raw_pre[rows_pre], shape_stroke_normalized=hog_thin_pre[rows_pre]), width=comp['stroke_rel'].values, refit=True, check=check)


def load_zenodo():
    R = '../zenodo_isaiah_20261005T142538Z/results'; lines = pd.read_csv(f'{R}/line_features.csv'); lines = lines[lines['variant'] == 'binet_cleaned'].reset_index(drop=True)
    comp = pd.read_csv(f'{R}/component_features.csv.gz'); comp = comp[comp['variant'] == 'binet_cleaned'].reset_index(drop=True)
    vec = np.load(f'{R}/component_shape_vectors_binet_cleaned.npz'); assert (vec['component_id'] == comp['component_id'].values).all()
    return dict(lines=lines, comp=comp, fixed=dict(shape_raw=vec['shape_raw'], shape_stroke_normalized=vec['shape_stroke_normalized']), width=comp['stroke_rel'].values, refit=False,
                check=dict(n_components=len(comp), shape_vector_ids_match_in_order=True))


# ---------- models
def basis(name, t, knots, step_at=None):
    if name == 'constant': return np.ones((len(t), 1))
    if name == 'linear': return np.column_stack([np.ones_like(t), t])
    if name == 'smooth': return natural_spline_basis(t, knots)
    if name == 'step': return np.column_stack([np.ones_like(t), (t >= step_at).astype(float)])
    if name == 'linear_plus_step': return np.column_stack([np.ones_like(t), t, (t >= step_at).astype(float)])


def fit(name, t, Y, w, knots, step_at):
    X = basis(name, t, knots, step_at); sw = np.sqrt(w)[:, None]
    return np.linalg.lstsq(X * sw, Y * sw, rcond=None)[0]


def choose_step(t, Y, w, name, knots, margin):
    """Training-only: candidate cuts between consecutive training lines (by training order), `margin` lines from each end; best weighted training fit. Returns the interval (t_left, t_right) between those two training lines."""
    best = (np.inf, None)
    for i in range(margin, len(t) - margin):
        s = (t[i - 1] + t[i]) / 2; X = basis(name, t, knots, s); sw = np.sqrt(w)[:, None]
        beta = np.linalg.lstsq(X * sw, Y * sw, rcond=None)[0]; rss = float((((Y - X @ beta) ** 2) * w[:, None]).sum())
        if rss < best[0]: best = (rss, (float(t[i - 1]), float(t[i])))
    return best[1]


def run(source_name, d):
    lines, comp = d['lines'], d['comp']; n = len(lines); gl = comp['global_line'].values; cnt = np.bincount(gl, minlength=n).astype(float)
    cols = lines['physical_column'].values; lines_in = lines.groupby('physical_column')['line'].transform('max').values
    t_all = cols + (lines['line'].values - 0.5) / lines_in
    rows, line_rows, params, preds = [], [], [], {}
    for lo, hi in FOLDS:
        held = (cols >= lo) & (cols <= hi); buffer = (cols == lo - 1) | (cols == hi + 1); train = ~held & ~buffer; comp_train = train[gl]
        for f in FEATURES:
            if f == 'stroke_width':
                w = d['width']; mu, sd = w[comp_train].mean(), w[comp_train].std(); v = ((w - mu) / sd)[:, None]; rep = 'training_only (standardised on training components)'
            elif d['refit']:
                h = d['hog'][f]; model = base.fit_letter_model(h[comp_train], seed=0); v = base.apply_letter_model(h, model)[1]; rep = 'training_only (letter types and PCA fitted on training components)'
            else:
                v = d['fixed'][f]; rep = 'global_representation_leakage (frozen letter types and PCA fitted on all columns, held-out components included)'
            Y = np.stack([np.bincount(gl, weights=v[:, j], minlength=n) for j in range(v.shape[1])], 1) / cnt[:, None]
            t_tr, Y_tr, w_tr = t_all[train], Y[train], cnt[train]
            knots = np.array([t_tr.min(), np.quantile(t_tr, 1 / 3), np.quantile(t_tr, 2 / 3), t_tr.max()])
            margin = max(2, round(train.sum() * 6 / len(np.unique(cols[train]))))
            intervals = {m: choose_step(t_tr, Y_tr, w_tr, m, knots, margin) for m in ('step', 'linear_plus_step')}
            for m in MODELS:
                iv = intervals.get(m); step_mid = None if iv is None else (iv[0] + iv[1]) / 2
                beta = fit(m, t_tr, Y_tr, w_tr, knots, step_mid); P = basis(m, t_all[held], knots, step_mid) @ beta; err = ((Y[held] - P) ** 2).sum(1)
                loss = float((err * cnt[held]).sum() / cnt[held].sum())
                row = dict(source=source_name, feature=f, fold=f'{lo}-{hi}', model=m, held_out_lines=int(held.sum()), held_out_components=int(cnt[held].sum()), training_lines=int(train.sum()),
                           training_columns=int(len(np.unique(cols[train]))), buffer_columns=json.dumps([int(c) for c in np.unique(cols[buffer])]), representation=rep, representation_dimension=int(Y.shape[1]),
                           training_position_min=float(t_tr.min()), training_position_max=float(t_tr.max()), weighted_held_out_loss=loss)
                if iv is not None:
                    gap = iv[1] - iv[0] > 1.5 / lines_in.max()        # more than one line apart: the interval spans excluded material
                    losses = []
                    for s in np.linspace(iv[0], iv[1], 5):
                        b2 = fit(m, t_tr, Y_tr, w_tr, knots, s); e2 = ((Y[held] - basis(m, t_all[held], knots, s) @ b2) ** 2).sum(1); losses.append(float((e2 * cnt[held]).sum() / cnt[held].sum()))
                    row.update(step_interval_left=iv[0], step_interval_right=iv[1], step_interval_width_columns=iv[1] - iv[0], step_interval_spans_excluded_material=bool(gap), step_location_convention='midpoint',
                               loss_at_interval_left=losses[0], loss_at_interval_right=losses[-1], loss_min_over_interval=min(losses), loss_max_over_interval=max(losses),
                               held_out_lines_inside_interval=int(((t_all[held] > iv[0]) & (t_all[held] < iv[1])).sum()))
                rows.append(row)
                params.append(dict(source=source_name, feature=f, fold=f'{lo}-{hi}', model=m, knots=json.dumps([float(k) for k in knots]) if m == 'smooth' else '', coefficients_shape=list(beta.shape),
                                   coefficients_mean_over_dimensions=json.dumps([float(x) for x in beta.mean(1)]), coefficients_file=f'b4_coefficients.npz[{source_name}|{f}|{lo}-{hi}|{m}]'))
                preds[f'{source_name}|{f}|{lo}-{hi}|{m}'] = beta
                if m == 'constant': preds[f'observed|{source_name}|{f}|{lo}-{hi}'] = Y[held]
                preds[f'predicted|{source_name}|{f}|{lo}-{hi}|{m}'] = P
                line_rows += [dict(source=source_name, feature=f, fold=f'{lo}-{hi}', model=m, physical_column=int(c), line=int(l), position=float(t), loss=float(e), weight=float(k))
                              for c, l, t, e, k in zip(cols[held], lines['line'].values[held], t_all[held], err, cnt[held])]
    return pd.DataFrame(rows), pd.DataFrame(line_rows), pd.DataFrame(params), preds


if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    spline_check = verify_natural_spline(); json.dump(spline_check, open(f'{OUT}/b4_spline_verification.json', 'w'), indent=1); assert all(v is True for k, v in spline_check.items() if isinstance(v, bool))
    res, lines_out, params, preds, checks = [], [], [], {}, {}
    for name, loader in (('wikimedia_matched', load_wikimedia), ('zenodo_cleaned', load_zenodo)):
        d = loader(); checks[name] = d['check']; r, l, p, pr = run(name, d); res.append(r); lines_out.append(l); params.append(p); preds.update(pr); print(name, 'done', flush=True)
    res = pd.concat(res, ignore_index=True); res.to_csv(f'{OUT}/b4_fold_losses.csv', index=False)
    pd.concat(lines_out, ignore_index=True).to_csv(f'{OUT}/b4_line_losses.csv.gz', index=False); pd.concat(params, ignore_index=True).to_csv(f'{OUT}/b4_parameters.csv', index=False)
    np.savez_compressed(f'{OUT}/b4_coefficients.npz', **{k: v for k, v in preds.items() if '|' in k and not k.startswith(('observed', 'predicted'))})
    np.savez_compressed(f'{OUT}/b4_observed_predicted.npz', **{k: v for k, v in preds.items() if k.startswith(('observed', 'predicted'))})
    json.dump(checks, open(f'{OUT}/b4_input_identity_checks.json', 'w'), indent=1)
    summ = []
    for (s, f), g in res.groupby(['source', 'feature']):
        wide = g.pivot(index='fold', columns='model', values='weighted_held_out_loss'); base_loss = wide['constant']
        for m in MODELS:
            diff = wide[m] - base_loss; gm = g[g['model'] == m]
            summ.append(dict(source=s, feature=f, model=m, representation=gm['representation'].iloc[0], mean_loss=wide[m].mean(), mean_difference_vs_constant=diff.mean(),
                             relative_difference_vs_constant=diff.mean() / base_loss.mean(), folds_better_than_constant=int((diff < 0).sum()), n_folds=len(diff),
                             fold_differences=json.dumps([round(x, 4) for x in diff]),
                             step_intervals=json.dumps([[round(a, 2), round(b, 2)] for a, b in zip(gm['step_interval_left'], gm['step_interval_right'])]) if 'step' in m else '',
                             loss_range_over_interval_max=float((gm['loss_max_over_interval'] - gm['loss_min_over_interval']).max()) if 'step' in m else np.nan))
    pd.DataFrame(summ).to_csv(f'{OUT}/b4_summary.csv', index=False)
    pd.set_option('display.width', 260); pd.set_option('display.max_colwidth', 60); print(pd.DataFrame(summ).drop(columns=['representation']).round(4).to_string())
    print(res[res['model'] == 'step'][['source', 'feature', 'fold', 'step_interval_left', 'step_interval_right', 'step_interval_spans_excluded_material', 'held_out_lines_inside_interval', 'loss_min_over_interval', 'loss_max_over_interval', 'weighted_held_out_loss']].round(4).to_string())
