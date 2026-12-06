"""Section 5 of the v003 plan: cut-interval sensitivity of the step and linear-plus-step models for every target, training-only representations (v001 machinery)."""
import json, sys, numpy as np, pandas as pd
sys.path.insert(0, 'code'); import scroll_lines as base, b4_model_comparison as b4, p1_shape_prediction as p1, s3_shape_prediction as s3
CFG = json.load(open('config.json'))['cut_interval']; FRACS = CFG['grid_fractions']
def run(source, d):
    lines, comp = d['lines'], d['comp']; n = len(lines); gl = comp['global_line'].values; cnt = np.bincount(gl, minlength=n).astype(float); cols = lines['physical_column'].values
    lines_in = lines.groupby('physical_column')['line'].transform('max').values; t_all = cols + (lines['line'].values - 0.5) / lines_in; rows = []
    for lo, hi in b4.FOLDS:
        held = (cols >= lo) & (cols <= hi); buffer = (cols == lo - 1) | (cols == hi + 1); train = ~held & ~buffer; comp_train = train[gl]
        for f in ('shape_raw', 'shape_stroke_normalized', 'stroke_width'):
            if f == 'stroke_width': w = d['width']; v = ((w - w[comp_train].mean()) / w[comp_train].std())[:, None]
            else: h = d['hog'][f]; v = base.apply_letter_model(h, base.fit_letter_model(h[comp_train], seed=0))[1]
            Y = np.stack([np.bincount(gl, weights=v[:, j], minlength=n) for j in range(v.shape[1])], 1) / cnt[:, None]; t_tr, Y_tr, w_tr = t_all[train], Y[train], cnt[train]
            knots = np.array([t_tr.min(), np.quantile(t_tr, 1 / 3), np.quantile(t_tr, 2 / 3), t_tr.max()]); margin = max(2, round(train.sum() * 6 / len(np.unique(cols[train]))))
            targets = {'full_vector': (Y_tr, Y[held])}
            if Y.shape[1] > 1:
                u, _, _ = p1.training_axis(t_tr, Y_tr, w_tr, cols[train], margin); targets['projected_axis'] = ((Y_tr @ u)[:, None], (Y[held] @ u)[:, None])
                mu = np.average(Y_tr, weights=w_tr, axis=0); _, _, Vt = np.linalg.svd((Y_tr - mu) * np.sqrt(w_tr)[:, None], full_matrices=False)
                for k in (1, 3, 5, 10): targets[f'pca_{k}'] = ((Y_tr - mu) @ Vt[:k].T, (Y[held] - mu) @ Vt[:k].T)
            for m in CFG['models']:
                iv = b4.choose_step(t_tr, Y_tr, w_tr, m, knots, margin); left, right = iv; width_cols = right - left
                lc, rc = int(np.floor(left)), int(np.floor(right))
                spans = bool(((t_all > left) & (t_all < right) & ~train).any())     # held-out or buffer lines inside the interval
                part_ref = (t_tr >= (left + right) / 2)
                for tname, (T_tr, T_te) in targets.items():
                    const = float((((T_te - np.average(T_tr, weights=w_tr, axis=0)) ** 2).sum(1) * cnt[held]).sum() / cnt[held].sum())
                    losses = {}
                    for fr in FRACS:
                        s = left + fr * (right - left); assert ((t_tr >= s) == part_ref).all(), 'training partition changed inside the interval'
                        beta = b4.fit(m, t_tr, T_tr, w_tr, knots, s); P = b4.basis(m, t_all[held], knots, s) @ beta; losses[fr] = float((((T_te - P) ** 2).sum(1) * cnt[held]).sum() / cnt[held].sum())
                    vals = np.array(list(losses.values()))
                    rows.append(dict(source=source, feature=f, fold=f'{lo}-{hi}', model=m, target=tname, target_dimension=T_tr.shape[1], interval_left=left, interval_right=right, interval_left_column=lc, interval_right_column=rc,
                                     interval_width_columns=width_cols, interval_spans_excluded_material=spans, held_out_lines_inside_interval=int(((t_all[held] > left) & (t_all[held] < right)).sum()),
                                     constant_loss=const, loss_midpoint=losses[0.5], loss_min=float(vals.min()), loss_max=float(vals.max()), ratio_midpoint=losses[0.5] / const, ratio_min=float(vals.min() / const), ratio_max=float(vals.max() / const),
                                     improvement_persists_across_grid=bool(vals.max() < const), held_out_components=int(cnt[held].sum()), losses_by_fraction=json.dumps({str(k): round(v, 6) for k, v in losses.items()})))
        print(source, lo, hi, flush=True)
    return pd.DataFrame(rows)
if __name__ == '__main__':
    res = pd.concat([run('wikimedia_matched', b4.load_wikimedia()), run('zenodo_cleaned', s3.load_zenodo_training_only())], ignore_index=True); res.to_csv('cut_interval/cut_interval_sensitivity_by_fold.csv', index=False)
    summ = []
    for (s, f, m, tg), g in res.groupby(['source', 'feature', 'model', 'target']):
        wts = g['held_out_components']; summ.append(dict(source=s, feature=f, model=m, target=tg, mean_ratio_midpoint=g['ratio_midpoint'].mean(), pooled_ratio_midpoint=float((g['loss_midpoint'] * wts).sum() / (g['constant_loss'] * wts).sum()),
                     pooled_ratio_min=float((g['loss_min'] * wts).sum() / (g['constant_loss'] * wts).sum()), pooled_ratio_max=float((g['loss_max'] * wts).sum() / (g['constant_loss'] * wts).sum()), folds_improvement_persists=int(g['improvement_persists_across_grid'].sum()),
                     folds_with_held_out_lines_inside_interval=int((g['held_out_lines_inside_interval'] > 0).sum()), max_fold_spread=float((g['ratio_max'] - g['ratio_min']).max()), n_folds=len(g)))
    S = pd.DataFrame(summ); S.to_csv('cut_interval/cut_interval_sensitivity_summary.csv', index=False)
    pd.set_option('display.width', 250); print(S[S['model'] == 'step'].round(3).to_string()); print(res[['source', 'feature', 'fold', 'model', 'interval_left', 'interval_right', 'interval_spans_excluded_material', 'held_out_lines_inside_interval']].drop_duplicates().to_string())
