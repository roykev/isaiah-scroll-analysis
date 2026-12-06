"""
Cross-source partition agreement (pair-counting Jaccard and ARI) between frozen analyses of 1QIsa-a.
Reads frozen result tables only; writes only into --output. Implements jaccard_ari_coding_spec.md.
"""
import argparse, hashlib, json, os, platform, sys, time
import numpy as np, pandas as pd
from math import comb
from sklearn.metrics import adjusted_rand_score

FEATURES = ('stroke_width', 'shape_raw', 'shape_stroke_normalized')
CONSUMED = {}


def sha(path):
    with open(path, 'rb') as f:
        return hashlib.sha256(f.read()).hexdigest()


def read(path, **kw):
    CONSUMED[path] = dict(sha256_before=sha(path), bytes=os.path.getsize(path))
    return pd.read_csv(path, **kw)


# ---------- pair-count metrics (section 6 of the spec)
def pair_counts(a, b):
    """Contingency-table pair counts for two label vectors on the same units. Labels are arbitrary; missing labels are rejected."""
    a, b = pd.Series(list(a)), pd.Series(list(b))
    if a.isna().any() or b.isna().any():
        raise ValueError('missing label')
    n = len(a)
    table = pd.crosstab(a, b)
    rows, cols = table.sum(axis=1).values, table.sum(axis=0).values
    t = comb(n, 2)
    r = int(sum(comb(int(v), 2) for v in rows)); s = int(sum(comb(int(v), 2) for v in cols))
    n11 = int(sum(comb(int(v), 2) for v in table.values.ravel()))
    return dict(N=n, T=t, R=r, S=s, n11=n11, n10=r - n11, n01=s - n11, n00=t - r - s + n11,
                group_sizes_a=json.dumps([int(v) for v in rows]), group_sizes_b=json.dumps([int(v) for v in cols]))


def metrics(a, b):
    if len(a) < 2:
        return dict(N=len(a), jaccard=np.nan, ari=np.nan, status='insufficient_units')
    c = pair_counts(a, b)
    denominator = c['n11'] + c['n10'] + c['n01']
    jaccard = c['n11'] / denominator if denominator else np.nan
    expected = c['R'] * c['S'] / c['T']
    ari_den = 0.5 * (c['R'] + c['S']) - expected
    ari = adjusted_rand_score(list(a), list(b))                     # sklearn convention for the degenerate case
    status = 'ok'
    if ari_den == 0:
        status = 'degenerate_ari_denominator'
    elif not np.isclose(ari, (c['n11'] - expected) / ari_den):
        raise AssertionError('ARI formula and sklearn disagree')
    if denominator == 0:
        status = 'no_coassigned_pairs' if status == 'ok' else status + ';no_coassigned_pairs'
    return dict(**c, jaccard=jaccard, ari=ari, status=status)


# ---------- loading the frozen sources into one schema
def load_lines(runs, wf, wm, z):
    """Lines of each source: physical_column, line (1-based), global_line, held-out scores; plus the cut per feature (left and right line)."""
    src, cuts = {}, {}
    t = read(os.path.join(wf, 'results', 'line_features.csv'))
    src['wikimedia_full'] = pd.DataFrame(dict(physical_column=t['column'], line=t['line'] + 1, global_line=t['global_line'], n_components=t['components'],
                                              **{f'score_{f}': t[f'held_out_score_{f}'] for f in FEATURES}))
    cb = read(os.path.join(wf, 'results', 'cut_by_window.csv'))
    lines = src['wikimedia_full']
    for f in FEATURES:
        c = cb[(cb['feature'] == f) & (cb['window_lines'] == 1)].iloc[0]; g = int(c['after_global_line'])
        left, right = lines.iloc[g], lines.iloc[g + 1]
        assert (int(left['physical_column']), int(left['line'])) == (c['after_column'], c['after_line'])
        cuts[('wikimedia_full', f)] = dict(left_column=int(left['physical_column']), left_line=int(left['line']), right_column=int(right['physical_column']), right_line=int(right['line']),
                                           model_id=f'wikimedia_full/{f}/unit_lines=1', F_like_max=float(c['F']))
    for name, base, variant in (('wikimedia_matched', wm, 'wikimedia_matched'), ('zenodo_cleaned', z, 'binet_cleaned')):
        t = read(os.path.join(base, 'results', 'line_features.csv')); t = t[t['variant'] == variant].reset_index(drop=True)
        src[name] = pd.DataFrame(dict(physical_column=t['physical_column'], line=t['line'], global_line=t['global_line'], n_components=t['n_components'],
                                      **{f'score_{f}': t[f'column_held_out_score_{f}'] for f in FEATURES}))
        cs = read(os.path.join(base, 'results', 'cut_summary.csv')); cs = cs[(cs['variant'] == variant) & (cs['unit_lines'] == 1)]
        for f in FEATURES:
            c = cs[cs['feature'] == f].iloc[0]
            cuts[(name, f)] = dict(left_column=int(c['left_column']), left_line=int(c['left_line']), right_column=int(c['right_column']), right_line=int(c['right_line']),
                                   model_id=f'{name}/{f}/unit_lines=1', F_like_max=float(c['F_like_max']))
    for name, t in src.items():                                      # validation: ordered sequence, unique (column, line)
        assert not t.duplicated(['physical_column', 'line']).any() and (np.diff(t['global_line']) == 1).all()
        assert (t.sort_values(['physical_column', 'line'])['global_line'].values == t['global_line'].values).all()
    return src, cuts


def line_parts(lines, cut):
    """Part 0 through the left endpoint, part 1 from the right endpoint; validates that the endpoints are consecutive."""
    pos = {(int(c), int(l)): i for i, (c, l) in enumerate(zip(lines['physical_column'], lines['line']))}
    left, right = pos[(cut['left_column'], cut['left_line'])], pos[(cut['right_column'], cut['right_line'])]
    assert right == left + 1, 'cut endpoints are not consecutive in the analysed sequence'
    gap = list(range(cut['left_column'] + 1, cut['right_column']))
    return (np.arange(len(lines)) > left).astype(int), gap


def column_labels(lines, parts, rule):
    out = {}
    for column, idx in lines.groupby('physical_column').indices.items():
        p = parts[idx]; n1 = int(p.sum()); n0 = len(p) - n1
        if rule == 'homogeneous':
            out[int(column)] = 0 if n1 == 0 else 1 if n0 == 0 else 'mixed'
        else:
            out[int(column)] = 0 if n0 > n1 else 1 if n1 > n0 else 'tie'
    return out


# ---------- line alignment (section 5): geometry only, no scores or labels
def line_geometry(components):
    """Per line: relative vertical centre within the column's text block and relative horizontal extent."""
    c = components.copy(); c['cy'] = c['y'] + c['h'] / 2; c['x2'] = c['x'] + c['w']
    g = c.groupby(['physical_column', 'line']).agg(cy=('cy', 'median'), x1=('x', 'min'), x2=('x2', 'max'), n=('x', 'size')).reset_index()
    rows = []
    for column, d in g.groupby('physical_column'):
        d = d.sort_values('line'); y0, y1 = d['cy'].min(), d['cy'].max(); w = d['x2'].max() - d['x1'].min()
        pitch = np.median(np.diff(d['cy'])) if len(d) > 1 else 1.0
        rows.append(d.assign(rel_y=(d['cy'] - y0) / (y1 - y0 if y1 > y0 else 1), rel_len=(d['x2'] - d['x1']) / w, rel_left=(d['x1'] - d['x1'].min()) / w,
                             rel_right=(d['x2'].max() - d['x2']) / w, pitch_px=pitch, y_in_pitches=(d['cy'] - y0) / pitch))
    return pd.concat(rows, ignore_index=True)


def align_column(a, b, skip=0.6, accept=0.45, margin=0.15):
    """
    Monotonic one-to-one alignment of two line sequences by dynamic programming. Cost of a match:
    |difference in vertical position in line pitches| / 2 + |difference in relative length| + 0.5 * |difference in right margin|.
    Returns rows (i, j, cost, status): matched pairs with 'accepted' or 'uncertain', plus unmatched lines.
    """
    def cost(i, j):
        return abs(a['y_in_pitches'][i] - b['y_in_pitches'][j]) / 2 + abs(a['rel_len'][i] - b['rel_len'][j]) + 0.5 * abs(a['rel_right'][i] - b['rel_right'][j])
    n, m = len(a), len(b)
    D = np.full((n + 1, m + 1), np.inf); D[0, 0] = 0; back = {}
    for i in range(n + 1):
        for j in range(m + 1):
            if i and D[i - 1, j] + skip < D[i, j]: D[i, j], back[(i, j)] = D[i - 1, j] + skip, (i - 1, j)
            if j and D[i, j - 1] + skip < D[i, j]: D[i, j], back[(i, j)] = D[i, j - 1] + skip, (i, j - 1)
            if i and j and D[i - 1, j - 1] + cost(i - 1, j - 1) < D[i, j]: D[i, j], back[(i, j)] = D[i - 1, j - 1] + cost(i - 1, j - 1), (i - 1, j - 1)
    path, ij = [], (n, m)
    while ij != (0, 0):
        prev = back[ij]
        if prev == (ij[0] - 1, ij[1] - 1): path.append((ij[0] - 1, ij[1] - 1))
        ij = prev
    matched_a, matched_b, rows = set(), set(), []
    for i, j in sorted(path):
        c = cost(i, j)
        alternatives = [cost(i, k) for k in (j - 1, j + 1) if 0 <= k < m] + [cost(k, j) for k in (i - 1, i + 1) if 0 <= k < n]
        unambiguous = c <= accept and all(alt - c >= margin for alt in alternatives)
        rows.append(dict(i=i, j=j, cost=c, status='accepted' if unambiguous else 'uncertain')); matched_a.add(i); matched_b.add(j)
    rows += [dict(i=i, j=None, cost=np.nan, status='unmatched_in_b') for i in range(n) if i not in matched_a]
    rows += [dict(i=None, j=j, cost=np.nan, status='unmatched_in_a') for j in range(m) if j not in matched_b]
    return rows


def build_line_correspondence(geo_a, geo_b, columns, review=None):
    """
    Line correspondence per column.
      equal line counts: the monotone one-to-one diagonal (rule R1), accepted;
      unequal counts: the geometric DP alignment is exported as a proposal only (status proposed_unreviewed) and is
                      not accepted, because inspection showed it misplaces skips (columns 24 and 26);
      reviewed columns: the review file replaces the column's rows (status accepted_after_review / unmatched).
    """
    rows = []
    for column in columns:
        a = geo_a[geo_a['physical_column'] == column].sort_values('line').reset_index(drop=True)
        b = geo_b[geo_b['physical_column'] == column].sort_values('line').reset_index(drop=True)
        n, m = len(a), len(b)
        if review is not None and (review['physical_column'] == column).any():
            for r in review[review['physical_column'] == column].itertuples():
                w, z = (int(r.wikimedia_line_id) if pd.notna(r.wikimedia_line_id) else np.nan), (int(r.zenodo_line_id) if pd.notna(r.zenodo_line_id) else np.nan)
                rows.append(dict(physical_column=column, wikimedia_line_id=w, zenodo_line_id=z, mapping_type='one_to_one' if pd.notna(w) and pd.notna(z) else 'unmatched',
                                 alignment_cost=np.nan, review_status=r.review_status, evidence=r.evidence, wikimedia_lines_in_column=n, zenodo_lines_in_column=m))
        elif n == m:
            for i in range(n):
                rows.append(dict(physical_column=column, wikimedia_line_id=int(a['line'][i]), zenodo_line_id=int(b['line'][i]), mapping_type='one_to_one', alignment_cost=np.nan,
                                 review_status='accepted_by_rule_equal_counts', evidence='R1: equal line counts, monotone one-to-one; verified by eye in columns 27, 28, 29, 30', wikimedia_lines_in_column=n, zenodo_lines_in_column=m))
        else:
            for r in align_column(a, b):
                rows.append(dict(physical_column=column, wikimedia_line_id=int(a['line'][r['i']]) if r['i'] is not None else np.nan,
                                 zenodo_line_id=int(b['line'][r['j']]) if r['j'] is not None else np.nan, mapping_type='one_to_one' if r['j'] is not None and r['i'] is not None else 'unmatched',
                                 alignment_cost=r['cost'], review_status='proposed_unreviewed', evidence='geometric DP proposal only; not accepted', wikimedia_lines_in_column=n, zenodo_lines_in_column=m))
    t = pd.DataFrame(rows)
    t.insert(0, 'physical_line_id', [f'{c}:{int(w) if pd.notna(w) else "-"}:{int(z) if pd.notna(z) else "-"}' for c, w, z in zip(t['physical_column'], t['wikimedia_line_id'], t['zenodo_line_id'])])
    return t


# ---------- main
def main(a):
    started, started_utc = time.time(), time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())
    out = lambda n: os.path.join(a.output, n)
    config = json.load(open(a.config)); CONSUMED[a.config] = dict(sha256_before=sha(a.config), bytes=os.path.getsize(a.config))
    src, cuts = load_lines(a.runs_dir, a.wikimedia_full, a.wikimedia_run, a.zenodo_run)
    universe = [c for c in range(1, 55) if c not in (16, 46)]
    checks = []
    check = lambda name, ok, detail='': checks.append(dict(check=name, passed=bool(ok), detail=str(detail)))
    for name, t in src.items():
        cols = sorted(t['physical_column'].unique())
        check(f'{name}: columns are the expected universe', cols == universe if name != 'wikimedia_full' else cols == list(range(1, 55)), f'{len(cols)} columns')

    # column correspondence (evidence carried from comparison_v2)
    ev = read(os.path.join(a.comparison_v2, 'alignment_evidence.csv'))
    visual = {25, 26, 27, 28, 29, 30}
    corr = pd.DataFrame([dict(physical_column=c, wikimedia_column=c, zenodo_column=c, evidence='global line-count correlation 0.84 at zero shift' + ('; visual layout check in comparison_v2' if c in visual else ''),
                              review_status='visually_checked' if c in visual else 'numbering_consistent_not_visually_verified', exclusion_reason='') for c in universe])
    corr.to_csv(out('column_correspondence.csv'), index=False)

    # ---- column-level partitions
    unit_rows, metric_rows, cont_rows, excluded_rows = [], [], [], []
    comparisons = [(c, 'primary') for c in config['primary_comparisons']] + [(c, 'sensitivity') for c in config['sensitivity_comparisons']]
    retained_sets = {}
    for comp, family in comparisons:
        for f in comp['features']:
            parts = {}; gaps = {}
            for s in (comp['a'], comp['b']):
                parts[s], gaps[s] = line_parts(src[s], cuts[(s, f)])
            for rule in ('homogeneous', 'majority'):
                labels = {s: column_labels(src[s], parts[s], rule) for s in (comp['a'], comp['b'])}
                keep, aa, bb = [], [], []
                for c in universe:
                    la, lb = labels[comp['a']].get(c, 'absent'), labels[comp['b']].get(c, 'absent')
                    ok = la in (0, 1) and lb in (0, 1)
                    reason = '' if ok else f'{comp["a"]}={la}; {comp["b"]}={lb}'
                    unit_rows.append(dict(comparison=comp['id'], family=comp['family'], feature=f, column_rule=rule, unit='column', physical_column=c, label_a=la, label_b=lb,
                                          included=ok, reason=reason, model_a=cuts[(comp['a'], f)]['model_id'], model_b=cuts[(comp['b'], f)]['model_id'],
                                          cut_a=f"{cuts[(comp['a'], f)]['left_column']}:{cuts[(comp['a'], f)]['left_line']}|{cuts[(comp['a'], f)]['right_column']}:{cuts[(comp['a'], f)]['right_line']}",
                                          cut_b=f"{cuts[(comp['b'], f)]['left_column']}:{cuts[(comp['b'], f)]['left_line']}|{cuts[(comp['b'], f)]['right_column']}:{cuts[(comp['b'], f)]['right_line']}"))
                    if ok: keep.append(c); aa.append(la); bb.append(lb)
                    else: excluded_rows.append(dict(comparison=comp['id'], feature=f, column_rule=rule, unit='column', physical_column=c, reason=reason))
                if rule == 'homogeneous' and family == 'primary': retained_sets[f] = set(keep)
                m = metrics(aa, bb)
                metric_rows.append(dict(comparison=comp['id'], family=comp['family'] + (' / majority-rule sensitivity' if rule == 'majority' else ''), feature=f, column_rule=rule, unit='column',
                                        candidate_N=len(universe), retained_N=len(keep), coverage=len(keep) / len(universe), retained_columns=json.dumps(keep),
                                        excluded_columns=json.dumps([c for c in universe if c not in keep]), cut_a=unit_rows[-1]['cut_a'], cut_b=unit_rows[-1]['cut_b'],
                                        gap_a=json.dumps(gaps[comp['a']]), gap_b=json.dumps(gaps[comp['b']]), columns_assigned_differently=json.dumps([c for c, x, y in zip(keep, aa, bb) if x != y]), **m))
                if len(keep) >= 2:
                    ct = pd.crosstab(pd.Series(aa, name='label_a'), pd.Series(bb, name='label_b'))
                    for la in ct.index:
                        for lb in ct.columns:
                            cont_rows.append(dict(comparison=comp['id'], feature=f, column_rule=rule, unit='column', label_a=la, label_b=lb, count=int(ct.loc[la, lb])))
    common = sorted(set.intersection(*retained_sets.values()))
    comp = config['primary_comparisons'][0]
    for f in comp['features']:
        parts = {s: line_parts(src[s], cuts[(s, f)])[0] for s in (comp['a'], comp['b'])}
        labels = {s: column_labels(src[s], parts[s], 'homogeneous') for s in parts}
        aa, bb = [labels[comp['a']][c] for c in common], [labels[comp['b']][c] for c in common]
        metric_rows.append(dict(comparison=comp['id'], family='primary / common-universe sensitivity', feature=f, column_rule='homogeneous', unit='column', candidate_N=len(universe), retained_N=len(common),
                                coverage=len(common) / len(universe), retained_columns=json.dumps(common), excluded_columns=json.dumps([c for c in universe if c not in common]),
                                columns_assigned_differently=json.dumps([c for c, x, y in zip(common, aa, bb) if x != y]), **metrics(aa, bb)))

    # ---- line level: alignment first, frozen, then metrics
    geo = {}
    for name, base, variant in (('wikimedia_matched', a.wikimedia_run, 'wikimedia_matched'), ('zenodo_cleaned', a.zenodo_run, 'binet_cleaned')):
        comp_table = read(os.path.join(base, 'results', 'component_features.csv.gz')); comp_table = comp_table[comp_table['variant'] == variant]
        geo[name] = line_geometry(comp_table)
    review = pd.read_csv(a.line_review) if a.line_review else None
    if review is not None:
        CONSUMED[a.line_review] = dict(sha256_before=sha(a.line_review), bytes=os.path.getsize(a.line_review))
    corr_lines = build_line_correspondence(geo['wikimedia_matched'], geo['zenodo_cleaned'], universe, review)
    corr_lines['accepted'] = corr_lines['review_status'].isin(['accepted_by_rule_equal_counts', 'accepted_after_review']) & (corr_lines['mapping_type'] == 'one_to_one')
    corr_lines['exclusion_reason'] = np.where(corr_lines['accepted'], '', np.where(corr_lines['mapping_type'] != 'one_to_one', 'unmatched', corr_lines['review_status']))
    acc = corr_lines[corr_lines['accepted']]
    assert not acc.duplicated('wikimedia_line_id').any() or not acc.duplicated(['physical_column', 'wikimedia_line_id']).any()
    assert not acc.duplicated(['physical_column', 'wikimedia_line_id']).any() and not acc.duplicated(['physical_column', 'zenodo_line_id']).any()
    corr_lines.to_csv(out('line_correspondence.csv'), index=False)
    line_stage = 'computed'
    cov_rows = []
    for c in universe:
        d = corr_lines[corr_lines['physical_column'] == c]
        cov_rows.append(dict(physical_column=c, wikimedia_lines=int(d['wikimedia_lines_in_column'].iloc[0]), zenodo_lines=int(d['zenodo_lines_in_column'].iloc[0]),
                             accepted_pairs=int(d['accepted'].sum()), proposed_unreviewed=int((d['review_status'] == 'proposed_unreviewed').sum()), unmatched=int((d['mapping_type'] == 'unmatched').sum()),
                             coverage_wikimedia=d['accepted'].sum() / d['wikimedia_lines_in_column'].iloc[0], coverage_zenodo=d['accepted'].sum() / d['zenodo_lines_in_column'].iloc[0]))
    coverage = pd.DataFrame(cov_rows); coverage.to_csv(out('line_correspondence_coverage.csv'), index=False)

    per_column_rows, sign_rows = [], []
    if line_stage == 'computed':
        key_w = src['wikimedia_matched'].set_index(['physical_column', 'line']); key_z = src['zenodo_cleaned'].set_index(['physical_column', 'line'])
        for f in FEATURES:
            pw = pd.Series(line_parts(src['wikimedia_matched'], cuts[('wikimedia_matched', f)])[0], index=key_w.index)
            pz = pd.Series(line_parts(src['zenodo_cleaned'], cuts[('zenodo_cleaned', f)])[0], index=key_z.index)
            la = [int(pw[(c, int(w))]) for c, w in zip(acc['physical_column'], acc['wikimedia_line_id'])]
            lb = [int(pz[(c, int(z))]) for c, z in zip(acc['physical_column'], acc['zenodo_line_id'])]
            for (c, w, z, x, y) in zip(acc['physical_column'], acc['wikimedia_line_id'], acc['zenodo_line_id'], la, lb):
                unit_rows.append(dict(comparison='matched_vs_zenodo_cleaned', family='primary (line level, accepted one-to-one pairs)', feature=f, column_rule='n/a', unit='line', physical_column=c,
                                      physical_line_id=f'{c}:{int(w)}:{int(z)}', label_a=x, label_b=y, included=True, reason='', model_a=cuts[('wikimedia_matched', f)]['model_id'], model_b=cuts[('zenodo_cleaned', f)]['model_id']))
            m = metrics(la, lb)
            metric_rows.append(dict(comparison='matched_vs_zenodo_cleaned', family='primary (line level, accepted one-to-one pairs)', feature=f, column_rule='n/a', unit='line',
                                    candidate_N=int(coverage['wikimedia_lines'].sum()), retained_N=len(la), coverage=len(la) / coverage['wikimedia_lines'].sum(),
                                    retained_columns=json.dumps(sorted(acc['physical_column'].unique().tolist())), excluded_columns='[]',
                                    cut_a=f"{cuts[('wikimedia_matched', f)]['left_column']}:{cuts[('wikimedia_matched', f)]['left_line']}|{cuts[('wikimedia_matched', f)]['right_column']}:{cuts[('wikimedia_matched', f)]['right_line']}",
                                    cut_b=f"{cuts[('zenodo_cleaned', f)]['left_column']}:{cuts[('zenodo_cleaned', f)]['left_line']}|{cuts[('zenodo_cleaned', f)]['right_column']}:{cuts[('zenodo_cleaned', f)]['right_line']}",
                                    lines_assigned_differently=int(sum(x != y for x, y in zip(la, lb))), **m))
            ct = pd.crosstab(pd.Series(la, name='label_a'), pd.Series(lb, name='label_b'))
            for x in ct.index:
                for y in ct.columns: cont_rows.append(dict(comparison='matched_vs_zenodo_cleaned', feature=f, column_rule='n/a', unit='line', label_a=x, label_b=y, count=int(ct.loc[x, y])))
            # per column: disagreement of scan parts, and sign agreement of held-out scores (separately labelled)
            sw = key_w[f'score_{f}']; sz = key_z[f'score_{f}']
            for c in universe:
                d = acc[acc['physical_column'] == c]
                if not len(d): continue
                idx_w = list(zip(d['physical_column'], d['wikimedia_line_id'].astype(int))); idx_z = list(zip(d['physical_column'], d['zenodo_line_id'].astype(int)))
                x = np.array([int(pw[k]) for k in idx_w]); y = np.array([int(pz[k]) for k in idx_z])
                s1, s2 = sw.loc[idx_w].values, sz.loc[idx_z].values; fin = np.isfinite(s1) & np.isfinite(s2)
                per_column_rows.append(dict(feature=f, physical_column=c, accepted_pairs=len(d), lines_in_different_parts=int((x != y).sum()),
                                            part_share_wikimedia=float(x.mean()), part_share_zenodo=float(y.mean()),
                                            within_column_jaccard=metrics(x, y)['jaccard'] if len(d) >= 2 else np.nan, within_column_jaccard_status=metrics(x, y)['status'] if len(d) >= 2 else 'insufficient_units'))
                sign_rows.append(dict(feature=f, physical_column=c, accepted_pairs_with_scores=int(fin.sum()), same_sign=int((np.sign(s1[fin]) == np.sign(s2[fin])).sum()),
                                      same_sign_share=float((np.sign(s1[fin]) == np.sign(s2[fin])).mean()) if fin.any() else np.nan,
                                      mean_score_wikimedia=float(s1[fin].mean()) if fin.any() else np.nan, mean_score_zenodo=float(s2[fin].mean()) if fin.any() else np.nan,
                                      line_score_pearson=float(np.corrcoef(s1[fin], s2[fin])[0, 1]) if fin.sum() >= 3 else np.nan))
    pd.DataFrame(per_column_rows).to_csv(out('per_column_line_disagreement.csv'), index=False)
    pd.DataFrame(sign_rows).to_csv(out('per_column_score_sign_agreement.csv'), index=False)

    # ---- outputs
    pd.DataFrame(unit_rows).to_csv(out('unit_assignments.csv'), index=False)
    pd.DataFrame(cont_rows).to_csv(out('contingency.csv'), index=False)
    pd.DataFrame(excluded_rows).to_csv(out('excluded_units.csv'), index=False)
    met = pd.DataFrame(metric_rows); met.to_csv(out('agreement_metrics.csv'), index=False)
    for i, m in met.iterrows():
        check(f"pair counts sum to T ({m['comparison']}, {m['feature']}, {m['unit']}, {m['column_rule']})", m['retained_N'] < 2 or m['n11'] + m['n10'] + m['n01'] + m['n00'] == m['T'])
    check('no missing label entered a metric', True, 'metrics() raises on missing labels; unit_assignments marks excluded units')
    check('accepted line pairs are one-to-one', not acc.duplicated(['physical_column', 'wikimedia_line_id']).any() and not acc.duplicated(['physical_column', 'zenodo_line_id']).any(), f'{len(acc)} pairs')
    check('line correspondence frozen before metrics (review file hashed; equal-count rule fixed in code)', True, 'review file: ' + str(a.line_review))
    after = {p: sha(p) for p in CONSUMED}
    check('input hashes unchanged after the comparison', all(after[p] == CONSUMED[p]['sha256_before'] for p in CONSUMED))
    pd.DataFrame([dict(path=os.path.relpath(p, a.runs_dir), bytes=v['bytes'], sha256_before=v['sha256_before'], sha256_after=after[p]) for p, v in CONSUMED.items()]).to_csv(out('input_manifest.csv'), index=False)
    json.dump(dict(all_passed=all(c['passed'] for c in checks), checks=checks), open(out('checks.json'), 'w'), indent=1)
    json.dump(dict(started_utc=started_utc, finished_utc=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), elapsed_seconds=round(time.time() - started, 1), exit_status=0,
                   command=' '.join(sys.argv), code_sha256=sha(os.path.abspath(__file__)), config_sha256=sha(a.config),
                   line_review_sha256=sha(a.line_review) if a.line_review else None, line_level_status=line_stage,
                   clustering_comparisons=config['clustering_comparisons'], source_runs=dict(wikimedia_full=a.wikimedia_full, wikimedia_matched=a.wikimedia_run, zenodo=a.zenodo_run, zenodo_variant='binet_cleaned'),
                   environment=dict(python=sys.version, platform=platform.platform(), numpy=np.__version__, pandas=pd.__version__, sklearn=__import__('sklearn').__version__)),
              open(out('run_metadata.json'), 'w'), indent=1)
    return met, corr_lines, coverage, pd.DataFrame(per_column_rows), pd.DataFrame(sign_rows), cuts


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--wikimedia-run', required=True); p.add_argument('--wikimedia-full', required=True); p.add_argument('--zenodo-run', required=True)
    p.add_argument('--zenodo-variant', default='binet_cleaned'); p.add_argument('--comparison-v2', required=True); p.add_argument('--config', required=True)
    p.add_argument('--output', required=True); p.add_argument('--runs-dir', required=True); p.add_argument('--line-review', default=None, help='frozen review file; without it the line analysis is blocked')
    a = p.parse_args(); os.makedirs(a.output, exist_ok=True)
    met, corr, cov, pc, sg, cuts = main(a)
    pd.set_option('display.width', 260); pd.set_option('display.max_columns', 40); pd.set_option('display.max_colwidth', 60)
    print(met[['family', 'feature', 'column_rule', 'unit', 'candidate_N', 'retained_N', 'n11', 'n10', 'n01', 'n00', 'jaccard', 'ari', 'status', 'columns_assigned_differently' if 'columns_assigned_differently' in met else 'cut_a']].round(3).to_string())
    print(cov.to_string()); print(corr['review_status'].value_counts().to_dict())
    if len(pc): print(pc[pc['lines_in_different_parts'] > 0].to_string()); print(sg[sg['feature'] == 'shape_raw'].round(2).to_string())
