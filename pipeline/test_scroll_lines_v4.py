"""
Focused checks for the statistical logic changed in scroll_lines_v4.py (instructions, sections 2, 3 and 5).
Run with:  python test_scroll_lines_v4.py
The data-dependent checks use the cached letters of the v4 run and are skipped if that cache is missing.
"""
import os

import numpy as np
import pandas as pd

import scroll_lines as base
import scroll_lines_v4 as v4


def test_reference_side_rule():
    # training cut between lines 99 and 131: the removed block 100-130 is bracketed
    assert v4.reference_side(100, 130, 99, 131) == (None, 'training cut brackets the held-out block')
    # cut clearly after the block, and clearly before it
    assert v4.reference_side(100, 130, 400, 401)[0] == 'A'
    assert v4.reference_side(100, 130, 40, 41)[0] == 'B'
    # block adjacent to the cut on one side only is still uniquely placed
    assert v4.reference_side(100, 130, 131, 132)[0] == 'A'
    assert v4.reference_side(100, 130, 98, 99)[0] == 'B'
    # a block that the cut would split is not assignable
    assert v4.reference_side(100, 130, 110, 111)[0] is None


def synthetic(n_columns=24, lines_per_column=6, letters_per_line=20, shift_after=None, seed=0):
    """Synthetic scroll: Gaussian letter features, optionally shifted after a given column."""
    rng = np.random.default_rng(seed)
    rows = [(c, l) for c in range(1, n_columns + 1) for l in range(lines_per_column)]
    table = pd.DataFrame(rows, columns=['column', 'line'])
    line_index = np.repeat(np.arange(len(table)), letters_per_line)
    column = table['column'].values[line_index]
    # four well-separated letter types; the second part differs by a small shift inside every type
    centres = rng.normal(0, 10, size=(4, 16))
    hog = (centres[rng.integers(0, 4, len(line_index))] + rng.normal(size=(len(line_index), 16))).astype(np.float32)
    if shift_after is not None:
        hog[column > shift_after] += 0.6
    width = rng.normal(5, 0.5, len(line_index)) + (0.5 * (column > shift_after) if shift_after else 0)
    data = dict(ids=np.arange(len(line_index)), hog_raw=hog, hog_normalized=hog.copy(), width=width,
                line_index=line_index, column=column)
    return data, table


def test_synthetic_folds_get_the_right_side_or_ambiguity():
    data, table = synthetic(shift_after=12)
    result = v4.held_out_analysis(data, table, np.arange(1, 25), 'column', features=('shape_raw',))
    side = result['folds'].set_index('held_out_block')['reference_side']
    assert (side[[f'column {c}' for c in range(1, 11)]] == 'A').all()
    assert (side[[f'column {c}' for c in range(15, 25)]] == 'B').all()
    # every evaluated plus ambiguous window is a candidate window
    acc = result['accuracy']
    assert (acc['n_evaluated'] + acc['n_ambiguous'] == acc['n_candidate_snippets']).all()
    # no held-out component entered any fit
    assert result['audit']['n_held_out_components_used'].sum() == 0
    # a fold whose training cut brackets the removed block is ambiguous, with counts and predictions kept
    data, table = synthetic(n_columns=25, shift_after=13)
    data['hog_raw'][data['column'] == 13] += 0.3           # column 13 sits between the two parts
    result = v4.held_out_analysis(data, table, np.arange(1, 26), 'column', features=('shape_raw',))
    fold = result['folds'].set_index('held_out_block').loc['column 13']
    assert fold['left_training_line'] < fold['held_out_first_line'] and fold['held_out_last_line'] < fold['right_training_line']
    assert pd.isna(fold['reference_side']) and 'brackets' in fold['ambiguity_reason']
    rows = result['by_column'][result['by_column']['column'] == 13]
    assert rows['accuracy'].isna().all() and rows['share_predicted_side_B'][~rows['too_short']].notna().all()
    assert rows['too_short'].any()                         # ten-line windows do not fit a six-line column
    assert (rows['n_evaluated'] == 0).all() and (rows['n_candidate_snippets'] > 0).any()


def test_held_out_values_cannot_change_training_cut_or_side():
    data, table = synthetic(shift_after=12, seed=1)
    held = data['column'] == 18
    block_lines = np.where(table['column'].values == 18)[0]
    first, models_first = v4.score_held_out(data, table, held, block_lines, features=('shape_raw', 'stroke_width'))
    changed = {k: (v.copy() if isinstance(v, np.ndarray) else v) for k, v in data.items()}
    changed['hog_raw'][held] = np.random.default_rng(5).normal(3, 2, changed['hog_raw'][held].shape)
    changed['hog_normalized'][held] += 7
    changed['width'][held] *= 3
    second, models_second = v4.score_held_out(changed, table, held, block_lines, features=('shape_raw', 'stroke_width'))
    for name in first:
        for key in ('left_training_line', 'right_training_line'):
            assert first[name]['fit'][key] == second[name]['fit'][key]
        assert first[name]['side'] == second[name]['side'] and first[name]['reason'] == second[name]['reason']
        assert np.allclose(first[name]['fit']['mean_a'], second[name]['fit']['mean_a'])
    # the fitted representation is identical; only the predictions may differ
    assert np.array_equal(models_first['raw']['kmeans'].cluster_centers_, models_second['raw']['kmeans'].cluster_centers_)
    assert np.allclose(models_first['raw']['pca'].components_, models_second['raw']['pca'].components_)
    assert not np.allclose(first['shape_raw']['scores'], second['shape_raw']['scores'])


def test_json_has_no_nan():
    out = v4.to_json(dict(a=np.nan, b=[1.0, float('inf')], c=np.float32(2.5), d=None))
    assert out == dict(a=None, b=[1.0, None], c=2.5, d=None)


def test_cache_signature_detects_changes(tmp='line_level_output_v4/cache/_signature_test'):
    crops = sorted(os.path.join(base.COLUMNS_DIR, f) for f in os.listdir(base.COLUMNS_DIR) if f.endswith('.png'))[:2] \
        if os.path.isdir(base.COLUMNS_DIR) else []
    if len(crops) < 2:
        print('  (skipped: no column crops)')
        return
    same = v4.cache_signature(crops, 12, 0.0)
    assert v4.signature_mismatch(same, v4.cache_signature(crops, 12, 0.0)) == []
    assert 'threshold_c' in v4.signature_mismatch(same, v4.cache_signature(crops, 9, 0.0))
    assert 'crops' in v4.signature_mismatch(same, v4.cache_signature(crops[::-1], 12, 0.0))
    assert v4.signature_mismatch(None, same) == ['no signature stored']
    original = dict(v4.EXTRACTION_SETTINGS['segmentation'])
    v4.EXTRACTION_SETTINGS['segmentation']['n_strips'] = 5
    try:
        assert 'settings' in v4.signature_mismatch(same, v4.cache_signature(crops, 12, 0.0))
    finally:
        v4.EXTRACTION_SETTINGS['segmentation'].update(original)
    # a changed source crop changes its hash
    os.makedirs(tmp, exist_ok=True)
    copy = os.path.join(tmp, os.path.basename(crops[0]))
    data = bytearray(open(crops[0], 'rb').read())
    data[-1] ^= 1
    open(copy, 'wb').write(data)
    assert 'crops' in v4.signature_mismatch(same, v4.cache_signature([copy, crops[1]], 12, 0.0))
    os.remove(copy)
    os.rmdir(tmp)
    # an unchanged configuration reuses its cache; a different one does not
    cache = 'line_level_output_v4/cache/_test_two_columns.npz'
    log = []
    v4.load_letters(crops, cache, log)
    v4.load_letters(crops, cache, log)
    v4.load_letters(crops, cache, log, threshold_c=11)
    assert [e['cache_hit'] for e in log] == [False, True, False] and 'threshold_c' in log[2]['reason']
    os.remove(cache)


if __name__ == '__main__':
    for name, test in sorted(globals().items()):
        if name.startswith('test_'):
            test()
            print('passed', name)
