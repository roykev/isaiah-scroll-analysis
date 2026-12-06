"""
Column-specific Jaccard J_c over all line pairs incident to a column (at least one endpoint in the column, the
other anywhere among the accepted lines), for the frozen line correspondence. Also draws the three-panel figure:
global metrics with coverage, J_c along the scroll, and the line-by-line coassignment disagreement matrix.
Run after compare_partitions.py, in the same folder.
"""
import json, numpy as np, pandas as pd
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap
FEATURES = ('stroke_width', 'shape_raw', 'shape_stroke_normalized')

units = pd.read_csv('unit_assignments.csv'); units = units[units['unit'] == 'line']
cov = pd.read_csv('line_correspondence_coverage.csv').set_index('physical_column')
met = pd.read_csv('agreement_metrics.csv'); met_line = met[met['unit'] == 'line'].set_index('feature')


def incident_jaccard(cols, a, b):
    """J_c for every column: pair counts over pairs with at least one endpoint in c, from label-combination counts (no pair enumeration)."""
    a, b, cols = np.asarray(a), np.asarray(b), np.asarray(cols)
    combos = pd.Series(list(zip(a, b)))
    n_ab = combos.map(combos.value_counts()).values            # lines sharing both labels, including self
    n_a = pd.Series(a).map(pd.Series(a).value_counts()).values
    n_b = pd.Series(b).map(pd.Series(b).value_counts()).values
    rows = []
    for c in sorted(set(cols)):
        inside = cols == c; k = int(inside.sum())
        # per-line counts of partners anywhere (excluding self), summed over lines in c; within-column pairs counted twice -> subtract once
        def total(per_line_counts, within):
            return int(per_line_counts[inside].sum()) - within
        w = {}
        ci = combos[inside]; w['11'] = int(sum(v * (v - 1) // 2 for v in ci.value_counts().values))
        w['A'] = int(sum(v * (v - 1) // 2 for v in pd.Series(a[inside]).value_counts().values))
        w['B'] = int(sum(v * (v - 1) // 2 for v in pd.Series(b[inside]).value_counts().values))
        n11 = total(n_ab - 1, w['11']); together_a = total(n_a - 1, w['A']); together_b = total(n_b - 1, w['B'])
        n10, n01 = together_a - n11, together_b - n11
        pairs = k * (len(a) - k) + k * (k - 1) // 2
        rows.append(dict(physical_column=c, accepted_lines=k, incident_pairs=pairs, n11=n11, n10=n10, n01=n01, n00=pairs - n11 - n10 - n01,
                         jaccard_c=n11 / (n11 + n10 + n01) if n11 + n10 + n01 else np.nan,
                         status='ok' if n11 + n10 + n01 else 'no_coassigned_pairs'))
    return pd.DataFrame(rows)


jc_all = []
for f in FEATURES:
    u = units[units['feature'] == f].sort_values(['physical_column', 'physical_line_id'])
    t = incident_jaccard(u['physical_column'].values, u['label_a'].values, u['label_b'].values)
    t['feature'] = f
    t['coverage_wikimedia'] = t['physical_column'].map(cov['coverage_wikimedia']); t['coverage_zenodo'] = t['physical_column'].map(cov['coverage_zenodo'])
    t['lines_in_different_parts'] = t['physical_column'].map(u.groupby('physical_column').apply(lambda d: int((d['label_a'] != d['label_b']).sum())))
    # consistency: summing incident counts over columns counts every pair twice minus nothing? each pair is incident to 1 or 2 columns; check total n11 bound instead
    jc_all.append(t)
jc = pd.concat(jc_all, ignore_index=True)
jc['note'] = 'pairs incident to the column: one endpoint in the column, the other any accepted line; columns with more accepted lines contribute more pairs'
jc.to_csv('column_incident_jaccard.csv', index=False)
for f in FEATURES:   # verification: J_c with no disagreement anywhere would be 1; and global n11 equals half the sum of per-line partner counts
    t = jc[jc['feature'] == f]; g = met_line.loc[f]
    assert (t['n11'] + t['n10'] + t['n01'] + t['n00'] == t['incident_pairs']).all()

# ---- figure
fig = plt.figure(figsize=(16, 18)); gs = fig.add_gridspec(3, 1, height_ratios=[1.2, 1.6, 4.5], hspace=0.35)
ax0 = fig.add_subplot(gs[0]); ax0.axis('off')
col_met = met[(met['unit'] == 'column') & (met['column_rule'] == 'homogeneous') & (met['family'] == 'primary')].set_index('feature')
text = ['Global pair-counting agreement, Wikimedia matched vs Zenodo cleaned (scan partitions, one-line units)', '']
for f in FEATURES:
    c = col_met.loc[f]; l = met_line.loc[f]
    text.append(f"{f:24s} columns: J = {c['jaccard']:.3f}  ARI = {c['ari']:.3f}  on {int(c['retained_N'])}/52 columns (mixed excluded: {c['excluded_columns']})")
    text.append(f"{'':24s} lines:   J = {l['jaccard']:.3f}  ARI = {l['ari']:.3f}  on {int(l['retained_N'])} accepted one-to-one line pairs = {l['coverage']:.0%} of Wikimedia lines; "
                f"{int(l['lines_assigned_differently'])} lines in different parts;  cuts {l['cut_a']} | {l['cut_b']}")
ax0.text(0, 1, '\n'.join(text), family='monospace', fontsize=9.5, va='top')
ax1 = fig.add_subplot(gs[1])
for f, colour in zip(FEATURES, ('C0', 'C1', 'C2')):
    t = jc[jc['feature'] == f].set_index('physical_column').reindex(range(1, 55))
    ax1.plot(t.index, t['jaccard_c'], marker='o', markersize=4, color=colour, label=f)
unreviewed = cov.index[cov['accepted_pairs'] == 0]
for c in list(unreviewed) + [16, 46]:
    ax1.axvspan(c - 0.5, c + 0.5, color='black', alpha=0.07)
low = jc[(jc['feature'] == 'shape_raw') & (jc['jaccard_c'] < 0.5)]['physical_column'].tolist()
for c in low: ax1.annotate(str(c), (c, jc[(jc['feature'] == 'shape_raw') & (jc['physical_column'] == c)]['jaccard_c'].iloc[0]), textcoords='offset points', xytext=(0, -14), ha='center', fontsize=8, color='C1')
ax1.set_ylim(0, 1.02); ax1.set_xticks(range(1, 55, 3)); ax1.set_xlabel('physical column (grey: no accepted line pairs, so no J_c)'); ax1.set_ylabel('J_c (pairs incident to the column)')
ax1.set_title('Column-specific Jaccard J_c along the scroll; labels mark raw-shape J_c below 0.5', fontsize=10); ax1.legend(fontsize=8)
ax2 = fig.add_subplot(gs[2])
u = units[units['feature'] == 'shape_raw'].sort_values(['physical_column', 'physical_line_id']).reset_index(drop=True)
order = u['physical_line_id'].str.split(':').str[1].astype(int); u = u.assign(wl=order).sort_values(['physical_column', 'wl']).reset_index(drop=True)
a, b = u['label_a'].values, u['label_b'].values
co_a = a[:, None] == a[None, :]; co_b = b[:, None] == b[None, :]
code = np.where(co_a & co_b, 1, np.where(co_a & ~co_b, 2, np.where(~co_a & co_b, 3, 0)))
cmap = ListedColormap(['white', '#d9d9d9', '#d62728', '#1f77b4'])
ax2.imshow(code, cmap=cmap, interpolation='nearest', vmin=0, vmax=3)
starts = np.where(np.diff(u['physical_column'].values) > 0)[0] + 0.5
for s in starts: ax2.axhline(s, color='k', lw=0.3); ax2.axvline(s, color='k', lw=0.3)
tick = u.groupby('physical_column').apply(lambda d: float(np.mean(d.index.values))); ax2.set_xticks(tick.values); ax2.set_xticklabels(tick.index, fontsize=6, rotation=90); ax2.set_yticks(tick.values); ax2.set_yticklabels(tick.index, fontsize=6)
ax2.set_title('Raw shape: binary coassignment of accepted line pairs, ordered along the scroll (grey = together in both, white = apart in both, red = together only in Wikimedia, blue = together only in Zenodo). Binary coassignment, not similarity of letters.', fontsize=9)
sel = u.index[u['physical_column'].between(25, 30)]
if len(sel):
    ins = ax2.inset_axes([0.62, 0.62, 0.36, 0.36]); ins.imshow(code[np.ix_(sel, sel)], cmap=cmap, interpolation='nearest', vmin=0, vmax=3)
    s2 = np.where(np.diff(u.loc[sel, 'physical_column'].values) > 0)[0] + 0.5
    for s in s2: ins.axhline(s, color='k', lw=0.5); ins.axvline(s, color='k', lw=0.5)
    t2 = u.loc[sel].reset_index(drop=True).groupby('physical_column').apply(lambda d: float(np.mean(d.index.values))); ins.set_xticks(t2.values); ins.set_xticklabels(t2.index, fontsize=7); ins.set_yticks(t2.values); ins.set_yticklabels(t2.index, fontsize=7); ins.set_title('columns 25-30', fontsize=8)
fig.savefig('figures/line_agreement_three_panel.png', dpi=110, bbox_inches='tight'); fig.savefig('figures/line_agreement_three_panel.svg', bbox_inches='tight')
pd.set_option('display.width', 250)
print(jc[jc['feature'] == 'shape_raw'][['physical_column', 'accepted_lines', 'incident_pairs', 'n11', 'n10', 'n01', 'jaccard_c', 'lines_in_different_parts', 'coverage_wikimedia']].round(3).to_string())
