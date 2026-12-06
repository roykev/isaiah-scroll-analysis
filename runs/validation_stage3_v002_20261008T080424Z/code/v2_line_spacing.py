"""v002: single-line spacing context (spacing_above, spacing_below) as predictors of line-level width and training-axis shape scores."""
import json, sys, time, numpy as np, pandas as pd
sys.path.insert(0, 'code'); import scroll_lines as base, b4_model_comparison as b4, p1_shape_prediction as p1, s3_shape_prediction as s3
FOLDS = b4.FOLDS; CFG = json.load(open('config.json')); PAIRS = pd.read_csv('../layout_features_20261008T063718Z/tables/adjacent_line_pairs.csv'); LINES = pd.read_csv('../layout_features_20261008T063718Z/tables/lines.csv')

def spacing_features(source):
    p = PAIRS[PAIRS['source'] == source]; l = LINES[LINES['source'] == source]
    sparse = {(c, n): k < CFG['spacing']['sparse_threshold_components'] for c, n, k in zip(l['column'], l['line'], l['n_components'])}
    rows = []
    for (c, n) in zip(l['column'], l['line']):
        lines_in = l[l['column'] == c]['line']; r = dict(source=source, column=int(c), line=int(n), line_id=f'{source}:{c}:{n}')
        for side, key in (('above', (c, n - 1, n)), ('below', (c, n, n + 1))):
            q = p[(p['column'] == key[0]) & (p['upper_line'] == key[1]) & (p['lower_line'] == key[2])]
            if side == 'above' and n == lines_in.min() or side == 'below' and n == lines_in.max(): r.update({f'{side}_norm': np.nan, f'{side}_px': np.nan, f'{side}_reason': 'first line' if side == 'above' else 'last line', f'{side}_pair_id': ''}); continue
            if not len(q): r.update({f'{side}_norm': np.nan, f'{side}_px': np.nan, f'{side}_reason': 'pair not measured', f'{side}_pair_id': ''}); continue
            q = q.iloc[0]; reason = ''
            if not bool(q.get('available', True)): reason = 'no horizontal overlap'
            elif q['separation_median_px'] <= 0: reason = 'non-positive or crossing paths'
            flag_sparse = sparse.get((c, key[1]), False) or sparse.get((c, key[2]), False)
            r.update({f'{side}_norm': np.nan if reason else float(q['separation_over_height']), f'{side}_px': np.nan if reason else float(q['separation_median_px']), f'{side}_reason': reason, f'{side}_pair_id': q['pair_id'], f'{side}_height_px': float(q['component_height_px']), f'{side}_sparse_neighbour': bool(flag_sparse)})
        rows.append(r)
    t = pd.DataFrame(rows); t['mean_norm'] = t[['above_norm', 'below_norm']].mean(axis=1, skipna=False); t['signed_difference_norm'] = t['below_norm'] - t['above_norm']; t['both_available'] = t['above_norm'].notna() & t['below_norm'].notna()
    return t

def targets_and_positions(source, d):
    lines, comp = d['lines'], d['comp']; n = len(lines); gl = comp['global_line'].values; cnt = np.bincount(gl, minlength=n).astype(float); cols = lines['physical_column'].values
    lines_in = lines.groupby('physical_column')['line'].transform('max').values; t_all = cols + (lines['line'].values - 0.5) / lines_in; out = {}
    for lo, hi in FOLDS:
        held = (cols >= lo) & (cols <= hi); buffer = (cols == lo - 1) | (cols == hi + 1); train = ~held & ~buffer; comp_train = train[gl]; tg = {}
        for f in ('stroke_width', 'shape_raw', 'shape_stroke_normalized'):
            if f == 'stroke_width': w = d['width']; v = ((w - w[comp_train].mean()) / w[comp_train].std())[:, None]
            else: h = d['hog'][f]; v = base.apply_letter_model(h, base.fit_letter_model(h[comp_train], seed=0))[1]
            Y = np.stack([np.bincount(gl, weights=v[:, j], minlength=n) for j in range(v.shape[1])], 1) / cnt[:, None]
            if Y.shape[1] > 1: margin = max(2, round(train.sum() * 6 / len(np.unique(cols[train])))); u, _, _ = p1.training_axis(t_all[train], Y[train], cnt[train], cols[train], margin); tg[f] = Y @ u
            else: tg[f] = Y[:, 0]
        out[f'{lo}-{hi}'] = dict(held=held, train=train, targets=tg)
    return dict(cols=cols, line=lines['line'].values, t=t_all, cnt=cnt, folds=out)

if __name__ == '__main__':
    t0 = time.time(); feats = {s: spacing_features(s) for s in ('wikimedia_matched', 'zenodo_cleaned')}
    F = pd.concat(feats.values(), ignore_index=True); F.to_csv('spacing_lines/line_spacing_features.csv', index=False)
    PAIRS.to_csv('spacing_lines/adjacent_pair_measurements.csv', index=False)
    cov = F.groupby(['source', 'column']).agg(lines=('line_id', 'size'), above_available=('above_norm', lambda x: int(x.notna().sum())), below_available=('below_norm', lambda x: int(x.notna().sum())), both_available=('both_available', 'sum'),
                                              no_overlap=('above_reason', lambda x: int((x == 'no horizontal overlap').sum())), crossing=('above_reason', lambda x: int((x == 'non-positive or crossing paths').sum()))).reset_index()
    cov.to_csv('spacing_lines/spacing_coverage.csv', index=False); print('features', time.time() - t0, flush=True)
    data = {'wikimedia_matched': b4.load_wikimedia(), 'zenodo_cleaned': s3.load_zenodo_training_only()}
    rows = []
    for source, d in data.items():
        R = targets_and_positions(source, d); fl = feats[source].set_index(['column', 'line']); key = list(zip(R['cols'], R['line']))
        sp = {v: np.array([fl.loc[k, v] if k in fl.index else np.nan for k in key]) for v in ('above_norm', 'below_norm', 'above_px', 'below_px')}
        both = ~np.isnan(sp['above_norm']) & ~np.isnan(sp['below_norm'])
        for fold, fd in R['folds'].items():
            held, train = fd['held'] & both, fd['train'] & both; t_tr, t_te = R['t'][train], R['t'][held]; w_tr, w_te = R['cnt'][train], R['cnt'][held]
            knots = np.array([t_tr.min(), np.quantile(t_tr, 1 / 3), np.quantile(t_tr, 2 / 3), t_tr.max()])
            for norm in ('norm', 'px'):
                Z = {s: (sp[f'{s}_{norm}'] - sp[f'{s}_{norm}'][train].mean()) / sp[f'{s}_{norm}'][train].std() for s in ('above', 'below')}
                sets = {'A_above': [Z['above']], 'B_below': [Z['below']], 'C_both': [Z['above'], Z['below']]}
                for f in ('stroke_width', 'shape_raw', 'shape_stroke_normalized'):
                    y = fd['targets'][f]; ytr, yte = y[train], y[held]
                    for set_name, cols_z in sets.items():
                        E = np.column_stack(cols_z); designs = {'constant': (np.ones((len(t_tr), 1)), np.ones((len(t_te), 1))), 'linear': (np.column_stack([np.ones_like(t_tr), t_tr]), np.column_stack([np.ones_like(t_te), t_te])), 'smooth': (b4.natural_spline_basis(t_tr, knots), b4.natural_spline_basis(t_te, knots))}
                        designs['spacing'] = (np.column_stack([designs['constant'][0], E[train]]), np.column_stack([designs['constant'][1], E[held]]))
                        designs['linear_plus_spacing'] = (np.column_stack([designs['linear'][0], E[train]]), np.column_stack([designs['linear'][1], E[held]]))
                        designs['smooth_plus_spacing'] = (np.column_stack([designs['smooth'][0], E[train]]), np.column_stack([designs['smooth'][1], E[held]]))
                        for m, (X, Xt) in designs.items():
                            sw = np.sqrt(w_tr)[:, None]; b = np.linalg.lstsq(X * sw, ytr[:, None] * sw, rcond=None)[0]; err = (yte - (Xt @ b)[:, 0]) ** 2
                            rows.append(dict(source=source, fold=fold, normalisation=norm, predictor_set=set_name, target=f, model=m, n_parameters=X.shape[1], held_out_lines=int(held.sum()), held_out_components=int(w_te.sum()), training_lines=int(train.sum()),
                                             weighted_held_out_loss=float((err * w_te).sum() / w_te.sum())))
        print(source, time.time() - t0, flush=True)
    res = pd.DataFrame(rows); res.to_csv('spacing_lines/spacing_prediction_by_fold.csv', index=False)
    summ = []
    for (s, nm, ps, f), g in res.groupby(['source', 'normalisation', 'predictor_set', 'target']):
        wide = g.pivot(index='fold', columns='model', values='weighted_held_out_loss'); wts = g[g['model'] == 'constant'].set_index('fold')['held_out_components']
        for m in wide.columns:
            summ.append(dict(source=s, normalisation=nm, predictor_set=ps, target=f, model=m, mean_loss=wide[m].mean(), mean_fold_ratio_vs_constant=(wide[m] / wide['constant']).mean(), pooled_ratio_vs_constant=float((wide[m] * wts).sum() / (wide['constant'] * wts).sum()), folds_better_than_constant=int((wide[m] < wide['constant']).sum())))
        for a, b_ in (('spacing', 'constant'), ('linear_plus_spacing', 'linear'), ('smooth_plus_spacing', 'smooth')):
            r = wide[a] / wide[b_]; summ.append(dict(source=s, normalisation=nm, predictor_set=ps, target=f, model=f'{a} vs {b_} (paired)', mean_loss=wide[a].mean(), paired_mean_fold_ratio=r.mean(), paired_pooled_ratio=float((wide[a] * wts).sum() / (wide[b_] * wts).sum()), folds_improved=int((r < 1).sum()), fold_ratios=json.dumps([round(x, 3) for x in r])))
    S = pd.DataFrame(summ); S.to_csv('spacing_lines/spacing_prediction_summary.csv', index=False)
    pd.set_option('display.width', 260); P = S[S['model'].str.contains('paired') & (S['normalisation'] == 'norm')]; print(P[['source', 'predictor_set', 'target', 'model', 'paired_mean_fold_ratio', 'paired_pooled_ratio', 'folds_improved']].round(3).to_string())
    print(cov.groupby('source')[['lines', 'above_available', 'below_available', 'both_available', 'no_overlap', 'crossing']].sum())
