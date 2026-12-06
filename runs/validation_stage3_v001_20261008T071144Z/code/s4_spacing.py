"""Section 4: line spacing as a column-level target (4A) and as an incremental predictor of width and training-axis shape scores (4B)."""
import json, sys, numpy as np, pandas as pd
sys.path.insert(0, 'code'); import scroll_lines as base, b4_model_comparison as b4, p1_shape_prediction as p1, s3_shape_prediction as s3
FOLDS = b4.FOLDS; LAY = '../layout_features_20261008T063718Z/tables'
col_sum = pd.read_csv(f'{LAY}/column_summaries.csv')

def ncs(t, knots): return b4.natural_spline_basis(t, knots)
def choose_step_cols(t, y, min_side=3):
    best = (np.inf, None)
    for i in range(min_side, len(t) - min_side):
        s = (t[i - 1] + t[i]) / 2; X = np.column_stack([np.ones_like(t), t >= s]); b = np.linalg.lstsq(X, y, rcond=None)[0]; r = ((y - X @ b) ** 2).sum()
        if r < best[0]: best = (r, s)
    return best[1]
def design(name, t, knots, s, extra=None):
    key = name.replace('_plus_spacing', '')
    X = {'constant': lambda: np.ones((len(t), 1)), 'linear': lambda: np.column_stack([np.ones_like(t), t]), 'smooth': lambda: ncs(t, knots), 'step': lambda: np.column_stack([np.ones_like(t), (t >= s).astype(float)]),
         'spacing': lambda: np.ones((len(t), 1))}[key]()
    if extra is not None and ('spacing' in name): X = np.column_stack([X, extra])
    return X

def column_targets(source, d):
    """Per fold: held-out column targets = component-weighted column means of width and of held-out line projections on the training-derived axis (training-only representation and cut)."""
    lines, comp = d['lines'], d['comp']; n = len(lines); gl = comp['global_line'].values; cnt = np.bincount(gl, minlength=n).astype(float); cols = lines['physical_column'].values
    lines_in = lines.groupby('physical_column')['line'].transform('max').values; t_all = cols + (lines['line'].values - 0.5) / lines_in; rows = []
    for lo, hi in FOLDS:
        held = (cols >= lo) & (cols <= hi); buffer = (cols == lo - 1) | (cols == hi + 1); train = ~held & ~buffer; comp_train = train[gl]
        for f in ('stroke_width', 'shape_raw', 'shape_stroke_normalized'):
            if f == 'stroke_width': w = d['width']; v = ((w - w[comp_train].mean()) / w[comp_train].std())[:, None]
            else: h = d['hog'][f]; v = base.apply_letter_model(h, base.fit_letter_model(h[comp_train], seed=0))[1]
            Y = np.stack([np.bincount(gl, weights=v[:, j], minlength=n) for j in range(v.shape[1])], 1) / cnt[:, None]
            if Y.shape[1] > 1:
                margin = max(2, round(train.sum() * 6 / len(np.unique(cols[train])))); u, _, _ = p1.training_axis(t_all[train], Y[train], cnt[train], cols[train], margin); score = Y @ u
            else: score = Y[:, 0]
            for role, mask in (('held_out', held), ('training', train)):
                for c in np.unique(cols[mask]):
                    m = mask & (cols == c); rows.append(dict(source=source, fold=f'{lo}-{hi}', feature=f, role=role, column=int(c), target=float(np.average(score[m], weights=cnt[m])), n_components=int(cnt[m].sum())))
    return pd.DataFrame(rows)

if __name__ == '__main__':
    targets = pd.concat([column_targets('wikimedia_matched', b4.load_wikimedia()), column_targets('zenodo_cleaned', s3.load_zenodo_training_only())], ignore_index=True)
    targets.to_csv('spacing/s4_column_targets_per_fold.csv', index=False)
    rowsA, rowsB = [], []
    for source in ('wikimedia_matched', 'zenodo_cleaned'):
        cs = col_sum[col_sum['source'] == source].set_index('column'); cols = cs.index.values.astype(float); sp = cs['spacing_over_height'].values
        for lo, hi in FOLDS:
            held = (cols >= lo) & (cols <= hi); tr = ~held & (cols != lo - 1) & (cols != hi + 1)
            t_tr, t_te = cols[tr], cols[held]; knots = np.array([t_tr.min(), np.quantile(t_tr, 1 / 3), np.quantile(t_tr, 2 / 3), t_tr.max()])
            # 4A: spacing as target
            s_cut = choose_step_cols(t_tr, sp[tr])
            for m in ('constant', 'linear', 'step', 'smooth'):
                X, Xt = design(m, t_tr, knots, s_cut), design(m, t_te, knots, s_cut); b = np.linalg.lstsq(X, sp[tr], rcond=None)[0]; err = (sp[held] - Xt @ b) ** 2
                rowsA.append(dict(source=source, fold=f'{lo}-{hi}', model=m, n_training_columns=int(tr.sum()), n_held_out_columns=int(held.sum()), loss=float(err.mean()), step_at=s_cut if m == 'step' else np.nan))
            # 4B: spacing as a predictor of width and of the training-axis shape scores; targets and spacing are column-level; same rows and weights in every paired model
            z_all = (sp - sp[tr].mean()) / sp[tr].std()
            for f in ('stroke_width', 'shape_raw', 'shape_stroke_normalized'):
                tg = targets[(targets['source'] == source) & (targets['fold'] == f'{lo}-{hi}') & (targets['feature'] == f)].set_index('column')['target']
                ytr, yte = tg.reindex(cols[tr].astype(int)).values, tg.reindex(cols[held].astype(int)).values; assert not np.isnan(ytr).any() and not np.isnan(yte).any()
                for m in ('constant', 'spacing', 'linear', 'linear_plus_spacing', 'smooth', 'smooth_plus_spacing'):
                    X, Xt = design(m, t_tr, knots, None, z_all[tr]), design(m, t_te, knots, None, z_all[held]); b = np.linalg.lstsq(X, ytr, rcond=None)[0]; err = (yte - Xt @ b) ** 2
                    rowsB.append(dict(source=source, fold=f'{lo}-{hi}', target_feature=f, model=m, n_parameters=X.shape[1], n_training_columns=int(tr.sum()), n_held_out_columns=int(held.sum()), loss=float(err.mean())))
    pd.DataFrame(rowsA).to_csv('spacing/s4a_fold_losses.csv', index=False)
    A = pd.DataFrame(rowsA); sA = []
    for s, g in A.groupby('source'):
        wide = g.pivot(index='fold', columns='model', values='loss')
        for m in wide.columns: sA.append(dict(source=s, model=m, mean_loss=wide[m].mean(), mean_fold_ratio=(wide[m] / wide['constant']).mean(), pooled_ratio=wide[m].sum() / wide['constant'].sum(), folds_better=int((wide[m] < wide['constant']).sum()), fold_ratios=json.dumps([round(x, 3) for x in wide[m] / wide['constant']])))
    pd.DataFrame(sA).to_csv('spacing/s4a_summary.csv', index=False); pd.set_option('display.width', 250); print(pd.DataFrame(sA).round(3).to_string())
    B = pd.DataFrame(rowsB); B.to_csv('spacing/s4b_fold_losses.csv', index=False); sB = []
    for (s, f), g in B.groupby(['source', 'target_feature']):
        wide = g.pivot(index='fold', columns='model', values='loss')
        for m in wide.columns: sB.append(dict(source=s, target_feature=f, model=m, mean_loss=wide[m].mean(), mean_fold_ratio_vs_constant=(wide[m] / wide['constant']).mean(), pooled_ratio_vs_constant=wide[m].sum() / wide['constant'].sum(), folds_better_than_constant=int((wide[m] < wide['constant']).sum())))
        for with_sp, base_m in (('spacing', 'constant'), ('linear_plus_spacing', 'linear'), ('smooth_plus_spacing', 'smooth')):
            r = wide[with_sp] / wide[base_m]
            sB.append(dict(source=s, target_feature=f, model=f'{with_sp} vs {base_m} (paired)', mean_loss=wide[with_sp].mean(), mean_fold_ratio_vs_constant=np.nan, pooled_ratio_vs_constant=np.nan, folds_better_than_constant=np.nan,
                           paired_mean_fold_ratio=r.mean(), paired_pooled_ratio=wide[with_sp].sum() / wide[base_m].sum(), folds_improved=int((r < 1).sum()), fold_ratios=json.dumps([round(x, 3) for x in r])))
    sB = pd.DataFrame(sB); sB.to_csv('spacing/s4b_summary.csv', index=False); print(sB[sB['model'].str.contains('paired')][['source', 'target_feature', 'model', 'paired_mean_fold_ratio', 'paired_pooled_ratio', 'folds_improved', 'fold_ratios']].round(3).to_string())
    print(sB[~sB['model'].str.contains('paired')][['source', 'target_feature', 'model', 'mean_loss', 'pooled_ratio_vs_constant', 'folds_better_than_constant']].round(4).to_string())
