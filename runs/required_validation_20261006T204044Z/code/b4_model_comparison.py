"""
Workstream B4: held-out comparison of constant, linear, smooth, step and linear-plus-step models of the line-level
representation along the scroll. Contiguous held-out column blocks with a one-column buffer. For the Wikimedia
matched source the letter representation is refitted on training components in every fold; for Zenodo cleaned only
the frozen representation is available (supplementary, fixed-representation, leakage caveat).
"""
import json, sys, numpy as np, pandas as pd
sys.path.insert(0, 'code'); import scroll_lines as base
FEATURES = ('stroke_width', 'shape_raw', 'shape_stroke_normalized')
FOLDS = [(1, 9), (10, 18), (19, 27), (28, 36), (37, 45), (47, 54)]
OUT = 'model_comparison'

def load_wikimedia():
    R = '../wikimedia_matched_20261005T150210Z/results'; lines = pd.read_csv(f'{R}/line_features.csv'); comp = pd.read_csv(f'{R}/component_features.csv.gz')
    cache = np.load('../isaiah_run_20261005T112916Z/results/cache/letters_c12.npz', allow_pickle=True); cached = pd.DataFrame({k: cache[k] for k in cache['meta_columns']})
    li, _ = base.index_lines(cached); used = (li >= 0) & cached['column'].isin(lines['physical_column'].unique()).values
    assert used.sum() == len(comp)
    return dict(lines=lines, comp=comp, hog=dict(shape_raw=cache['hog_raw'][used], shape_stroke_normalized=cache['hog_thin'][used]), width=comp['stroke_rel'].values, refit=True)

def load_zenodo():
    R = '../zenodo_isaiah_20261005T142538Z/results'; lines = pd.read_csv(f'{R}/line_features.csv'); lines = lines[lines['variant'] == 'binet_cleaned'].reset_index(drop=True)
    comp = pd.read_csv(f'{R}/component_features.csv.gz'); comp = comp[comp['variant'] == 'binet_cleaned'].reset_index(drop=True)
    vec = np.load(f'{R}/component_shape_vectors_binet_cleaned.npz'); assert (vec['component_id'] == comp['component_id'].values).all()
    return dict(lines=lines, comp=comp, fixed=dict(shape_raw=vec['shape_raw'], shape_stroke_normalized=vec['shape_stroke_normalized']), width=comp['stroke_rel'].values, refit=False)

def basis(name, t, knots, step_at=None):
    cols = [np.ones_like(t)]
    if name in ('linear', 'linear_plus_step'): cols.append(t)
    if name == 'smooth': cols += [t] + [np.maximum(t - k, 0) ** 3 for k in knots]          # truncated-power cubic basis, 2 interior knots: 4 parameters
    if name in ('step', 'linear_plus_step'): cols.append((t >= step_at).astype(float))
    return np.column_stack(cols)

def fit_predict(name, t_tr, Y_tr, w_tr, t_te, knots, step_at):
    X = basis(name, t_tr, knots, step_at); sw = np.sqrt(w_tr)[:, None]
    beta = np.linalg.lstsq(X * sw, Y_tr * sw, rcond=None)[0]; return basis(name, t_te, knots, step_at) @ beta

def choose_step(t, Y, w, name, knots, margin):
    """Training-only choice of the step location: candidate cuts between consecutive training lines, excluding `margin` lines at each end; best weighted training fit."""
    best = (np.inf, None)
    for i in range(margin, len(t) - margin):
        s = (t[i - 1] + t[i]) / 2; X = basis(name, t, knots, s); sw = np.sqrt(w)[:, None]
        beta = np.linalg.lstsq(X * sw, Y * sw, rcond=None)[0]; rss = float((((Y - X @ beta) ** 2) * w[:, None]).sum())
        if rss < best[0]: best = (rss, s)
    return best[1]

def run(source_name, d):
    lines, comp = d['lines'], d['comp']; n = len(lines); gl = comp['global_line'].values; cnt = np.bincount(gl, minlength=n).astype(float)
    cols = lines['physical_column'].values; lines_in = lines.groupby('physical_column')['line'].transform('max').values
    t_all = cols + (lines['line'].values - 0.5) / lines_in                      # physical position: column c spans [c, c+1); gaps preserved
    rows, preds = [], []
    for lo, hi in FOLDS:
        held = (cols >= lo) & (cols <= hi); buffer = (cols == lo - 1) | (cols == hi + 1); train = ~held & ~buffer
        comp_train = train[gl]
        for f in FEATURES:
            if f == 'stroke_width':
                w = d['width']; mu, sd = w[comp_train].mean(), w[comp_train].std(); v = ((w - mu) / sd)[:, None]; rep_note = 'standardised on training components'
            elif d['refit']:
                h = d['hog'][f]; model = base.fit_letter_model(h[comp_train], seed=0); v = base.apply_letter_model(h, model)[1]; rep_note = 'letter types and PCA fitted on training components only'
            else:
                v = d['fixed'][f]; rep_note = 'frozen representation fitted on all columns (leakage: held-out components entered the representation)'
            Y = np.stack([np.bincount(gl, weights=v[:, j], minlength=n) for j in range(v.shape[1])], 1) / cnt[:, None]
            t_tr, Y_tr, w_tr = t_all[train], Y[train], cnt[train]; knots = np.quantile(t_tr, [1 / 3, 2 / 3]); margin = max(2, round(train.sum() * 6 / len(np.unique(cols[train]))))
            step_at = {m: choose_step(t_tr, Y_tr, w_tr, m, knots, margin) for m in ('step', 'linear_plus_step')}
            for m in ('constant', 'linear', 'smooth', 'step', 'linear_plus_step'):
                P = fit_predict(m, t_tr, Y_tr, w_tr, t_all[held], knots, step_at.get(m)); err = ((Y[held] - P) ** 2).sum(1)
                loss = float((err * cnt[held]).sum() / cnt[held].sum())
                rows.append(dict(source=source_name, feature=f, fold=f'{lo}-{hi}', model=m, held_out_lines=int(held.sum()), held_out_components=int(cnt[held].sum()), training_columns=int(len(np.unique(cols[train]))),
                                 buffer_columns=json.dumps([int(c) for c in np.unique(cols[buffer])]), weighted_held_out_loss=loss, step_location=step_at.get(m), representation=rep_note))
                preds += [dict(source=source_name, feature=f, fold=f'{lo}-{hi}', model=m, physical_column=int(c), line=int(l), loss=float(e), weight=float(k)) for c, l, e, k in zip(cols[held], lines['line'].values[held], err, cnt[held])]
    return pd.DataFrame(rows), pd.DataFrame(preds)

if __name__ == '__main__':
    res, pred = [], []
    for name, loader in (('wikimedia_matched', load_wikimedia), ('zenodo_cleaned_fixed_representation', load_zenodo)):
        r, p = run(name, loader()); res.append(r); pred.append(p); print(name, 'done', flush=True)
    res = pd.concat(res, ignore_index=True); pred = pd.concat(pred, ignore_index=True)
    res.to_csv(f'{OUT}/b4_fold_losses.csv', index=False); pred.to_csv(f'{OUT}/b4_line_losses.csv.gz', index=False)
    summ = []
    for (s, f), g in res.groupby(['source', 'feature']):
        wide = g.pivot(index='fold', columns='model', values='weighted_held_out_loss'); base_loss = wide['constant']
        for m in wide.columns:
            diff = wide[m] - base_loss
            summ.append(dict(source=s, feature=f, model=m, mean_loss=wide[m].mean(), mean_difference_vs_constant=diff.mean(), folds_better_than_constant=int((diff < 0).sum()), n_folds=len(diff),
                             fold_differences=json.dumps([round(x, 4) for x in diff]), step_locations=json.dumps([round(x, 2) for x in g[g['model'] == m]['step_location'].dropna()]) if 'step' in m else ''))
    summ = pd.DataFrame(summ); summ.to_csv(f'{OUT}/b4_summary.csv', index=False)
    pd.set_option('display.width', 250); pd.set_option('display.max_colwidth', 80); print(summ.round(4).to_string())
