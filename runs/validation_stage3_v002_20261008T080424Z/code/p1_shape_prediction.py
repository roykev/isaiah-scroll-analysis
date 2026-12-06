"""Part 1: shape-prediction metric. Reproduces the corrected B4 and adds the projected-axis loss and low-dimensional PCA losses, all learned on training folds only."""
import json, sys, numpy as np, pandas as pd
sys.path.insert(0, 'code'); import scroll_lines as base, b4_model_comparison as b4
FEATURES, MODELS, FOLDS = b4.FEATURES, b4.MODELS, b4.FOLDS
KS = (1, 3, 5, 10)

def training_axis(t, Y, w, cols_tr, margin):
    """Strongest cut on training units (archived statistic) and the unit vector of the between-part mean difference; frozen before projection."""
    table = pd.DataFrame(dict(column=cols_tr, line=np.arange(len(t))))
    units = base.make_units(Y * w[:, None], w, table); c = base.strongest_cut(units, margin)[0]
    a = np.average(Y[:c], weights=w[:c], axis=0); b = np.average(Y[c:], weights=w[c:], axis=0); u = b - a
    return u / np.linalg.norm(u), float(t[c - 1]), float(t[c])

def run(source, d):
    lines, comp = d['lines'], d['comp']; n = len(lines); gl = comp['global_line'].values; cnt = np.bincount(gl, minlength=n).astype(float)
    cols = lines['physical_column'].values; lines_in = lines.groupby('physical_column')['line'].transform('max').values; t_all = cols + (lines['line'].values - 0.5) / lines_in
    rows = []
    for lo, hi in FOLDS:
        held = (cols >= lo) & (cols <= hi); buffer = (cols == lo - 1) | (cols == hi + 1); train = ~held & ~buffer; comp_train = train[gl]
        for f in FEATURES:
            if f == 'stroke_width': w = d['width']; v = ((w - w[comp_train].mean()) / w[comp_train].std())[:, None]; rep = 'training_only'
            elif d['refit']: h = d['hog'][f]; v = base.apply_letter_model(h, base.fit_letter_model(h[comp_train], seed=0))[1]; rep = 'training_only'
            else: v = d['fixed'][f]; rep = 'global_representation_leakage'
            Y = np.stack([np.bincount(gl, weights=v[:, j], minlength=n) for j in range(v.shape[1])], 1) / cnt[:, None]
            t_tr, Y_tr, w_tr = t_all[train], Y[train], cnt[train]; knots = np.array([t_tr.min(), np.quantile(t_tr, 1 / 3), np.quantile(t_tr, 2 / 3), t_tr.max()])
            margin = max(2, round(train.sum() * 6 / len(np.unique(cols[train]))))
            targets = {'full_vector': (Y_tr, Y[held], Y.shape[1], '')}
            if Y.shape[1] > 1:
                u, cl, cr = training_axis(t_tr, Y_tr, w_tr, cols[train], margin)
                targets['projected_axis'] = ((Y_tr @ u)[:, None], (Y[held] @ u)[:, None], 1, f'training cut between positions {cl:.2f} and {cr:.2f}')
                mu = np.average(Y_tr, weights=w_tr, axis=0); Yc = Y_tr - mu
                _, _, Vt = np.linalg.svd(Yc * np.sqrt(w_tr)[:, None], full_matrices=False)
                for k in KS:
                    if k <= Y.shape[1]: targets[f'pca_{k}'] = (Yc @ Vt[:k].T, (Y[held] - mu) @ Vt[:k].T, k, 'unwhitened PCA on training line means of the (whitened) fold representation')
            intervals = {m: b4.choose_step(t_tr, Y_tr, w_tr, m, knots, margin) for m in ('step', 'linear_plus_step')}   # step chosen on the full training vector, as in B4
            for tname, (T_tr, T_te, dim, note) in targets.items():
                for m in MODELS:
                    iv = intervals.get(m); s = None if iv is None else (iv[0] + iv[1]) / 2
                    beta = b4.fit(m, t_tr, T_tr, w_tr, knots, s); P = b4.basis(m, t_all[held], knots, s) @ beta
                    loss = float((((T_te - P) ** 2).sum(1) * cnt[held]).sum() / cnt[held].sum())
                    rows.append(dict(source=source, feature=f, fold=f'{lo}-{hi}', target=tname, target_dimension=dim, model=m, weighted_held_out_loss=loss, representation=rep, note=note,
                                     step_location=s, held_out_lines=int(held.sum()), held_out_components=int(cnt[held].sum())))
            print(source, f, lo, hi, flush=True)
    return pd.DataFrame(rows)

if __name__ == '__main__':
    res = pd.concat([run('wikimedia_matched', b4.load_wikimedia()), run('zenodo_cleaned', b4.load_zenodo())], ignore_index=True)
    res.to_csv('shape_prediction/p1_fold_losses.csv', index=False)
    summ = []
    for (s, f, tg), g in res.groupby(['source', 'feature', 'target']):
        wide = g.pivot(index='fold', columns='model', values='weighted_held_out_loss'); c0 = wide['constant']
        for m in MODELS:
            ratio = wide[m] / c0
            summ.append(dict(source=s, feature=f, target=tg, target_dimension=int(g['target_dimension'].iloc[0]), model=m, representation=g['representation'].iloc[0],
                             mean_fold_loss=wide[m].mean(), mean_relative_to_constant=ratio.mean(), min_relative=ratio.min(), max_relative=ratio.max(), folds_better_than_constant=int((ratio < 1).sum()), n_folds=len(ratio),
                             relative_per_fold=json.dumps([round(x, 3) for x in ratio])))
    summ = pd.DataFrame(summ); summ.to_csv('shape_prediction/p1_summary.csv', index=False)
    # reference check against the corrected B4
    ref = pd.read_csv('../required_validation_b4_20261006T210729Z/model_comparison/b4_fold_losses.csv'); full = res[res['target'] == 'full_vector'].merge(ref, on=['source', 'feature', 'fold', 'model'], suffixes=('', '_b4'))
    json.dump(dict(reproduces_corrected_b4=bool(np.allclose(full['weighted_held_out_loss'], full['weighted_held_out_loss_b4'])), n_rows=len(full)), open('shape_prediction/p1_reproduction_check.json', 'w'), indent=1)
    pd.set_option('display.width', 250)
    print(json.load(open('shape_prediction/p1_reproduction_check.json')))
    print(summ[summ['model'].isin(['linear', 'smooth', 'step'])][['source', 'feature', 'target', 'model', 'mean_relative_to_constant', 'min_relative', 'max_relative', 'folds_better_than_constant']].round(3).to_string())
