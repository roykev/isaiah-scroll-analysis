"""Part 2: parameter sensitivity. One factor at a time around the baseline, both sources, all affected stages refitted; no cache reused across configurations."""
import json, os, sys, time, tempfile, numpy as np, pandas as pd
sys.path.insert(0, 'code'); import scroll, scroll_lines as base, zenodo_isaiah as zi
FEATURES = ('stroke_width', 'shape_raw', 'shape_stroke_normalized')
W_CROPS = sorted(os.path.join('../isaiah_run_20261005T112916Z/columns', f) for f in os.listdir('../isaiah_run_20261005T112916Z/columns') if f.endswith('.png'))
Z_IMAGES = '../zenodo_isaiah_20261005T142538Z/acquisition/extracted/images'
Z_CONFIG = json.load(open('../zenodo_isaiah_20261005T142538Z/config.json')); Z_MANIFEST = pd.read_csv('../zenodo_isaiah_20261005T142538Z/results/input_manifest.csv')
SHARED = [c for c in range(1, 55) if c not in (16, 46)]
BASE = dict(n_types=30, min_area=25, patch=32, threshold_c=12, seed=0)
GRID = [dict(config_id='baseline')] + [dict(config_id=f'n_types_{k}', n_types=k) for k in (20, 50, 80)] + [dict(config_id=f'min_area_{a}', min_area=a) for a in (15, 40)] \
     + [dict(config_id=f'patch_{p}', patch=p) for p in (24, 40)] + [dict(config_id=f'threshold_{c}', threshold_c=c, wikimedia_only=True) for c in (9, 15)] \
     + [dict(config_id=f'seed_{s}', seed=s) for s in (1, 2)] + [dict(config_id='combo_ntypes50_patch40', n_types=50, patch=40), dict(config_id='combo_minarea40_threshold15', min_area=40, threshold_c=15, wikimedia_only=True),
        dict(config_id='combo_minarea40_ntypes50', min_area=40, n_types=50)]

def set_sizes(cfg):
    base.LETTER_SIZE['min_area'] = cfg['min_area']; base.LETTER_SIZE['patch_size'] = cfg['patch']

def extract_wikimedia(cfg):
    set_sizes(cfg); letters, patches, hog_raw, hog_thin, _ = base.load_scroll_letters(W_CROPS, None, threshold_c=cfg['threshold_c'])
    keep = letters['column'].isin(SHARED).values; letters = letters[keep].reset_index(drop=True); hog_raw, hog_thin = hog_raw[keep], hog_thin[keep]
    li, table = base.index_lines(letters); used = li >= 0
    return dict(letters=letters[used].reset_index(drop=True), hog_raw=hog_raw[used], hog_thin=hog_thin[used], line_index=li[used], table=table, n_extracted=len(letters))

def extract_zenodo(cfg):
    conf = json.loads(json.dumps(Z_CONFIG)); conf['inherited_from_v4']['component_size_at_reference_scale']['min_area'] = cfg['min_area']
    conf['inherited_from_v4']['patch'] = dict(size=cfg['patch'], inner=cfg['patch'] - 8, interpolation='area')
    files = Z_MANIFEST[(Z_MANIFEST['variant'] == 'binet_cleaned') & Z_MANIFEST['eligible'].astype(bool)]
    with tempfile.TemporaryDirectory() as tmp: pre = zi.preprocess_variant('binet_cleaned', files, Z_IMAGES, conf, tmp)
    letters = pre['letters']; li, table = base.index_lines(letters); used = li >= 0
    return dict(letters=letters[used].reset_index(drop=True), hog_raw=pre['hog_raw'][used], hog_thin=pre['hog_normalized'][used], line_index=li[used], table=table, n_extracted=len(letters))

def analyse(d, cfg):
    li, table = d['line_index'], d['table']; n = len(table); cols = table['column'].values; out = {}
    w = d['letters']['stroke_rel'].values; feats = {'stroke_width': ((w - w.mean()) / w.std())[:, None]}
    for name, h in (('shape_raw', d['hog_raw']), ('shape_stroke_normalized', d['hog_thin'])):
        feats[name] = base.apply_letter_model(h, base.fit_letter_model(h, cfg['n_types'], cfg['seed']))[1]
    for name, v in feats.items():
        units = base.make_units(*base.line_sums(v, li, n), table); margin = base.margin_for(units); c, f, curve = base.strongest_cut(units, margin)
        left = int(units['last_line'][c - 1]); a = units['sums'][:c].sum(0) / units['counts'][:c].sum(); b = units['sums'][c:].sum(0) / units['counts'][c:].sum(); axis = b - a
        score = 2 * ((units['sums'] / units['counts'][:, None] - (a + b) / 2) @ axis) / (axis @ axis)
        prof = pd.Series(score * units['counts']).groupby(units['column']).sum() / pd.Series(units['counts']).groupby(units['column']).sum()
        out[name] = dict(F_like_max=float(f), cut_after_column=int(table['column'][left]), cut_after_line=int(table['line'][left]) + 1, dimension=int(v.shape[1]),
                         curve=curve, curve_last_line=units['last_line'][:-1], profile=prof)
    return out

if __name__ == '__main__':
    rows, profiles, curves, t0 = [], [], [], time.time()
    for g in GRID:
        cfg = dict(BASE, **{k: v for k, v in g.items() if k in BASE})
        for source in ('wikimedia_matched', 'zenodo_cleaned'):
            if g.get('wikimedia_only') and source != 'wikimedia_matched': continue
            try:
                d = extract_wikimedia(cfg) if source == 'wikimedia_matched' else extract_zenodo(cfg); res = analyse(d, cfg)
                for f, r in res.items():
                    rows.append(dict(config_id=g['config_id'], source=source, feature=f, **cfg, n_extracted=d['n_extracted'], n_retained=len(d['letters']), n_lines=len(d['table']),
                                     n_columns=int(d['table']['column'].nunique()), dimension=r['dimension'], F_like_max=r['F_like_max'], cut_after_column=r['cut_after_column'], cut_after_line=r['cut_after_line'], status='ok'))
                    profiles.append(pd.DataFrame(dict(config_id=g['config_id'], source=source, feature=f, physical_column=r['profile'].index.astype(int), profile=r['profile'].values)))
                    tbl = d['table']; curves.append(pd.DataFrame(dict(config_id=g['config_id'], source=source, feature=f, left_column=tbl['column'].values[r['curve_last_line']], left_line=tbl['line'].values[r['curve_last_line']] + 1, F_like=r['curve'])))
            except Exception as e:
                rows.append(dict(config_id=g['config_id'], source=source, feature='all', **cfg, status=f'failed: {e}'))
            print(g['config_id'], source, f'{time.time() - t0:.0f}s', flush=True)
            pd.DataFrame(rows).to_csv('sensitivity/p2_configurations.csv', index=False)
    pd.concat(profiles).to_csv('sensitivity/p2_column_profiles.csv', index=False); pd.concat(curves).to_csv('sensitivity/p2_scan_curves.csv.gz', index=False)
    # agreement with the baseline profile and across sources, per configuration
    P = pd.concat(profiles); agree = []
    for (cid, s, f), g in P.groupby(['config_id', 'source', 'feature']):
        b = P[(P['config_id'] == 'baseline') & (P['source'] == s) & (P['feature'] == f)].set_index('physical_column')['profile']; x = g.set_index('physical_column')['profile']
        k = x.index.intersection(b.index); other = 'zenodo_cleaned' if s == 'wikimedia_matched' else 'wikimedia_matched'
        o = P[(P['config_id'] == (cid if not any(r['config_id'] == cid and r['source'] == other for r in rows) else cid)) & (P['source'] == other) & (P['feature'] == f)]
        o = o if len(o) else P[(P['config_id'] == 'baseline') & (P['source'] == other) & (P['feature'] == f)]; o = o.set_index('physical_column')['profile']; k2 = x.index.intersection(o.index)
        agree.append(dict(config_id=cid, source=s, feature=f, n_columns=len(k), pearson_with_baseline_profile=float(np.corrcoef(x[k], b[k])[0, 1]), same_sign_as_baseline=int((np.sign(x[k]) == np.sign(b[k])).sum()),
                          cross_source_pearson=float(np.corrcoef(x[k2], o[k2])[0, 1]), cross_source_config=cid if len(P[(P['config_id'] == cid) & (P['source'] == other)]) else 'baseline (threshold applies to Wikimedia only)', n_shared=len(k2)))
    pd.DataFrame(agree).to_csv('sensitivity/p2_agreement.csv', index=False); print('done', time.time() - t0)
