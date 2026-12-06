"""
Post-freeze comparison of two frozen runs on the same manuscript: the Wikimedia composite photograph (v4 run) and
the Zenodo BiNet column images (standalone run). Reads result tables only; writes only into this folder.
Columns are matched by physical number. Line numbers are never assumed to correspond between sources.
"""
import hashlib, json, os, sys
import numpy as np, pandas as pd
from scipy.stats import pearsonr, spearmanr
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt

here = os.path.dirname(os.path.abspath(__file__))
W, Z = (os.path.join(here, '..', d, 'results') for d in sys.argv[1:3])
w = lambda n: pd.read_csv(os.path.join(W, n)); z = lambda n: pd.read_csv(os.path.join(Z, n))
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
freeze = json.load(open(os.path.join(Z, '..', 'freeze_manifest.json')))
assert all(sha(os.path.join(Z, f)) == h for f, h in freeze['primary_results_sha256'].items()), 'Zenodo run changed after freeze'
FEATURES = ('stroke_width', 'shape_raw', 'shape_stroke_normalized')
VARIANTS = ('binet_cleaned', 'binet_direct')
out = lambda n: os.path.join(here, n)

# ---- per-column tables
wl = w('line_features.csv'); wc = w('column_summary.csv').set_index('column')
zl = z('line_features.csv')
def per_column(lines, score_prefix, col):
    g = lines.groupby(col)
    t = pd.DataFrame(dict(n_lines=g.size(), n_components=g[[c for c in lines if c in ('components', 'n_components')][0]].sum()))
    cnt = [c for c in lines if c in ('components', 'n_components')][0]
    t['stroke_width_rel'] = g.apply(lambda d: np.average(d['stroke_width_rel'].fillna(d['stroke_width_rel'].mean()), weights=np.maximum(d[cnt], 1e-9)))
    for f in FEATURES:
        t[f'score_{f}'] = g.apply(lambda d: np.average(d[score_prefix + f].fillna(0), weights=np.maximum(d[cnt], 1e-9)))
    return t
cols = {'wikimedia': per_column(wl, 'held_out_score_', 'column')}
for v in VARIANTS:
    cols[v] = per_column(zl[zl['variant'] == v], 'column_held_out_score_', 'physical_column')
wide = pd.concat({k: t for k, t in cols.items()}, axis=1)
wide.columns = [f'{a}__{b}' for a, b in wide.columns]
wide.index.name = 'physical_column'
wide.to_csv(out('per_column_side_by_side.csv'))
common = sorted(set(cols['wikimedia'].index) & set(cols['binet_cleaned'].index))

# ---- 1. are the column numbers the same physical columns? correlation of lines per column at offsets
rows = []
for v in VARIANTS:
    for lag in (-2, -1, 0, 1, 2):
        a = cols['wikimedia']['n_lines']; b = cols[v]['n_lines'].copy(); b.index = b.index + lag
        k = sorted(set(a.index) & set(b.index))
        rows.append(dict(variant=v, zenodo_column_offset=lag, n_columns=len(k), pearson_lines_per_column=pearsonr(a[k], b[k])[0],
                         mean_abs_difference_lines=float((a[k] - b[k]).abs().mean())))
alignment = pd.DataFrame(rows); alignment.to_csv(out('column_alignment_check.csv'), index=False)

# ---- 2. agreement of per-column measurements
rows = []
pairs = [('wikimedia', 'binet_cleaned'), ('wikimedia', 'binet_direct'), ('binet_cleaned', 'binet_direct')]
for a, b in pairs:
    k = sorted(set(cols[a].index) & set(cols[b].index))
    for m in ['stroke_width_rel'] + [f'score_{f}' for f in FEATURES]:
        x, y = cols[a].loc[k, m], cols[b].loc[k, m]
        row = dict(source_a=a, source_b=b, measure=m, n_columns=len(k), pearson=pearsonr(x, y)[0], spearman=spearmanr(x, y)[0])
        if m.startswith('score'):
            row['same_sign_columns'] = int((np.sign(x) == np.sign(y)).sum())
            row['columns_with_different_sign'] = json.dumps([int(c) for c in x.index[np.sign(x) != np.sign(y)]])
        rows.append(row)
agreement = pd.DataFrame(rows); agreement.to_csv(out('per_column_agreement.csv'), index=False)

# ---- 3. cuts, bootstrap, permutation
wcut = w('cut_by_window.csv'); wboot = w('bootstrap_summary.csv'); wtest = w('permutation_tests.csv'); wcurve = w('cut_scan_curves.csv')
zcut = z('cut_summary.csv'); zboot = z('bootstrap_summary.csv'); ztest = z('permutation_tests.csv'); zcurve = z('cut_curves.csv')
wlines = cols['wikimedia']['n_lines']
rows = []
for f in FEATURES:
    c = wcut[(wcut['feature'] == f) & (wcut['window_lines'] == 1)].iloc[0]
    b = wboot[(wboot['feature'] == f) & (wboot['scheme'] == 'components_within_lines')].iloc[0]
    t = wtest[wtest['feature'] == f].set_index('blocks')
    rows.append(dict(source='wikimedia', feature=f, n_columns=54, n_lines=int(wlines.sum()),
                     cut_after=f"{c['after_column']}:{c['after_line']}", cut_position_in_columns=c['after_column'] + c['after_line'] / c['lines_in_column'],
                     F_like_max=c['F'], bootstrap_95=f"{b['from_position']} to {b['to_position']}",
                     modal_column=b['most_frequent_column'], share_in_modal_column=b['share_in_that_column'],
                     exceedances_columns=t.loc['columns', 'n_exceedances'], exceedances_sheets=t.loc['sheets', 'n_exceedances']))
    for v in VARIANTS:
        c = zcut[(zcut['variant'] == v) & (zcut['feature'] == f) & (zcut['unit_lines'] == 1)].iloc[0]
        b = zboot[(zboot['variant'] == v) & (zboot['feature'] == f) & (zboot['scheme'] == 'components_within_lines')].iloc[0]
        t = ztest[(ztest['variant'] == v) & (ztest['feature'] == f)].set_index('blocks')
        n = cols[v]['n_lines']
        rows.append(dict(source=v, feature=f, n_columns=len(n), n_lines=int(n.sum()),
                         cut_after=f"{c['left_column']}:{c['left_line']}", cut_position_in_columns=c['left_column'] + c['left_line'] / n[c['left_column']],
                         F_like_max=c['F_like_max'], bootstrap_95=f"column {b['from_column']}, line {b['from_line']} to column {b['to_column']}, line {b['to_line']}",
                         modal_column=b['most_frequent_column'], share_in_modal_column=b['share_in_that_column'],
                         exceedances_columns=t.loc['columns', 'n_exceedances'], exceedances_sheets=t.loc['sheets', 'n_exceedances']))
cuts = pd.DataFrame(rows); cuts.to_csv(out('cut_comparison.csv'), index=False)

# ---- 4. scan value at every column boundary, relative to each scan's own maximum
rows = []
for f in FEATURES:
    wf = wcurve.dropna(subset=[f'F_like_{f}'])
    last = wf.groupby('column')['line'].max()
    full = wlines
    for c in range(1, 54):
        r = dict(feature=f, boundary=f'{c}|{c + 1}', left_column=c)
        if c in last.index and last[c] == full[c]:
            x = wf[(wf['column'] == c) & (wf['line'] == last[c])][f'F_like_{f}'].iloc[0]
            r['wikimedia_relative_F'] = x / wf[f'F_like_{f}'].max()
        for v in VARIANTS:
            g = zcurve[(zcurve['variant'] == v) & (zcurve['feature'] == f) & zcurve['eligible']]
            b = g[(g['left_column'] == c) & (g['right_column'] == c + 1)]
            if len(b): r[f'{v}_relative_F'] = b['F_like'].iloc[0] / g['F_like'].max()
        rows.append(r)
boundaries = pd.DataFrame(rows); boundaries.to_csv(out('column_boundary_relative_F.csv'), index=False)
bc = []
for f in FEATURES:
    b = boundaries[boundaries['feature'] == f].dropna()
    for v in VARIANTS:
        bc.append(dict(feature=f, variant=v, n_boundaries=len(b), pearson_relative_F=pearsonr(b['wikimedia_relative_F'], b[f'{v}_relative_F'])[0],
                       wikimedia_best_boundary=b.loc[b['wikimedia_relative_F'].idxmax(), 'boundary'], zenodo_best_boundary=b.loc[b[f'{v}_relative_F'].idxmax(), 'boundary']))
boundary_corr = pd.DataFrame(bc); boundary_corr.to_csv(out('column_boundary_curve_agreement.csv'), index=False)

# ---- 5. held-out agreement
wa = w('column_held_out_window_accuracy.csv'); ws = w('sheet_held_out_snippet_accuracy.csv'); zm = z('held_out_snippet_metrics.csv')
rows = []
for f in FEATURES:
    for size in (1, 2, 3, 5, 10):
        a = wa[(wa['feature'] == f) & (wa['window_lines'] == size)].iloc[0]
        r = dict(held_out_unit='column', feature=f, snippet_lines=size, wikimedia=a['accuracy'], wikimedia_coverage=a['coverage'])
        for v in VARIANTS:
            m = zm[(zm['variant'] == v) & (zm['held_out_unit'] == 'column') & (zm['feature'] == f) & (zm['snippet_lines'] == size)].iloc[0]
            r[v], r[v + '_coverage'] = m['agreement'], m['coverage']
        rows.append(r)
held = pd.DataFrame(rows); held.to_csv(out('held_out_agreement_comparison.csv'), index=False)

# ---- figure
fig, axes = plt.subplots(4, 1, figsize=(15, 13), sharex=True)
for ax, m, title in zip(axes, ['stroke_width_rel'] + [f'score_{f}' for f in FEATURES],
                        ['relative stroke width (z-scored within source)', 'held-out score: stroke width', 'held-out score: raw shape', 'held-out score: stroke-normalized shape']):
    for name, colour in (('wikimedia', 'C0'), ('binet_cleaned', 'C1'), ('binet_direct', 'C2')):
        s = cols[name][m].reindex(range(1, 55))
        if m == 'stroke_width_rel': s = (s - s.mean()) / s.std()
        ax.plot(s.index, s.values, marker='o', markersize=3, color=colour, label=name)
    ax.axhline(0, color='black', linewidth=0.5); ax.set_title(title, fontsize=10); ax.legend(fontsize=8, ncol=3)
    for c in (16, 46): ax.axvspan(c - 0.5, c + 0.5, color='black', alpha=0.08)
axes[-1].set_xlabel('physical column (grey = no Zenodo image)'); axes[-1].set_xticks(range(1, 55, 2))
fig.tight_layout(); fig.savefig(out('per_column_comparison.png'), dpi=130)

pd.set_option('display.width', 250); pd.set_option('display.max_columns', 30); pd.set_option('display.max_colwidth', 60)
print(alignment.round(3).to_string()); print(agreement.round(3).to_string()); print(cuts.round(2).to_string()); print(boundary_corr.round(3).to_string())
print(held.round(3).to_string())
print(wide.loc[23:32, [c for c in wide.columns if 'score_shape' in c or 'score_stroke' in c]].round(2).T.to_string())
print(wide[[c for c in wide.columns if 'n_lines' in c]].T.to_string())
print(boundaries[(boundaries.left_column.between(24, 30))].round(2).to_string())
json.dump(dict(wikimedia_run=sys.argv[1], zenodo_run=sys.argv[2], zenodo_freeze_verified=True, common_columns=common,
               inputs_sha256={'wikimedia': {n: sha(os.path.join(W, n)) for n in ('line_features.csv', 'cut_by_window.csv', 'cut_scan_curves.csv', 'bootstrap_summary.csv', 'permutation_tests.csv', 'column_held_out_window_accuracy.csv')}}),
          open(out('comparison_metadata.json'), 'w'), indent=1)
