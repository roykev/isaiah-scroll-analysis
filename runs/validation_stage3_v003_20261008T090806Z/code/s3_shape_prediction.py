"""Section 3: shape prediction with training-only representation learning in both sources. Reproduces followup p1 for Wikimedia first."""
import json, os, sys, tempfile, numpy as np, pandas as pd
sys.path.insert(0, 'code'); import scroll_lines as base, b4_model_comparison as b4, p1_shape_prediction as p1, zenodo_isaiah as zi

def load_zenodo_training_only():
    """Re-extract the Zenodo cleaned measurements with the frozen configuration and verify them against the frozen component table, then expose raw HOG for per-fold fitting."""
    R = '../zenodo_isaiah_20261005T142538Z'; conf = json.load(open(f'{R}/config.json')); man = pd.read_csv(f'{R}/results/input_manifest.csv')
    files = man[(man['variant'] == 'binet_cleaned') & man['eligible'].astype(bool)]
    with tempfile.TemporaryDirectory() as tmp: pre = zi.preprocess_variant('binet_cleaned', files, f'{R}/acquisition/extracted/images', conf, tmp)
    letters = pre['letters']; li, table = base.index_lines(letters); used = li >= 0
    comp = pd.read_csv(f'{R}/results/component_features.csv.gz'); comp = comp[comp['variant'] == 'binet_cleaned'].reset_index(drop=True)
    now = letters[used].reset_index(drop=True)
    assert len(now) == len(comp), (len(now), len(comp))
    for col in ('x', 'y', 'w', 'h', 'area', 'stroke_px', 'stroke_rel'): assert np.allclose(now[col].values.astype(float), comp[col].values.astype(float)), col
    assert (now['column'].values == comp['physical_column'].values).all() and (now['line'].values + 1 == comp['line'].values).all()
    lines = pd.read_csv(f'{R}/results/line_features.csv'); lines = lines[lines['variant'] == 'binet_cleaned'].reset_index(drop=True)
    assert (li[used] == comp['global_line'].values).all()
    return dict(lines=lines, comp=comp, hog=dict(shape_raw=pre['hog_raw'][used], shape_stroke_normalized=pre['hog_normalized'][used]), width=comp['stroke_rel'].values, refit=True,
                check=dict(n_components=len(comp), reextracted_measurements_identical=True, fields=['x', 'y', 'w', 'h', 'area', 'stroke_px', 'stroke_rel', 'column', 'line', 'global_line']))

if __name__ == '__main__':
    w = b4.load_wikimedia(); res_w = p1.run('wikimedia_matched', w)
    ref = pd.read_csv('../followup_validation_20261008T062105Z/shape_prediction/p1_fold_losses.csv'); ref = ref[ref['source'] == 'wikimedia_matched']
    m = res_w.merge(ref, on=['source', 'feature', 'fold', 'target', 'model'], suffixes=('', '_ref'))
    repro = dict(wikimedia_rows=len(m), identical=bool(np.allclose(m['weighted_held_out_loss'], m['weighted_held_out_loss_ref'])))
    z = load_zenodo_training_only(); res_z = p1.run('zenodo_cleaned', z)
    res = pd.concat([res_w, res_z], ignore_index=True); res['representation'] = 'training_only'
    res.to_csv('shape_prediction/s3_fold_losses.csv', index=False); json.dump(dict(reproduction=repro, zenodo_identity=z['check']), open('shape_prediction/s3_checks.json', 'w'), indent=1)
    summ = []
    for (s, f, tg), g in res.groupby(['source', 'feature', 'target']):
        wide = g.pivot(index='fold', columns='model', values='weighted_held_out_loss'); wts = g[g['model'] == 'constant'].set_index('fold')['held_out_components']
        for mdl in p1.MODELS:
            ratio = wide[mdl] / wide['constant']; pooled = float((wide[mdl] * wts).sum() / (wide['constant'] * wts).sum())
            summ.append(dict(source=s, feature=f, target=tg, target_dimension=int(g['target_dimension'].iloc[0]), model=mdl, mean_fold_ratio=ratio.mean(), pooled_ratio=pooled, min_fold_ratio=ratio.min(), max_fold_ratio=ratio.max(),
                             folds_better=int((ratio < 1).sum()), folds_worse=int((ratio > 1).sum()), n_folds=len(ratio), fold_ratios=json.dumps([round(x, 3) for x in ratio]), invalid_folds=int(wide[mdl].isna().sum())))
    summ = pd.DataFrame(summ); summ.to_csv('shape_prediction/s3_summary.csv', index=False)
    # old (global representation) vs new (training-only) for Zenodo
    old = pd.read_csv('../followup_validation_20261008T062105Z/shape_prediction/p1_summary.csv'); old = old[old['source'] == 'zenodo_cleaned'][['feature', 'target', 'model', 'mean_relative_to_constant']].rename(columns={'mean_relative_to_constant': 'mean_fold_ratio_global_representation'})
    cmp = summ[summ['source'] == 'zenodo_cleaned'].merge(old, on=['feature', 'target', 'model']); cmp.to_csv('shape_prediction/s3_zenodo_global_vs_training_only.csv', index=False)
    pd.set_option('display.width', 250); print(repro)
    print(summ[summ['model'].isin(['step', 'smooth', 'linear'])][['source', 'feature', 'target', 'model', 'mean_fold_ratio', 'pooled_ratio', 'min_fold_ratio', 'max_fold_ratio', 'folds_better']].round(3).to_string())
    print(cmp[cmp['model'].isin(['step', 'smooth'])][['feature', 'target', 'model', 'mean_fold_ratio_global_representation', 'mean_fold_ratio']].round(3).to_string())
