"""
Corrected post-freeze comparison of three frozen runs on 1QIsa-a:
  wikimedia_full     54 fitted columns (composite photograph)
  wikimedia_matched  52 fitted columns (same measurements, columns 16 and 46 removed before fitting)
  zenodo_cleaned     52 columns (BiNet images, cleaned variant); zenodo_direct is a descriptive appendix only
Reads result tables only and writes only into its own folder. Columns are matched by physical number.
Line numbers are source-specific: they are never treated as the same physical line across image sources.

Differences from the first comparison script (compare_v1_original.py): no imputation of missing values
(finite values and positive weights only, with an audit); pairwise-complete correlations with the column IDs
exported; cuts exported with both sides and the gap; boundary curves only at adjacent, admissible boundaries.
"""
import argparse, hashlib, json, os
import numpy as np, pandas as pd
from scipy.stats import pearsonr, spearmanr

FEATURES = ('stroke_width', 'shape_raw', 'shape_stroke_normalized')
MEASURES = ('stroke_width_rel',) + tuple(f'score_{f}' for f in FEATURES)
CONTRASTS = (('wikimedia_full', 'wikimedia_matched'), ('wikimedia_full', 'zenodo_cleaned'), ('wikimedia_matched', 'zenodo_cleaned'))
APPENDIX = (('wikimedia_full', 'zenodo_direct'), ('zenodo_cleaned', 'zenodo_direct'))
CONSUMED = {}


def sha(path):
    with open(path, 'rb') as f:
        return hashlib.sha256(f.read()).hexdigest()


def read(base, name):
    path = os.path.join(base, name)
    CONSUMED[os.path.relpath(path, os.path.dirname(os.path.dirname(base)))] = sha(path)
    return pd.read_csv(path)


# ---------- missing-value-safe summaries
def weighted_column_mean(values, weights):
    """Component-weighted mean over lines with a finite value and a finite positive weight. Nothing is imputed."""
    values, weights = np.asarray(values, float), np.asarray(weights, float)
    ok = np.isfinite(values) & np.isfinite(weights) & (weights > 0)
    return dict(mean=float(np.average(values[ok], weights=weights[ok])) if ok.any() else np.nan,
                lines_included=int(ok.sum()), lines_excluded=int((~ok).sum()),
                weight_included=float(weights[ok].sum()), weight_excluded=float(np.nansum(np.where(ok, 0, np.where(np.isfinite(weights), weights, 0)))))


def pairwise(x, y):
    """Pearson and Spearman on the columns where both values are finite; returns the IDs actually used."""
    both = pd.concat([x, y], axis=1, keys=['a', 'b']).dropna()
    both = both[np.isfinite(both['a']) & np.isfinite(both['b'])]
    if len(both) < 3:
        return dict(n_columns=len(both), column_ids=json.dumps([int(i) for i in both.index]), pearson=np.nan, spearman=np.nan)
    return dict(n_columns=len(both), column_ids=json.dumps([int(i) for i in both.index]),
                pearson=float(pearsonr(both['a'], both['b'])[0]), spearman=float(spearmanr(both['a'], both['b'])[0]))


def cut_sides(lines, left_global):
    """Both sides of a cut from the ordered line table: last line before it and first line after it."""
    left, right = lines.iloc[left_global], lines.iloc[left_global + 1]
    return dict(left_column=int(left['column']), left_line=int(left['line']), right_column=int(right['column']), right_line=int(right['line']),
                gap_columns=json.dumps(list(range(int(left['column']) + 1, int(right['column'])))))


# ---------- loading into one schema: column, line (1-based), n_components, stroke_width_rel, score_<feature>
def load_sources(wf_dir, wm_dir, z_dir):
    src = {}
    t = read(wf_dir, 'line_features.csv')
    src['wikimedia_full'] = pd.DataFrame(dict(column=t['column'], line=t['line'] + 1, n_components=t['components'], stroke_width_rel=t['stroke_width_rel'],
                                              **{f'score_{f}': t[f'held_out_score_{f}'] for f in FEATURES}))
    t = read(wm_dir, 'line_features.csv')
    src['wikimedia_matched'] = pd.DataFrame(dict(column=t['physical_column'], line=t['line'], n_components=t['n_components'], stroke_width_rel=t['stroke_width_rel'],
                                                 **{f'score_{f}': t[f'column_held_out_score_{f}'] for f in FEATURES}))
    t = read(z_dir, 'line_features.csv')
    for name, variant in (('zenodo_cleaned', 'binet_cleaned'), ('zenodo_direct', 'binet_direct')):
        g = t[t['variant'] == variant].reset_index(drop=True)
        src[name] = pd.DataFrame(dict(column=g['physical_column'], line=g['line'], n_components=g['n_components'], stroke_width_rel=g['stroke_width_rel'],
                                      **{f'score_{f}': g[f'column_held_out_score_{f}'] for f in FEATURES}))
    return src


def per_column(lines):
    rows, audit = {}, []
    for column, d in lines.groupby('column'):
        row = dict(n_lines=len(d), n_components=int(d['n_components'].sum()))
        for m in MEASURES:
            s = weighted_column_mean(d[m], d['n_components'])
            row[m] = s['mean']
            audit.append(dict(column=int(column), measure=m, nonfinite_values=int((~np.isfinite(d[m].astype(float))).sum()),
                              nonpositive_or_nonfinite_weights=int((~(np.isfinite(d['n_components'].astype(float)) & (d['n_components'] > 0))).sum()),
                              **{k: v for k, v in s.items() if k != 'mean'}))
        rows[int(column)] = row
    return pd.DataFrame.from_dict(rows, orient='index'), pd.DataFrame(audit)


def main(a):
    here = os.path.dirname(os.path.abspath(__file__))
    out = lambda n: os.path.join(here, n)
    wf, wm, zd = (os.path.join(d, 'results') for d in (a.wikimedia_full, a.wikimedia_matched, a.zenodo))
    for run in (a.wikimedia_matched, a.zenodo):                      # both must be frozen and intact
        freeze = json.load(open(os.path.join(run, 'freeze_manifest.json')))
        key = 'results_sha256' if 'results_sha256' in freeze else 'primary_results_sha256'
        assert all(sha(os.path.join(run, 'results', f)) == h for f, h in freeze[key].items()), f'{run} changed after its freeze'
    src = load_sources(wf, wm, zd)

    # ---- missing-value audit and per-column summaries
    cols, audits = {}, []
    for name, lines in src.items():
        cols[name], audit = per_column(lines)
        audits.append(audit.assign(source=name))
    audit = pd.concat(audits, ignore_index=True)
    audit.to_csv(out('missing_value_audit.csv'), index=False)
    any_missing = int(audit['nonfinite_values'].sum() + audit['nonpositive_or_nonfinite_weights'].sum())

    # reference sides per column and feature (None = ambiguous fold; a score still exists for it)
    def sides(table, block_col, feature_col='feature'):
        t = table.copy(); t['column'] = t[block_col].str.split().str[1].astype(int)
        return t.pivot(index='column', columns=feature_col, values='reference_side')
    side = {'wikimedia_full': sides(read(wf, 'column_held_out_folds.csv'), 'held_out_block')}
    f = read(wm, 'held_out_folds.csv'); side['wikimedia_matched'] = sides(f[f['held_out_unit'] == 'column'], 'held_out_block')
    f = read(zd, 'held_out_folds.csv')
    for name, variant in (('zenodo_cleaned', 'binet_cleaned'), ('zenodo_direct', 'binet_direct')):
        side[name] = sides(f[(f['held_out_unit'] == 'column') & (f['variant'] == variant)], 'held_out_block')
    wide = []
    for name in src:
        t = cols[name].copy()
        for ft in FEATURES:
            t[f'reference_side_{ft}'] = side[name][ft].reindex(t.index).fillna('ambiguous')
        wide.append(t.add_prefix(name + '__'))
    wide = pd.concat(wide, axis=1).reindex(range(1, 55)); wide.index.name = 'physical_column'
    wide.to_csv(out('per_column_side_by_side.csv'))

    # ---- per-column agreement, pairwise complete, whole scroll and away from the transition
    subsets = {'all shared columns': lambda c: True, 'columns 1-24 only': lambda c: c <= 24, 'columns 31-54 only': lambda c: c >= 31}
    rows = []
    for group, pairs in (('main', CONTRASTS), ('appendix (direct variant, descriptive)', APPENDIX)):
        for s1, s2 in pairs:
            for m in MEASURES:
                for subset, keep in subsets.items():
                    idx = [c for c in sorted(set(cols[s1].index) & set(cols[s2].index)) if keep(c)]
                    x, y = cols[s1].loc[idx, m], cols[s2].loc[idx, m]
                    row = dict(group=group, source_a=s1, source_b=s2, measure=m, subset=subset, **pairwise(x, y))
                    if m.startswith('score') and subset == 'all shared columns':
                        fin = np.isfinite(x) & np.isfinite(y)
                        row['same_sign_columns'] = int((np.sign(x[fin]) == np.sign(y[fin])).sum())
                        row['columns_with_different_sign'] = json.dumps([int(c) for c in x[fin].index[np.sign(x[fin]) != np.sign(y[fin])]])
                    rows.append(row)
    agreement = pd.DataFrame(rows); agreement.to_csv(out('per_column_agreement.csv'), index=False)

    # ---- cuts with explicit two-sided coordinates
    cut_rows = []
    wcut, wboot, wtest = read(wf, 'cut_by_window.csv'), read(wf, 'bootstrap_summary.csv'), read(wf, 'permutation_tests.csv')
    for ft in FEATURES:
        c = wcut[(wcut['feature'] == ft) & (wcut['window_lines'] == 1)].iloc[0]
        s = cut_sides(src['wikimedia_full'], int(c['after_global_line']))
        assert (s['left_column'], s['left_line']) == (c['after_column'], c['after_line'])       # convention check against the producing table
        b = wboot[wboot['feature'] == ft].set_index('scheme'); t = wtest[wtest['feature'] == ft].set_index('blocks')
        cut_rows.append(dict(source='wikimedia_full', feature=ft, fitted_columns=54, n_lines=len(src['wikimedia_full']), **s, F_like_max=c['F'],
                             source_convention="cut_by_window.csv: after_column/after_line = last line before the cut, 1-based (scroll_lines.describe_cut); right side taken from the next row of the ordered line table",
                             bootstrap_95_components_within_lines=f"{b.loc['components_within_lines', 'from_position']} to {b.loc['components_within_lines', 'to_position']}",
                             bootstrap_95_lines_within_columns=f"{b.loc['lines_within_columns', 'from_position']} to {b.loc['lines_within_columns', 'to_position']}",
                             bootstrap_modal_column=int(b.loc['components_within_lines', 'most_frequent_column']), share_in_modal_column=b.loc['components_within_lines', 'share_in_that_column'],
                             exceedances_columns=int(t.loc['columns', 'n_exceedances']), exceedances_sheets=int(t.loc['sheets', 'n_exceedances']), n_permutations=int(t.loc['columns', 'n_permutations'])))
    for name, base, variant in (('wikimedia_matched', wm, 'wikimedia_matched'), ('zenodo_cleaned', zd, 'binet_cleaned'), ('zenodo_direct', zd, 'binet_direct')):
        zc, zb, zt = read(base, 'cut_summary.csv'), read(base, 'bootstrap_summary.csv'), read(base, 'permutation_tests.csv')
        for ft in FEATURES:
            c = zc[(zc['variant'] == variant) & (zc['feature'] == ft) & (zc['unit_lines'] == 1)].iloc[0]
            b = zb[(zb['variant'] == variant) & (zb['feature'] == ft)].set_index('scheme'); t = zt[(zt['variant'] == variant) & (zt['feature'] == ft)].set_index('blocks')
            iv = lambda k: f"column {b.loc[k, 'from_column']}, line {b.loc[k, 'from_line']} to column {b.loc[k, 'to_column']}, line {b.loc[k, 'to_line']}"
            cut_rows.append(dict(source=name, feature=ft, fitted_columns=src[name]['column'].nunique(), n_lines=len(src[name]),
                                 left_column=int(c['left_column']), left_line=int(c['left_line']), right_column=int(c['right_column']), right_line=int(c['right_line']),
                                 gap_columns=c['missing_columns_in_bracket'], F_like_max=c['F_like_max'],
                                 source_convention="cut_summary.csv: left = last line before the cut, right = first line after it, 1-based (zenodo_isaiah.analyse_variant)",
                                 bootstrap_95_components_within_lines=iv('components_within_lines'), bootstrap_95_lines_within_columns=iv('lines_within_columns'),
                                 bootstrap_modal_column=int(b.loc['components_within_lines', 'most_frequent_column']), share_in_modal_column=b.loc['components_within_lines', 'share_in_that_column'],
                                 exceedances_columns=int(t.loc['columns', 'n_exceedances']), exceedances_sheets=int(t.loc['sheets', 'n_exceedances']), n_permutations=int(t.loc['columns', 'n_permutations'])))
    cuts = pd.DataFrame(cut_rows)
    cuts['bootstrap_note'] = 'conditional interval in this source\'s own line numbering; physical overlap with another image source is not assessed'
    cuts.to_csv(out('cut_comparison.csv'), index=False)

    # ---- boundary curves: adjacent physical boundaries, admissible in the source
    curves = {}
    t = read(wf, 'cut_scan_curves.csv'); last = src['wikimedia_full'].groupby('column')['line'].max()
    for ft in FEATURES:
        g = t.dropna(subset=[f'F_like_{ft}']); g = g[g['line'] == g['column'].map(last)]
        curves[('wikimedia_full', ft)] = (g.set_index('column')[f'F_like_{ft}'], t[f'F_like_{ft}'].max())
    for name, base, variant in (('wikimedia_matched', wm, 'wikimedia_matched'), ('zenodo_cleaned', zd, 'binet_cleaned'), ('zenodo_direct', zd, 'binet_direct')):
        t = read(base, 'cut_curves.csv')
        for ft in FEATURES:
            g = t[(t['variant'] == variant) & (t['feature'] == ft) & t['eligible']]
            b = g[g['right_column'] == g['left_column'] + 1]                       # adjacent physical columns only; gaps excluded
            curves[(name, ft)] = (b.set_index('left_column')['F_like'], g['F_like'].max())
    rows = []
    for ft in FEATURES:
        for c in range(1, 54):
            r = dict(feature=ft, boundary=f'{c}|{c + 1}', left_column=c)
            for name in src:
                v, mx = curves[(name, ft)]
                r[f'{name}_F_like'] = v.get(c, np.nan); r[f'{name}_relative_to_own_maximum'] = v.get(c, np.nan) / mx
            rows.append(r)
    boundaries = pd.DataFrame(rows); boundaries.to_csv(out('column_boundary_curves.csv'), index=False)
    rows = []
    for group, pairs in (('main', CONTRASTS), ('appendix (direct variant, descriptive)', APPENDIX)):
        for s1, s2 in pairs:
            for ft in FEATURES:
                b = boundaries[boundaries['feature'] == ft].set_index('left_column')
                x, y = b[f'{s1}_relative_to_own_maximum'], b[f'{s2}_relative_to_own_maximum']
                p = pairwise(x, y); both = x.notna() & y.notna()
                rows.append(dict(group=group, source_a=s1, source_b=s2, feature=ft, n_boundaries=p['n_columns'], boundary_left_columns=p['column_ids'],
                                 pearson_relative_curves=p['pearson'], best_boundary_a=b.loc[x[both].idxmax()].name, best_boundary_b=b.loc[y[both].idxmax()].name,
                                 note='descriptive; own-maximum scaling does not make F-like magnitudes equivalent, and neighbouring boundaries are not independent'))
    boundary_agreement = pd.DataFrame(rows); boundary_agreement.to_csv(out('column_boundary_curve_agreement.csv'), index=False)

    # ---- held-out agreement: column with column, sheet with sheet
    rows = []
    def add(source, unit, ft, t):
        for x in t.itertuples():
            rows.append(dict(source=source, held_out_unit=unit, feature=ft, snippet_lines=int(x.lines), n_correct=int(x.n_correct), n_evaluated=int(x.n_evaluated),
                             n_ambiguous=int(x.n_ambiguous), n_candidate_snippets=int(x.n_candidate_snippets), agreement=x.agreement, coverage=x.coverage))
    t = read(wf, 'column_held_out_window_accuracy.csv').rename(columns={'window_lines': 'lines', 'accuracy': 'agreement'})
    for ft in FEATURES: add('wikimedia_full', 'column', ft, t[t['feature'] == ft])
    t = read(wf, 'sheet_held_out_snippet_accuracy.csv').rename(columns={'window_lines': 'lines', 'accuracy': 'agreement'})
    for ft, letters in (('shape_raw', 'raw'), ('shape_stroke_normalized', 'stroke_normalized')):
        add('wikimedia_full', 'sheet', ft, t[(t['letters'] == letters) & (t['vectors'] == 'shape')])
    for name, base, variant in (('wikimedia_matched', wm, 'wikimedia_matched'), ('zenodo_cleaned', zd, 'binet_cleaned'), ('zenodo_direct', zd, 'binet_direct')):
        t = read(base, 'held_out_snippet_metrics.csv').rename(columns={'snippet_lines': 'lines'})
        for unit in ('column', 'sheet'):
            for ft in FEATURES: add(name, unit, ft, t[(t['variant'] == variant) & (t['held_out_unit'] == unit) & (t['feature'] == ft)])
    held = pd.DataFrame(rows)
    held['note'] = 'agreement with this run\'s own training-derived parts; not a shared-label benchmark'
    held.to_csv(out('held_out_agreement_comparison.csv'), index=False)

    # sheet folds, full against matched: where the training cut and reference side changed
    a1 = read(wf, 'sheet_held_out_folds.csv'); a1 = a1[a1['vectors'] == 'shape'].assign(feature=lambda d: d['letters'].map({'raw': 'shape_raw', 'stroke_normalized': 'shape_stroke_normalized'}))
    a2 = read(wm, 'held_out_folds.csv'); a2 = a2[a2['held_out_unit'] == 'sheet']
    k = ['held_out_block', 'feature']; cc = ['left_training_position', 'right_training_position', 'reference_side']
    sf = a1[k + ['held_out_columns'] + cc].merge(a2[k + cc], on=k, suffixes=('_full', '_matched'))
    sf['reference_side_changed'] = sf['reference_side_full'].fillna('ambiguous') != sf['reference_side_matched'].fillna('ambiguous')
    sf.to_csv(out('sheet_fold_changes_full_vs_matched.csv'), index=False)

    # ---- alignment evidence (numbers; the visual check is recorded separately by hand)
    rows = []
    for w_name in ('wikimedia_full',):
        for lag in (-2, -1, 0, 1, 2):
            x = cols[w_name]['n_lines']; y = cols['zenodo_cleaned']['n_lines'].copy(); y.index = y.index + lag
            p = pairwise(x, y)
            rows.append(dict(check='lines per column, Wikimedia against Zenodo cleaned', zenodo_numbering_shift=lag, n_columns=p['n_columns'], pearson=p['pearson']))
    for c in range(25, 31):                                            # per-line component counts, same column against neighbours
        wl = src['wikimedia_full']; zl = src['zenodo_cleaned']
        x = wl[wl['column'] == c]['n_components'].values
        for other in (c - 1, c, c + 1):
            y = zl[zl['column'] == other]['n_components'].values
            best = max((pearsonr(x[max(0, s):max(0, s) + n], y[max(0, -s):max(0, -s) + n])[0], s) for s in (-2, -1, 0, 1, 2)
                       for n in [min(len(x) - max(0, s), len(y) - max(0, -s))])
            rows.append(dict(check='components per line, best of line shifts -2..2', wikimedia_column=c, zenodo_column=other, wikimedia_lines=len(x), zenodo_lines=len(y),
                             pearson=best[0], line_shift_at_best=best[1]))
    pd.DataFrame(rows).to_csv(out('alignment_numeric_checks.csv'), index=False)

    # ---- corrections relative to the first comparison
    rows = []
    v1 = pd.read_csv(os.path.join(a.comparison_v1, 'per_column_agreement.csv')); CONSUMED['comparison_v1/per_column_agreement.csv'] = sha(os.path.join(a.comparison_v1, 'per_column_agreement.csv'))
    rename = {'wikimedia': 'wikimedia_full', 'binet_cleaned': 'zenodo_cleaned', 'binet_direct': 'zenodo_direct'}
    for x in v1.itertuples():
        new = agreement[(agreement['source_a'] == rename[x.source_a]) & (agreement['source_b'] == rename[x.source_b]) & (agreement['measure'] == x.measure) & (agreement['subset'] == 'all shared columns')].iloc[0]
        for stat in ('pearson', 'spearman'):
            rows.append(dict(item=f'{x.source_a} vs {x.source_b}, {x.measure}, {stat}', old_value=getattr(x, stat), new_value=new[stat],
                             changed=bool(abs(getattr(x, stat) - new[stat]) > 1e-12), reason='recomputed without imputation; no value was missing, so nothing was imputed in the first comparison'))
    for item, old, new, reason in (
            ('missing values imputed in the first comparison', 'possible in code (fillna(0), mean imputation, tiny weights)', f'{any_missing} nonfinite values or invalid weights found in all line tables', 'audit in missing_value_audit.csv'),
            ('statement: cross-source bootstrap intervals do not overlap', 'asserted', 'withdrawn', 'line numbers are source-specific and unregistered; physical overlap is unassessed'),
            ('statement: the numbering matches', 'asserted', 'the available checks support consistent numbering', 'global line-count check plus a visual check of named columns, not all 52'),
            ('direct variant', 'tabulated alongside cleaned', 'descriptive appendix only', 'direct images contain neighbouring-column text; not an independent replication'),
            ('cut coordinates', 'single "after column:line" label; fractional position used in a table', 'left and right line, gap columns and source convention exported', 'explicit two-sided coordinates'),
            ('boundary curves', 'all boundaries with values in every source at once', 'adjacent physical boundaries admissible in each pair; IDs exported', 'pairwise selection')):
        rows.append(dict(item=item, old_value=old, new_value=new, changed=old != new, reason=reason))
    pd.DataFrame(rows).to_csv(out('comparison_corrections.csv'), index=False)

    json.dump(dict(command=f'python compare.py --wikimedia-full {a.wikimedia_full} --wikimedia-matched {a.wikimedia_matched} --zenodo {a.zenodo} --comparison-v1 {a.comparison_v1}',
                   files_consumed_sha256=CONSUMED, zenodo_freeze_manifest_sha256=sha(os.path.join(a.zenodo, 'freeze_manifest.json')),
                   matched_freeze_manifest_sha256=sha(os.path.join(a.wikimedia_matched, 'freeze_manifest.json')), nonfinite_or_invalid_inputs_found=any_missing),
              open(out('comparison_metadata.json'), 'w'), indent=1)
    return dict(cols=cols, agreement=agreement, cuts=cuts, boundaries=boundaries, boundary_agreement=boundary_agreement, held=held, sheet_folds=sf, wide=wide, any_missing=any_missing)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for name in ('--wikimedia-full', '--wikimedia-matched', '--zenodo', '--comparison-v1'):
        p.add_argument(name, required=True)
    r = main(p.parse_args())
    pd.set_option('display.width', 260); pd.set_option('display.max_columns', 40); pd.set_option('display.max_colwidth', 70)
    print('nonfinite or invalid inputs:', r['any_missing'])
    print(r['cuts'][['source', 'feature', 'left_column', 'left_line', 'right_column', 'right_line', 'gap_columns', 'F_like_max', 'bootstrap_95_components_within_lines', 'bootstrap_modal_column', 'share_in_modal_column', 'exceedances_columns', 'exceedances_sheets']].round(2).to_string())
    ag = r['agreement']; print(ag[ag['group'] == 'main'][['source_a', 'source_b', 'measure', 'subset', 'n_columns', 'pearson', 'spearman', 'same_sign_columns', 'columns_with_different_sign']].round(3).to_string())
    print(r['boundary_agreement'][['group', 'source_a', 'source_b', 'feature', 'n_boundaries', 'pearson_relative_curves', 'best_boundary_a', 'best_boundary_b']].round(3).to_string())
    h = r['held']; print(h[h['snippet_lines'].isin([1, 5, 10])].pivot_table(index=['held_out_unit', 'feature', 'snippet_lines'], columns='source', values='agreement').round(3).to_string())
    print(r['wide'].loc[24:31, [c for c in r['wide'].columns if 'score_' in c and 'direct' not in c]].round(2).T.to_string())
    b = r['boundaries']; print(b[b['left_column'].between(24, 30)][['feature', 'boundary'] + [c for c in b.columns if 'relative' in c and 'direct' not in c]].round(2).to_string())
    s = r['sheet_folds']; print(s[s['reference_side_changed'] | (s['left_training_position_full'] != s['left_training_position_matched'])].to_string())
