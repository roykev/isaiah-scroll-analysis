"""Tests for the corrected comparison helpers. Run with: python test_compare.py"""
import json, numpy as np, pandas as pd
import compare as c

def test_missing_scores_are_not_imputed():
    r = c.weighted_column_mean([1.0, np.nan, 3.0], [10, 1000, 10])
    assert r['mean'] == 2.0 and r['lines_included'] == 2 and r['lines_excluded'] == 1 and r['weight_excluded'] == 1000

def test_invalid_weights_are_excluded_not_given_tiny_weight():
    r = c.weighted_column_mean([5.0, 1.0, 9.0, 2.0], [0, 4, np.nan, -3])
    assert r['mean'] == 1.0 and r['lines_included'] == 1 and r['lines_excluded'] == 3

def test_all_missing_column_is_na():
    assert np.isnan(c.weighted_column_mean([np.nan, np.nan], [3, 4])['mean'])
    t, audit = c.per_column(pd.DataFrame(dict(column=[7, 7, 8], line=[1, 2, 1], n_components=[5, 5, 5], stroke_width_rel=[np.nan, np.nan, 4.0],
                                              score_stroke_width=[1.0, 2, 3], score_shape_raw=[1.0, 2, 3], score_shape_stroke_normalized=[1.0, 2, 3])))
    assert np.isnan(t.loc[7, 'stroke_width_rel']) and t.loc[8, 'stroke_width_rel'] == 4.0
    assert audit[(audit['column'] == 7) & (audit['measure'] == 'stroke_width_rel')]['nonfinite_values'].iloc[0] == 2

def test_pairwise_complete_correlation_reports_ids():
    x = pd.Series({1: 1.0, 2: 2.0, 3: np.nan, 4: 4.0, 5: 5.0}); y = pd.Series({1: 2.0, 2: 4.1, 3: 6.0, 4: 8.0, 6: 1.0})
    r = c.pairwise(x, y)
    assert r['n_columns'] == 3 and json.loads(r['column_ids']) == [1, 2, 4] and r['pearson'] > 0.99
    assert np.isnan(c.pairwise(x.iloc[:2], y.iloc[:2])['pearson'])            # too few pairs gives NA, not a number

def test_cut_indexing_and_physical_gaps():
    lines = pd.DataFrame(dict(column=[14, 14, 15, 15, 17, 17], line=[1, 2, 1, 2, 1, 2]))
    assert c.cut_sides(lines, 0) == dict(left_column=14, left_line=1, right_column=14, right_line=2, gap_columns='[]')
    assert c.cut_sides(lines, 1)['gap_columns'] == '[]' and c.cut_sides(lines, 1)['right_column'] == 15
    s = c.cut_sides(lines, 3)                                                  # between column 15 and column 17: column 16 is missing
    assert (s['left_column'], s['right_column'], s['gap_columns']) == (15, 17, '[16]')

def test_outputs_reconcile():
    wide = pd.read_csv('per_column_side_by_side.csv', index_col=0)
    assert wide.loc[[16, 46], 'wikimedia_matched__n_lines'].isna().all() and wide.loc[[16, 46], 'zenodo_cleaned__n_lines'].isna().all()
    assert wide.loc[[16, 46], 'wikimedia_full__n_lines'].notna().all()
    assert wide['wikimedia_matched__n_components'].sum() == 45657 and wide['wikimedia_full__n_components'].sum() == 47405
    keep = wide.index.difference([16, 46])
    assert (wide.loc[keep, 'wikimedia_full__n_components'] == wide.loc[keep, 'wikimedia_matched__n_components']).all()   # same measurements
    b = pd.read_csv('column_boundary_curves.csv')
    for col in ('wikimedia_matched_F_like', 'zenodo_cleaned_F_like'):          # no boundary value across a missing column
        assert b[b['left_column'].isin([15, 16, 45, 46])][col].isna().all()
    a = pd.read_csv('per_column_agreement.csv'); m = a[(a['group'] == 'main') & (a['subset'] == 'all shared columns')]
    assert (m['n_columns'] == 52).all() and 16 not in json.loads(m['column_ids'].iloc[0])
    assert pd.read_csv('missing_value_audit.csv')[['nonfinite_values', 'nonpositive_or_nonfinite_weights', 'lines_excluded']].sum().sum() == 0
    k = pd.read_csv('comparison_corrections.csv'); assert not k[k['item'].str.contains('pearson|spearman')]['changed'].astype(str).eq('True').any()

if __name__ == '__main__':
    for n, t in sorted(globals().items()):
        if n.startswith('test_'): t(); print('passed', n)
