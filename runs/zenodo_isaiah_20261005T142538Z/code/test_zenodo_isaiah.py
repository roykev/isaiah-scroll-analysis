"""
Checks for zenodo_isaiah.py on synthetic binary pages only (no real image is read here).
Run with:  python test_zenodo_isaiah.py
Covers: binary polarity and decoding, ordering with gaps, duplicate handling, train-only fitting,
ambiguity handling, coverage reconciliation, Holm adjustment and p-value reconstruction.
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile

import cv2
import numpy as np
import pandas as pd

import scroll_lines_v4 as v4
import zenodo_isaiah as z

HERE = os.path.dirname(os.path.abspath(__file__))
CONFIG = os.path.join(os.path.dirname(HERE), 'config.json')


def write_p4(path, ink):
    """Writes a boolean ink mask as NetPBM P4 (bit 1 = black)."""
    height, width = ink.shape
    with open(path, 'wb') as f:
        f.write(f'P4\n{width} {height}\n'.encode())
        f.write(np.packbits(ink, axis=1).tobytes())


def glyph(rng, kind, size, thick):
    """A small stroke figure; `kind` selects the shape, `thick` the stroke width in pixels."""
    canvas = np.zeros((size, size), np.uint8)
    a, b = size // 6, size - size // 6
    shapes = {0: [((a, a), (b, a)), ((b, a), (b, b))], 1: [((a, a), (a, b)), ((a, b), (b, b)), ((b, b), (b, a))],
              2: [((a, a), (b, b)), ((b, a), (a, b))], 3: [((a, a), (b, a)), ((a, a), (a, b)), ((a, b), (b, b)), ((b, a), (b, b))],
              4: [((a, b), (size // 2, a)), ((size // 2, a), (b, b))], 5: [((a, a), (b, a)), ((size // 2, a), (size // 2, b))]}
    for p, q in shapes[kind]:
        jitter = rng.integers(-2, 3, 4)
        cv2.line(canvas, (p[0] + jitter[0], p[1] + jitter[1]), (q[0] + jitter[2], q[1] + jitter[3]), 1, thick)
    return canvas.astype(bool)


def synthetic_page(rng, n_lines=14, n_letters=22, pitch=90, size=44, thick=6, slant=0.0):
    height, width = pitch * (n_lines + 2), 60 + n_letters * 62
    ink = np.zeros((height, width), bool)
    for line in range(n_lines):
        for j in range(n_letters):
            x = 30 + j * 62 + rng.integers(-3, 4)
            y = pitch * (line + 1) - size // 2 + int(slant * x) + rng.integers(-2, 3)
            ink[y:y + size, x:x + size] |= glyph(rng, int(rng.integers(0, 6)), size, thick)
    return ink


def build_dataset(folder, columns, thick_after, seed=0, duplicate=None):
    rng = np.random.default_rng(seed)
    pages = {}
    for c in columns:
        pages[c] = synthetic_page(rng, thick=6 if c <= thick_after else 9)
        for suffix in ('', '_cleaned'):
            write_p4(os.path.join(folder, f'1QIsaa_col{c:02d}{suffix}.pbm'), pages[c])
    if duplicate:
        source, target = duplicate
        for suffix in ('', '_cleaned'):
            write_p4(os.path.join(folder, f'1QIsaa_col{target:02d}{suffix}.pbm'), pages[source])
    open(os.path.join(folder, '._1QIsaa_col01.pbm'), 'wb').write(b'junk')
    return pages


def test_decoding_and_polarity():
    with tempfile.TemporaryDirectory() as folder:
        ink = synthetic_page(np.random.default_rng(1), n_lines=3, n_letters=5)
        path = os.path.join(folder, 'page.pbm')
        write_p4(path, ink)
        assert np.array_equal(z.decode_p4(path), ink)          # own decoder recovers the written mask
        assert np.array_equal(z.read_ink(path), ink)           # OpenCV path: black pixels are ink, not background
        assert z.read_ink(path).mean() < 0.5
        # an inverted file is caught by the polarity rule
        write_p4(path, ~ink)
        assert z.read_ink(path).mean() > 0.5


def test_line_pitch_and_scale():
    ink = synthetic_page(np.random.default_rng(2), pitch=90)
    assert abs(z.column_line_pitch(ink) - 90) <= 2
    ink = synthetic_page(np.random.default_rng(2), pitch=60, size=30, thick=4)
    assert abs(z.column_line_pitch(ink) - 60) <= 2


def test_inventory_gaps_and_duplicates():
    with tempfile.TemporaryDirectory() as folder:
        build_dataset(folder, [1, 2, 3, 5, 6], thick_after=3, duplicate=(2, 7))
        config = json.load(open(CONFIG))
        manifest = z.inventory(folder, config, 'synthetic')
        cleaned = manifest[manifest['variant'] == 'binet_cleaned'].set_index('physical_column')
        assert list(cleaned.index) == [1, 2, 3, 5, 6, 7]                       # physical order, gap at 4 kept
        assert not cleaned.loc[7, 'eligible'] and 'col02' in cleaned.loc[7, 'reason']   # the copy is not a second observation
        assert cleaned.loc[2, 'eligible']
        assert cleaned['decoders_agree'].all() and cleaned['polarity_ok'].all()
        junk = manifest[manifest['file'].str.startswith('._')]
        assert len(junk) == 1 and not junk['eligible'].any()


def test_end_to_end_on_synthetic_pages():
    """Full pipeline in a separate process on synthetic pages with a gap and a duplicate."""
    folder = tempfile.mkdtemp()
    try:
        images, out = os.path.join(folder, 'images'), os.path.join(folder, 'results')
        os.makedirs(images)
        columns = [c for c in range(1, 27) if c not in (9, 20)]
        build_dataset(images, columns, thick_after=13, duplicate=(5, 27))
        command = [sys.executable, os.path.join(HERE, 'zenodo_isaiah.py'), '--images-dir', images, '--config', CONFIG,
                   '--output-dir', out, '--overlay-dir', os.path.join(folder, 'overlays'), '--run-id', 'synthetic', '--fast']
        done = subprocess.run(command, capture_output=True, text=True)
        assert done.returncode == 0, done.stdout[-3000:] + done.stderr[-3000:]
        read = lambda name: pd.read_csv(os.path.join(out, name))

        qc = read('segmentation_qc.csv')
        assert (qc['n_lines'] == 14).all(), qc['n_lines'].tolist()               # every synthetic page has 14 lines
        assert sorted(qc[qc['variant'] == 'binet_cleaned']['physical_column']) == columns   # duplicate 27 left out, gaps kept
        assert (qc['n_letter_sized'] - qc['outside_text_lines_only'] - qc['touching_border_only'] - qc['both'] == qc['retained']).all()

        # ordering with gaps: cuts are bracketed by physical lines and flag the missing columns they bridge
        curves = read('cut_curves.csv')
        one = curves[(curves['variant'] == 'binet_cleaned') & (curves['feature'] == 'stroke_width')]
        assert (one['left_column'] <= one['right_column']).all() and one['cut_index'].is_monotonic_increasing
        bridging = one[one['bridges_missing_columns']]
        assert sorted(zip(bridging['left_column'], bridging['right_column'])) == [(8, 10), (19, 21)]
        summary = read('cut_summary.csv')
        width_cut = summary[(summary['feature'] == 'stroke_width') & (summary['unit_lines'] == 1)]
        assert (width_cut['left_column'] == 13).all() and (width_cut['right_column'] == 14).all()   # the planted change

        # p-values reconstruct from the saved null maxima; Holm is monotone and not below raw
        tests, null = read('permutation_tests.csv'), read('permutation_null.csv')
        for t in tests.itertuples():
            values = null[(null['variant'] == t.variant) & (null['feature'] == t.feature) & (null['blocks'] == t.blocks)]['max_F_like']
            exceed = int((values >= t.observed_F_like_max).sum())
            assert exceed == t.n_exceedances and np.isclose(t.p_raw, (exceed + 1) / (len(values) + 1))
        assert len(tests) == 12 and (tests['p_holm'] >= tests['p_raw'] - 1e-12).all() and (tests['p_holm'] <= 1).all()

        # coverage reconciliation and ambiguity handling
        for name in ('held_out_snippet_metrics.csv', 'held_out_snippet_metrics_by_column.csv'):
            m = read(name)
            ambiguous = m['n_ambiguous'] if 'n_ambiguous' in m else np.where(m['ambiguous'], m['n_candidate_snippets'], 0)
            assert (m['n_correct'] <= m['n_evaluated']).all() and (m['n_evaluated'] + ambiguous == m['n_candidate_snippets']).all()
            assert m.loc[m['n_evaluated'] == 0, 'agreement'].isna().all()
        folds = read('held_out_folds.csv')
        bracketed = folds[folds['reference_side'].isna()]
        assert ((bracketed['left_training_line'] < bracketed['held_out_first_line']) &
                (bracketed['held_out_last_line'] < bracketed['right_training_line'])).all()
        placed = folds[folds['reference_side'].notna()]
        assert ((placed['reference_side'] == 'A') == (placed['held_out_last_line'] < placed['left_training_line'])).all()

        # train-only fitting: no held-out component in any fitted quantity; folds identified by physical columns
        audit = read('held_out_audit.csv')
        assert audit['n_held_out_components_used'].sum() == 0 and audit['training_component_ids_sha256'].str.len().eq(64).all()
        sheets = read('sheet_map_used.csv')
        assert not sheets[sheets['variant'] == 'binet_cleaned'].set_index('sheet').loc[3, 'complete']    # column 9 missing

        meta = json.load(open(os.path.join(out, 'run_metadata.json')))
        assert meta['feature_caches'] == 'disabled' and 'NaN' not in open(os.path.join(out, 'run_metadata.json')).read()
        for figure in ('cut_curves', 'held_out_trajectories', 'bootstrap_distributions', 'snippet_agreement'):
            assert os.path.getsize(os.path.join(out, 'plots', figure + '.png')) > 10000
    finally:
        shutil.rmtree(folder)


def test_holm():
    assert np.allclose(z.holm([0.01, 0.04, 0.03]), [0.03, 0.06, 0.06])
    assert np.allclose(z.holm([0.5, 0.0001]), [0.5, 0.0002])


def test_reference_side_never_uses_other_information():
    assert v4.reference_side(100, 130, 99, 131)[0] is None
    assert v4.reference_side(100, 130, 400, 401)[0] == 'A' and v4.reference_side(100, 130, 40, 41)[0] == 'B'


if __name__ == '__main__':
    for name, test in sorted(globals().items()):
        if name.startswith('test_'):
            test()
            print('passed', name)
