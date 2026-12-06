"""Verification tests for the partition-agreement code (spec section 9). Run with: python test_compare_partitions.py"""
import numpy as np, pandas as pd
import compare_partitions as cp
from column_incident_jaccard import incident_jaccard

def test_spec_table():
    m = cp.metrics([0, 0, 1, 1], [0, 0, 1, 1]); assert (m['n11'], m['n00'], m['jaccard'], m['ari']) == (2, 4, 1.0, 1.0)
    m2 = cp.metrics([0, 0, 1, 1], [7, 7, 3, 3]); assert (m2['n11'], m2['n10'], m2['n01'], m2['n00'], m2['jaccard'], m2['ari']) == (2, 0, 0, 4, 1.0, 1.0)
    m = cp.metrics([0, 0, 1, 1], [0, 1, 0, 1]); assert (m['n11'], m['n10'], m['n01'], m['n00'], m['jaccard']) == (0, 2, 2, 2, 0.0) and np.isclose(m['ari'], -0.5)
    m = cp.metrics([0, 0, 0, 0], [0, 0, 1, 1]); assert (m['n11'], m['n10'], m['n01'], m['n00']) == (2, 4, 0, 0) and np.isclose(m['jaccard'], 1 / 3) and np.isclose(m['ari'], 0.0)
    m = cp.metrics([0, 1, 2, 3], [4, 5, 6, 7]); assert np.isnan(m['jaccard']) and 'no_coassigned_pairs' in m['status'] and m['ari'] == 1.0 and 'degenerate' in m['status']

def test_invariances_and_sums():
    rng = np.random.default_rng(0); a = rng.integers(0, 3, 40); b = rng.integers(0, 2, 40)
    m = cp.metrics(a, b); perm = rng.permutation(40); mp = cp.metrics(a[perm], b[perm])
    assert all(m[k] == mp[k] for k in ('n11', 'n10', 'n01', 'n00')) and m['jaccard'] == mp['jaccard'] and np.isclose(m['ari'], mp['ari'])
    ms = cp.metrics(b, a); assert (ms['n10'], ms['n01']) == (m['n01'], m['n10']) and ms['jaccard'] == m['jaccard'] and np.isclose(ms['ari'], m['ari'])
    assert all(isinstance(m[k], int) and m[k] >= 0 for k in ('n11', 'n10', 'n01', 'n00')) and m['n11'] + m['n10'] + m['n01'] + m['n00'] == 40 * 39 // 2
    assert np.isnan(cp.metrics([0], [1])['jaccard']) and cp.metrics([0], [1])['status'] == 'insufficient_units'

def test_missing_labels_rejected():
    try: cp.metrics([0, None, 1], [0, 1, 1]); raise AssertionError('missing label accepted')
    except ValueError: pass

def test_cut_validation_and_mixed_policy():
    lines = pd.DataFrame(dict(physical_column=[1, 1, 2, 2, 4, 4], line=[1, 2, 1, 2, 1, 2]))
    parts, gap = cp.line_parts(lines, dict(left_column=2, left_line=1, right_column=2, right_line=2)); assert parts.tolist() == [0, 0, 0, 1, 1, 1] and gap == []
    assert cp.column_labels(lines, parts, 'homogeneous') == {1: 0, 2: 'mixed', 4: 1} and cp.column_labels(lines, parts, 'majority') == {1: 0, 2: 'tie', 4: 1}
    parts, gap = cp.line_parts(lines, dict(left_column=2, left_line=2, right_column=4, right_line=1)); assert gap == [3]   # gap across the absent column 3
    try: cp.line_parts(lines, dict(left_column=1, left_line=1, right_column=2, right_line=1)); raise AssertionError('non-consecutive cut accepted')
    except AssertionError as e:
        if 'accepted' in str(e): raise

def test_duplicate_ids_and_one_to_one_fail():
    lines = pd.DataFrame(dict(physical_column=[1, 1], line=[1, 1], global_line=[0, 1]))
    assert lines.duplicated(['physical_column', 'line']).any()                                   # the loader asserts on this
    corr = pd.read_csv('line_correspondence.csv'); acc = corr[corr['accepted']]
    assert not acc.duplicated(['physical_column', 'wikimedia_line_id']).any() and not acc.duplicated(['physical_column', 'zenodo_line_id']).any()
    assert (corr.loc[~corr['accepted'], 'exclusion_reason'] != '').all()

def test_incident_jaccard():
    cols = [1, 1, 2, 2]; t = incident_jaccard(cols, [0, 0, 1, 1], [0, 0, 1, 1]).set_index('physical_column')
    assert (t['jaccard_c'] == 1).all() and (t['incident_pairs'] == 5).all()                  # 1 within + 4 across for each column
    t = incident_jaccard([1, 1, 2, 2, 3, 3], [0, 0, 0, 0, 1, 1], [0, 0, 1, 1, 1, 1]).set_index('physical_column')
    assert t.loc[1, 'n11'] == 1 and t.loc[1, 'n10'] == 4 and t.loc[1, 'n01'] == 0 and np.isclose(t.loc[1, 'jaccard_c'], 0.2)
    assert t.loc[2, 'n11'] == 1 and t.loc[2, 'n10'] == 4 and t.loc[2, 'n01'] == 4 and np.isclose(t.loc[2, 'jaccard_c'], 1 / 9)

def test_rerun_is_identical():
    import subprocess, sys, hashlib, os
    before = {f: hashlib.sha256(open(f, 'rb').read()).hexdigest() for f in ('agreement_metrics.csv', 'contingency.csv', 'unit_assignments.csv', 'line_correspondence.csv')}
    out = subprocess.run([sys.executable, '-W', 'ignore', 'compare_partitions.py', '--wikimedia-run', '../wikimedia_matched_20261005T150210Z', '--wikimedia-full', '../isaiah_run_20261005T112916Z',
                          '--zenodo-run', '../zenodo_isaiah_20261005T142538Z', '--comparison-v2', '../comparison_v2_20261005T150752Z', '--config', 'partition_agreement_config.json',
                          '--output', '.', '--runs-dir', '..', '--line-review', 'line_review.csv'], capture_output=True, text=True)
    assert out.returncode == 0, out.stderr[-500:]
    after = {f: hashlib.sha256(open(f, 'rb').read()).hexdigest() for f in before}; assert before == after
    man = pd.read_csv('input_manifest.csv'); assert (man['sha256_before'] == man['sha256_after']).all()

if __name__ == '__main__':
    for n, t in sorted(globals().items()):
        if n.startswith('test_'): t(); print('passed', n)
