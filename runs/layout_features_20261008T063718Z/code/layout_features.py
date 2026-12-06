"""Spacing and layout feature family (see layout_analysis_plan.md). Original column coordinates only."""
import json, os, sys, numpy as np, pandas as pd, cv2
sys.path.insert(0, 'code'); import scroll_lines as base
from scipy.stats import pearsonr, spearmanr
SOURCES = {'wikimedia_matched': ('../wikimedia_matched_20261005T150210Z/results/component_features.csv.gz', None, '../isaiah_run_20261005T112916Z/columns/col_{c:02d}.png'),
           'zenodo_cleaned': ('../zenodo_isaiah_20261005T142538Z/results/component_features.csv.gz', 'binet_cleaned', '../zenodo_isaiah_20261005T142538Z/acquisition/extracted/images/1QIsaa_col{c:02d}_cleaned.pbm')}
SAMPLE = [1, 13, 26, 28, 29, 40, 52]

def load(path, variant):
    c = pd.read_csv(path); c = c if variant is None else c[c['variant'] == variant]
    c = c.rename(columns={'physical_column': 'column'}); c['cx'] = c['x'] + c['w'] / 2; c['cy'] = c['y'] + c['h'] / 2; return c.reset_index(drop=True)

def path_fit(d):
    if len(d) >= 3 and d['cx'].std() > 0:
        a, b = np.polyfit(d['cx'], d['cy'], 1); return a, b
    return 0.0, float(d['cy'].median())

def extract(source, comp):
    lines_rows, pair_rows, gap_rows, region_rows = [], [], [], []
    for col, dc in comp.groupby('column'):
        left_edges, right_edges = dc['x'].values, (dc['x'] + dc['w']).values
        r0, r1 = np.percentile(left_edges, 2), np.percentile(right_edges, 98); width = r1 - r0
        region_rows.append(dict(source=source, column=int(col), region_left_px=float(r0), region_right_px=float(r1), region_width_px=float(width), n_components=len(dc)))
        info = {}
        for ln, d in dc.groupby('line'):
            a, b = path_fit(d); h = float(d['h'].median()); sparse = len(d) < 5
            iv = sorted(zip(d['x'].values, (d['x'] + d['w']).values)); merged = []
            for s, e in iv:
                if merged and s <= merged[-1][1]: merged[-1][1] = max(merged[-1][1], e)
                else: merged.append([s, e])
            gaps = [merged[i + 1][0] - merged[i][1] for i in range(len(merged) - 1)]; gaps = [g for g in gaps if g > 0]
            for k, g in enumerate(gaps): gap_rows.append(dict(source=source, column=int(col), line=int(ln), gap_id=f'{source}:{col}:{ln}:{k}', gap_px=float(g), gap_over_height=float(g / h), component_height_px=h))
            left, right = float(d['x'].min()), float((d['x'] + d['w']).max())
            lines_rows.append(dict(source=source, column=int(col), line=int(ln), line_id=f'{source}:{col}:{ln}', n_components=len(d), component_height_px=h, path_slope=a, path_intercept=b,
                                   left_px=left, right_px=right, occupied_span=(right - left) / width, left_rel=(left - r0) / width, right_rel=(r1 - right) / width,
                                   n_gaps=len(gaps), gap_median_px=float(np.median(gaps)) if gaps else np.nan, gap_median_over_height=float(np.median(gaps) / h) if gaps else np.nan,
                                   gap_iqr_over_height=float((np.percentile(gaps, 75) - np.percentile(gaps, 25)) / h) if len(gaps) >= 2 else np.nan,
                                   flag_sparse=sparse, flag_no_gaps=not gaps, x_min=float(d['cx'].min()), x_max=float(d['cx'].max())))
            info[ln] = dict(a=a, b=b, h=h, xmin=float(d['cx'].min()), xmax=float(d['cx'].max()), sparse=sparse)
        lns = sorted(info)
        for u, l in zip(lns[:-1], lns[1:]):
            U, Lw = info[u], info[l]; lo, hi = max(U['xmin'], Lw['xmin']), min(U['xmax'], Lw['xmax']); h = float(np.median([U['h'], Lw['h']]))
            row = dict(source=source, column=int(col), upper_line=int(u), lower_line=int(l), pair_id=f'{source}:{col}:{u}-{l}', component_height_px=h, flag_sparse=bool(U['sparse'] or Lw['sparse']))
            if hi > lo:
                xs = np.linspace(lo, hi, 11); sep = (Lw['a'] * xs + Lw['b']) - (U['a'] * xs + U['b']); med = float(np.median(sep))
                row.update(separation_median_px=med, separation_over_height=med / h, separation_variation=float((np.percentile(sep, 90) - np.percentile(sep, 10)) / med) if med > 0 else np.nan, overlap_px=float(hi - lo), available=True)
            else: row.update(available=False, reason='no horizontal overlap of the two line paths')
            pair_rows.append(row)
    return pd.DataFrame(lines_rows), pd.DataFrame(pair_rows), pd.DataFrame(gap_rows), pd.DataFrame(region_rows)

def overlay(source, comp, lines, pairs, regions, col, out):
    tpl = SOURCES[source][2]; img = cv2.imread(tpl.format(c=col)); img = img if img.ndim == 3 else cv2.cvtColor(img, cv2.COLOR_GRAY2BGR)
    if source == 'zenodo_cleaned': img = np.where(img < 128, 60, 255).astype(np.uint8)
    r = regions[(regions['source'] == source) & (regions['column'] == col)].iloc[0]; cv2.line(img, (int(r['region_left_px']), 0), (int(r['region_left_px']), img.shape[0]), (255, 0, 255), 2); cv2.line(img, (int(r['region_right_px']), 0), (int(r['region_right_px']), img.shape[0]), (255, 0, 255), 2)
    for _, l in lines[(lines['source'] == source) & (lines['column'] == col)].iterrows():
        xs = np.array([l['x_min'], l['x_max']]); ys = l['path_slope'] * xs + l['path_intercept']; cv2.line(img, (int(xs[0]), int(ys[0])), (int(xs[1]), int(ys[1])), (0, 140, 255), 2)
        cv2.circle(img, (int(l['left_px']), int(ys[0])), 6, (0, 0, 255), -1); cv2.circle(img, (int(l['right_px']), int(ys[1])), 6, (255, 0, 0), -1)
        d = comp[(comp['column'] == col) & (comp['line'] == l['line'])]; iv = sorted(zip(d['x'].values, (d['x'] + d['w']).values)); merged = []
        for s, e in iv:
            if merged and s <= merged[-1][1]: merged[-1][1] = max(merged[-1][1], e)
            else: merged.append([s, e])
        y = int(l['path_intercept'] + l['path_slope'] * (l['x_min'] + l['x_max']) / 2)
        for i in range(len(merged) - 1): cv2.rectangle(img, (int(merged[i][1]), y - 4), (int(merged[i + 1][0]), y + 4), (0, 200, 0), -1)
    cv2.imwrite(out, img)

if __name__ == '__main__':
    L, P, G, R, comps = [], [], [], [], {}
    for src, (path, variant, _) in SOURCES.items():
        comp = load(path, variant); comps[src] = comp; l, p, g, r = extract(src, comp); L.append(l); P.append(p); G.append(g); R.append(r); print(src, len(l), 'lines', len(p), 'pairs', len(g), 'gaps', flush=True)
    L, P, G, R = (pd.concat(x, ignore_index=True) for x in (L, P, G, R))
    for name, t in (('lines', L), ('adjacent_line_pairs', P), ('gaps', G), ('column_text_regions', R)): t.to_csv(f'tables/{name}.csv' + ('.gz' if name == 'gaps' else ''), index=False)
    for src in SOURCES:
        for c in SAMPLE: overlay(src, comps[src], L, P, R, c, f'overlays_private/{src}_col{c:02d}.png')
    # column summaries (non-sparse lines; pairs with both lines non-sparse); dispersion = MAD
    mad = lambda x: float(np.median(np.abs(x - np.median(x)))) if len(x) else np.nan
    rows = []
    for (src, col), l in L.groupby(['source', 'column']):
        ok = l[~l['flag_sparse']]; p = P[(P['source'] == src) & (P['column'] == col) & P['available'].fillna(False) & ~P['flag_sparse']]
        rows.append(dict(source=src, column=int(col), n_lines=len(l), n_lines_used=len(ok), n_pairs_used=len(p), n_gaps=int(ok['n_gaps'].sum()),
                         spacing_px=p['separation_median_px'].median() if len(p) else np.nan, spacing_over_height=p['separation_over_height'].median() if len(p) else np.nan,
                         spacing_over_pitch=1.0 if len(p) else np.nan, spacing_variation=p['separation_variation'].median() if len(p) else np.nan,
                         gap_median_px=ok['gap_median_px'].median(), gap_median_over_height=ok['gap_median_over_height'].median(), gap_median_over_pitch=(ok['gap_median_px'].median() / p['separation_median_px'].median()) if len(p) else np.nan,
                         gap_iqr_over_height=ok['gap_iqr_over_height'].median(), occupied_span=ok['occupied_span'].median(), left_mad=mad(ok['left_rel'].values), right_mad=mad(ok['right_rel'].values),
                         component_height_px=ok['component_height_px'].median(), coverage_lines=len(ok) / len(l)))
    C = pd.DataFrame(rows); C.to_csv('tables/column_summaries.csv', index=False)
    L.groupby(['source', 'column']).agg(lines=('line', 'size'), sparse=('flag_sparse', 'sum'), no_gaps=('flag_no_gaps', 'sum')).reset_index().merge(
        P.groupby(['source', 'column']).agg(pairs=('pair_id', 'size'), pairs_available=('available', lambda x: int(x.fillna(False).sum()))).reset_index(), on=['source', 'column']).to_csv('tables/coverage.csv', index=False)
    # cross-source agreement on paired columns
    W, Z = C[C['source'] == 'wikimedia_matched'].set_index('column'), C[C['source'] == 'zenodo_cleaned'].set_index('column'); k = W.index.intersection(Z.index)
    ag = []
    for m in ('spacing_over_height', 'spacing_variation', 'gap_median_over_height', 'gap_median_over_pitch', 'gap_iqr_over_height', 'occupied_span', 'left_mad', 'right_mad', 'component_height_px', 'spacing_px', 'gap_median_px'):
        for region, sel in (('all shared', k), ('columns 1-24', k[k <= 24]), ('columns 31-54', k[k >= 31])):
            x, y = W.loc[sel, m], Z.loc[sel, m]; f = x.notna() & y.notna()
            ag.append(dict(measure=m, region=region, n_columns=int(f.sum()), pearson=pearsonr(x[f], y[f])[0] if f.sum() > 2 else np.nan, spearman=spearmanr(x[f], y[f])[0] if f.sum() > 2 else np.nan))
    pd.DataFrame(ag).to_csv('tables/cross_source_agreement.csv', index=False)
    # normalisation sensitivity: gap profile by height denominator vs by pitch denominator
    ns = [dict(source=s, measure='gap_median', pearson_height_vs_pitch_denominator=pearsonr(C[C['source'] == s]['gap_median_over_height'].fillna(0), C[C['source'] == s]['gap_median_over_pitch'].fillna(0))[0],
               pearson_height_vs_px=pearsonr(C[C['source'] == s]['gap_median_over_height'].fillna(0), C[C['source'] == s]['gap_median_px'].fillna(0))[0]) for s in SOURCES]
    pd.DataFrame(ns).to_csv('tables/normalisation_sensitivity.csv', index=False)
    # single-split scan on the per-line layout vector (descriptive)
    scan_rows, cut_rows = [], []
    for src in SOURCES:
        l = L[(L['source'] == src) & ~L['flag_sparse']].sort_values(['column', 'line']).reset_index(drop=True)
        below = P[(P['source'] == src)].set_index(['column', 'upper_line'])['separation_over_height']
        l['spacing_below_over_height'] = [below.get((c, n), np.nan) for c, n in zip(l['column'], l['line'])]
        feats = ['spacing_below_over_height', 'gap_median_over_height', 'occupied_span', 'left_rel', 'right_rel']
        for fset, name in ([feats, 'layout_5'], (['spacing_below_over_height'], 'spacing'), (['gap_median_over_height'], 'gap'), (['occupied_span'], 'occupied_span'), (['left_rel', 'right_rel'], 'endpoints')):
            X = l[fset].copy(); keep = X.notna().all(1).values; X = X[keep]; X = ((X - X.mean()) / X.std()).values; lk = l[keep].reset_index(drop=True)
            table = pd.DataFrame(dict(column=lk['column'].values, line=np.arange(len(lk)))); units = base.make_units(X, np.ones(len(X)), table); margin = base.margin_for(units)
            c, f, curve = base.strongest_cut(units, margin); left = int(units['last_line'][c - 1])
            cut_rows.append(dict(source=src, feature_set=name, n_lines=len(lk), F_like_max=float(f), cut_after_column=int(lk['column'][left]), cut_after_line=int(lk['line'][left]),
                                 right_column=int(lk['column'][min(left + 1, len(lk) - 1)]), right_line=int(lk['line'][min(left + 1, len(lk) - 1)]), margin_lines=margin, note='strongest split under a single-split model; descriptive; no permutation p-value'))
            scan_rows.append(pd.DataFrame(dict(source=src, feature_set=name, left_column=lk['column'].values[units['last_line'][:-1]], left_line=lk['line'].values[units['last_line'][:-1]], F_like=curve)))
    pd.DataFrame(cut_rows).to_csv('tables/single_split_scan_summary.csv', index=False); pd.concat(scan_rows).to_csv('tables/single_split_scan_curves.csv.gz', index=False)
    pd.set_option('display.width', 250); print(pd.DataFrame(cut_rows).to_string()); print(pd.DataFrame(ag).round(2).pivot(index='measure', columns='region', values='pearson').to_string()); print(pd.DataFrame(ns).round(2).to_string())
    print(C.groupby('source')[['spacing_over_height', 'gap_median_over_height', 'occupied_span', 'left_mad', 'right_mad', 'coverage_lines']].describe().round(3).T.to_string())
