"""
Line-level unsupervised analysis of the Great Isaiah Scroll (1QIsa-a), revision v4.

Implements isaiah_code_change_instructions.md on top of the baseline in scroll_lines.py, which is imported
unchanged. What differs from the baseline:

  * held-out reference sides come only from the cut found on the training data; a held-out block that the
    training cut brackets is reported as ambiguous instead of being labelled from a full-data cut;
  * column cross-fitting refits the letter representation (k-means, PCA, frequency and width standardisation)
    without the held-out column;
  * the thickness simulation exports boundary statistics and maxima separately, with locations, sizes and counts;
  * caches carry a signature (inputs, settings, code, package versions) and are recomputed on a mismatch;
  * every export carries denominators, and a run-metadata file records provenance.

The full-data cut scan, its permutation tests and bootstrap, sensitivity, dropout and seam comparison are the
baseline computations, rerun in the same order with the same seed.
"""
import argparse
import hashlib
import inspect
import json
import os
import platform
import time

import cv2
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import scipy
import skimage
import sklearn

import scroll
import scroll_lines as base

PIPELINE_VERSION = "v4"
SEED = 0
WINDOW_SIZES = (1, 2, 3, 5, 10)

# Feature sets. "stroke_normalized" is the baseline's "thin": letters skeletonised and redrawn with a 3x3
# square kernel. That equalises stroke width approximately; it does not guarantee an identical width at
# every stroke orientation, so it is not called thickness-free.
FEATURES = ('stroke_width', 'shape_raw', 'shape_stroke_normalized', 'shape_plus_frequency_raw')

# Constants used inside the extraction, segmentation and descriptor code. They are part of the cache
# signature together with a hash of that code, so a change to either invalidates the cache.
EXTRACTION_SETTINGS = dict(
    parchment_mask=dict(blur_sigma=15, threshold=90, erode_kernel=41),
    binarisation=dict(method='adaptive gaussian', pre_blur=3, block_size=25),
    component_size=base.LETTER_SIZE,
    patch=dict(size=32, inner=24, interpolation='area'),
    segmentation=dict(n_strips=4, interlinear_fraction=0.35, min_letters_per_line=4, min_ink_fraction=0.12,
                      profile_smoothing_sigma=3),
    hog=dict(orientations=8, pixels_per_cell=8, cells_per_block=1),
    stroke_normalisation=dict(skeleton='skimage.morphology.skeletonize', redraw_kernel='3x3 square'),
)


# ==========================================
# Provenance and validated caches
# ==========================================
def sha256_file(path):
    digest = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            digest.update(chunk)
    return digest.hexdigest()


def package_versions():
    return dict(python=platform.python_version(), numpy=np.__version__, opencv=cv2.__version__,
                pandas=pd.__version__, scipy=scipy.__version__, scikit_image=skimage.__version__,
                scikit_learn=sklearn.__version__)


def extraction_code_hash():
    """Hash of the source of every function that turns a column crop into letters, lines and features."""
    functions = (base.extract_letters, base._row_profile, base.segment_lines, scroll.compute_hog_features,
                 scroll.thin_patches)
    return hashlib.sha256(''.join(inspect.getsource(f) for f in functions).encode()).hexdigest()


def cache_signature(column_paths, threshold_c, ink_spread):
    return dict(
        pipeline_version=PIPELINE_VERSION,
        crops=[[os.path.basename(p), sha256_file(p)] for p in column_paths],
        threshold_c=threshold_c, ink_spread=ink_spread, settings=json.loads(json.dumps(EXTRACTION_SETTINGS)),
        code=extraction_code_hash(), versions=package_versions(),
    )


def signature_mismatch(stored, current):
    """Names of the signature fields that differ (empty when the cache is valid)."""
    if stored is None:
        return ['no signature stored']
    plain = lambda o: json.loads(json.dumps(o))
    stored, current = plain(stored), plain(current)
    return [k for k in sorted(set(stored) | set(current)) if stored.get(k) != current.get(k)]


def load_letters(column_paths, cache_path, run_log, threshold_c=12, ink_spread=0.0, overlay_dir=None):
    """
    Letters, lines and per-letter features for a list of column crops (the baseline computation), behind a
    cache that is reused only when its signature matches the current inputs, settings, code and packages.
    """
    started = time.time()
    signature = cache_signature(column_paths, threshold_c, ink_spread)
    entry = dict(stage='letters', cache=os.path.basename(cache_path), threshold_c=threshold_c, ink_spread=ink_spread)
    if os.path.exists(cache_path):
        cached = np.load(cache_path, allow_pickle=True)
        stored = json.loads(str(cached['signature'])) if 'signature' in cached.files else None
        differing = signature_mismatch(stored, signature)
        if not differing:
            letters = pd.DataFrame({k: cached[k] for k in cached['meta_columns']})
            run_log.append(dict(entry, cache_hit=True, reason='signature matches', seconds=time.time() - started))
            return letters, cached['patches'], cached['hog_raw'], cached['hog_thin'], json.loads(str(cached['columns_info']))
        reason = 'signature differs in: ' + ', '.join(differing)
    else:
        reason = 'no cache file'

    letters, patches, hog_raw, hog_normalized, columns_info = base.load_scroll_letters(
        column_paths, None, threshold_c=threshold_c, ink_spread=ink_spread, overlay_dir=overlay_dir)
    temporary = cache_path + '.tmp.npz'
    np.savez_compressed(temporary, patches=patches, hog_raw=hog_raw, hog_thin=hog_normalized,
                        meta_columns=np.array(letters.columns), columns_info=json.dumps(columns_info),
                        signature=json.dumps(signature), **{k: letters[k].values for k in letters.columns})
    os.replace(temporary, cache_path)                      # atomic: a reader never sees a partial file
    run_log.append(dict(entry, cache_hit=False, reason=reason, seconds=time.time() - started))
    return letters, patches, hog_raw, hog_normalized, columns_info


def to_json(obj):
    """Plain Python with NaN and infinities turned into null, so the files are strict JSON."""
    if isinstance(obj, dict):
        return {str(k): to_json(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple, np.ndarray)):
        return [to_json(v) for v in obj]
    if isinstance(obj, np.generic):
        obj = obj.item()
    if isinstance(obj, float) and not np.isfinite(obj):
        return None
    return obj


def write_json(path, obj):
    with open(path, 'w') as f:
        json.dump(to_json(obj), f, indent=1, allow_nan=False)


# ==========================================
# Held-out reference sides (instructions, section 2)
# ==========================================
def reference_side(block_first, block_last, left_training_line, right_training_line):
    """
    Side of a held-out block, from its position relative to the cut found on the training data only.
    The training cut lies between two retained lines: the last line on side A and the first on side B.
    Returns (side, reason): side is 'A', 'B', or None when the block is not uniquely on one side.
    """
    if block_last < left_training_line:
        return 'A', ''
    if block_first > right_training_line:
        return 'B', ''
    if left_training_line < block_first and block_last < right_training_line:
        return None, 'training cut brackets the held-out block'
    return None, 'held-out block is not uniquely on one side of the training cut'


def fit_fold(vectors, line_index, table):
    """Cut and part centroids from training letters only. Lines without training letters form no unit."""
    units = base.make_units(*base.line_sums(vectors, line_index, len(table)), table)
    c = base.strongest_cut(units, base.margin_for(units))[0]
    mean_a = units['sums'][:c].sum(axis=0) / units['counts'][:c].sum()
    mean_b = units['sums'][c:].sum(axis=0) / units['counts'][c:].sum()
    return dict(left_training_line=int(units['last_line'][c - 1]), right_training_line=int(units['last_line'][c]),
                mean_a=mean_a, mean_b=mean_b, axis=mean_b - mean_a,
                n_training_lines=len(units['counts']), n_training_components=int(units['counts'].sum()))


def fold_vectors(data, train, seed=SEED, audit=None, fold=None):
    """
    Letter vectors of every feature set, with everything that is learned (letter types, PCA, type-frequency
    and width standardisation) fitted on the training letters only. `audit` receives one row per fitted
    quantity with the number of held-out component IDs that entered it.
    """
    ids = data['ids']
    held_ids = ids[~train]

    def record(stage, used_ids):
        if audit is not None:
            audit.append(dict(fold=fold, stage=stage, n_components_used=len(used_ids),
                              n_held_out_components_used=int(np.isin(used_ids, held_ids).sum())))

    raw_model = base.fit_letter_model(data['hog_raw'][train], seed=seed)
    record('letter types, PCA and type frequencies (raw shape)', ids[train])
    normalized_model = base.fit_letter_model(data['hog_normalized'][train], seed=seed)
    record('letter types, PCA and type frequencies (stroke-normalized shape)', ids[train])
    _, shape_raw, both_raw = base.apply_letter_model(data['hog_raw'], raw_model)
    _, shape_normalized, _ = base.apply_letter_model(data['hog_normalized'], normalized_model)
    width = data['width']
    record('stroke-width mean and standard deviation', ids[train])
    vectors = dict(
        stroke_width=((width - width[train].mean()) / width[train].std())[:, None],
        shape_raw=shape_raw, shape_stroke_normalized=shape_normalized, shape_plus_frequency_raw=both_raw)
    return vectors, dict(raw=raw_model, normalized=normalized_model)


def score_held_out(data, table, held, block_lines, features=FEATURES, seed=SEED, audit=None, fold=None):
    """
    One held-out fold: representation, cut and centroids from the training letters; then, for the held-out
    block, a reference side from the training cut alone and a score for each of its lines.
    About -1 is the training centroid of side A, +1 that of side B.
    """
    train = ~held
    vectors, models = fold_vectors(data, train, seed, audit, fold)
    line_index = data['line_index']
    block_first, block_last = int(block_lines.min()), int(block_lines.max())
    out = {}
    for name in features:
        fit = fit_fold(vectors[name][train], line_index[train], table)
        if audit is not None:
            audit.append(dict(fold=fold, stage=f'training cut and part centroids ({name})',
                              n_components_used=fit['n_training_components'],
                              n_held_out_components_used=int(np.isin(data['ids'][train], data['ids'][held]).sum())))
        side, reason = reference_side(block_first, block_last, fit['left_training_line'], fit['right_training_line'])
        sums, counts = base.line_sums(vectors[name][held], line_index[held], len(table))
        has_letters = counts[block_lines] > 0
        scores = np.full(len(block_lines), np.nan)
        z = sums[block_lines][has_letters] / counts[block_lines][has_letters, None]
        scores[has_letters] = 2 * ((z - (fit['mean_a'] + fit['mean_b']) / 2) @ fit['axis']) / (fit['axis'] @ fit['axis'])
        out[name] = dict(fit=fit, side=side, reason=reason, scores=scores, counts=counts[block_lines],
                         n_held_out_components=int(held.sum()), n_held_out_lines=int(has_letters.sum()))
    return out, models


def window_outcomes(scores, counts, size):
    """For every contiguous window of `size` lines: is the count-weighted mean score on side B?"""
    keep = counts > 0
    scores, counts = scores[keep], counts[keep]
    if len(scores) < size:
        return None
    weighted = np.convolve(scores * counts, np.ones(size), 'valid')
    return weighted > 0


def tally_windows(folds, sizes=WINDOW_SIZES):
    """
    Accuracy with denominators. `folds` is a list of dicts with: block, column, side (or None), scores, counts.
    Returns the overall table and the per-column table. Ambiguous blocks keep their predictions (share
    placed on side B) but do not enter accuracy.
    """
    overall, per_column = [], []
    for size in sizes:
        total = dict(n_correct=0, n_evaluated=0, n_ambiguous=0, n_candidate_snippets=0, n_columns_too_short=0)
        for fold in folds:
            predicted_b = window_outcomes(fold['scores'], fold['counts'], size)
            row = dict(block=fold['block'], column=fold['column'], window_lines=size,
                       reference_side=fold['side'], ambiguous=fold['side'] is None)
            if predicted_b is None:
                total['n_columns_too_short'] += 1
                per_column.append(dict(row, n_candidate_snippets=0, n_evaluated=0, n_correct=0,
                                       accuracy=np.nan, share_predicted_side_B=np.nan, too_short=True))
                continue
            n = len(predicted_b)
            total['n_candidate_snippets'] += n
            if fold['side'] is None:
                total['n_ambiguous'] += n
                per_column.append(dict(row, n_candidate_snippets=n, n_evaluated=0, n_correct=0, accuracy=np.nan,
                                       share_predicted_side_B=float(predicted_b.mean()), too_short=False))
            else:
                correct = int((predicted_b == (fold['side'] == 'B')).sum())
                total['n_evaluated'] += n
                total['n_correct'] += correct
                per_column.append(dict(row, n_candidate_snippets=n, n_evaluated=n, n_correct=correct,
                                       accuracy=correct / n, share_predicted_side_B=float(predicted_b.mean()),
                                       too_short=False))
        assert total['n_evaluated'] + total['n_ambiguous'] == total['n_candidate_snippets']
        total['accuracy'] = total['n_correct'] / total['n_evaluated'] if total['n_evaluated'] else np.nan
        total['coverage'] = (total['n_evaluated'] / total['n_candidate_snippets']
                             if total['n_candidate_snippets'] else np.nan)
        overall.append(dict(window_lines=size, **total))
    return pd.DataFrame(overall), pd.DataFrame(per_column)


def held_out_analysis(data, table, block_of_column, block_label, features=FEATURES, seed=SEED):
    """
    Leaves out one block of columns at a time (a column, or a sheet). Returns per-line scores, the fold
    table, the accuracy tables and the audit of what entered each fit.
    """
    columns = data['column']
    line_columns = table['column'].values
    n_lines = len(table)
    scores = {name: np.full(n_lines, np.nan) for name in features}
    fold_rows, window_folds, audit = [], {name: [] for name in features}, []
    for block in np.unique(block_of_column[np.unique(columns) - 1]):
        block_columns = np.where(block_of_column == block)[0] + 1
        held = np.isin(columns, block_columns)
        block_lines = np.where(np.isin(line_columns, block_columns))[0]
        fold_id = f'{block_label} {int(block)}'
        result, _ = score_held_out(data, table, held, block_lines, features, seed, audit, fold_id)
        for name in features:
            r = result[name]
            scores[name][block_lines] = r['scores']
            where = lambda i: f"column {int(table['column'][i])}, line {int(table['line'][i]) + 1}"
            fold_rows.append(dict(
                held_out_block=fold_id, held_out_columns=f'{block_columns[0]}-{block_columns[-1]}', feature=name,
                left_training_line=r['fit']['left_training_line'], right_training_line=r['fit']['right_training_line'],
                left_training_position=where(r['fit']['left_training_line']),
                right_training_position=where(r['fit']['right_training_line']),
                held_out_first_line=int(block_lines.min()), held_out_last_line=int(block_lines.max()),
                reference_side=r['side'], ambiguity_reason=r['reason'],
                n_training_components=r['fit']['n_training_components'], n_training_lines=r['fit']['n_training_lines'],
                n_held_out_components=r['n_held_out_components'], n_held_out_lines=r['n_held_out_lines']))
            for column in block_columns:
                rows = line_columns[block_lines] == column
                window_folds[name].append(dict(block=fold_id, column=int(column), side=r['side'],
                                               scores=r['scores'][rows], counts=r['counts'][rows]))
    accuracy, by_column = {}, {}
    for name in features:
        overall, per_column = tally_windows(window_folds[name])
        accuracy[name], by_column[name] = overall.assign(feature=name), per_column.assign(feature=name)
    return dict(scores=scores, folds=pd.DataFrame(fold_rows), accuracy=pd.concat(accuracy.values(), ignore_index=True),
                by_column=pd.concat(by_column.values(), ignore_index=True), audit=pd.DataFrame(audit))


# ==========================================
# Thickness simulation (instructions, section 4)
# ==========================================
SCAN_NAMES = {'stroke_width': 'stroke_width', 'shape_raw': 'shape_raw', 'shape_thin': 'shape_stroke_normalized'}


def scan_description(result, table_position=None):
    """Sizes and the location of the maximum of one stretch scan."""
    units = result['units']
    return dict(n_units=len(units['counts']), n_components=int(units['counts'].sum()),
                feature_dimensions=int(units['sums'].shape[1]),
                F_max=result['F'], F_max_location_column=result['after_column'], F_max_location_line=result['after_line'],
                p_columns_of_F_max=result['p_columns'], null_95_of_F_max=result['null_95'])


def lines_between(result, column_a, line_a, column_b):
    """Number of text lines between a cut after (column_a, line_a) and the boundary after column_b."""
    table = result['table']
    position = lambda mask: int(np.where(mask)[0][-1])
    here = position((table['column'].values < column_a) |
                    ((table['column'].values == column_a) & (table['line'].values <= line_a - 1)))
    boundary = position(table['column'].values <= column_b)
    return here - boundary


def population_counts(letters):
    used = (letters['line'] >= 0) & ~letters['touches_border'].astype(bool)
    return dict(n_extracted=len(letters), n_retained=int(used.sum()),
                n_lines=int(letters[letters['line'] >= 0].groupby('column')['line'].nunique().sum()))


def thickness_simulation(column_paths, letters, hog_raw, hog_normalized, cut_column, cut_position, target_ratio,
                         rng, n_perm, cache_dir, run_log):
    """
    The baseline simulation (same computations, same order of random draws), exported so that boundary
    statistics and maxima are separate, each maximum has its own location, and sizes and counts are stated.

    The perturbation re-extracts the letters of the modified columns and the scan refits the letter
    representation on the stretch, so it changes segmentation and eligibility as well as width. It is not an
    intervention on width alone. F-like values depend on stretch length, number of units and dimensionality,
    which are exported with every row.
    """
    all_columns = sorted(int(c) for c in letters['column'].unique())
    parts = {'first_part': [c for c in all_columns if c <= cut_column],
             'second_part': [c for c in all_columns if c > cut_column]}
    path_of = {int(os.path.basename(p).split('_')[1].split('.')[0]): p for p in column_paths}
    candidates = {'threshold': [dict(threshold_c=c) for c in (11, 10, 9, 8, 7, 6)],
                  'ink_spread': [dict(ink_spread=a) for a in (0.05, 0.1, 0.15, 0.2, 0.3, 0.4, 0.5)]}
    rows, calibration_rows = [], []

    for part_name, columns in parts.items():
        half = len(columns) // 2
        modified = columns[:half] if part_name == 'first_part' else columns[half:]
        boundary = modified[-1] if part_name == 'first_part' else modified[0] - 1
        calibration_columns = modified[:4]
        in_part = letters['column'].isin(columns).values
        part_letters = letters[in_part].reset_index(drop=True)
        before = base.scan_feature_sets(part_letters, hog_raw[in_part], hog_normalized[in_part], 3, n_perm, rng)
        original_calibration_width = letters['stroke_rel'][letters['column'].isin(calibration_columns)].mean()
        counts_before = population_counts(part_letters)

        for method, options in candidates.items():
            ratios = []
            for kwargs in options:
                widths = np.concatenate([scroll.thin_patches(base.extract_letters(path_of[c], **kwargs)[0])[1]
                                         for c in calibration_columns])
                ratios.append(widths.mean() / original_calibration_width)
                calibration_rows.append(dict(stretch=part_name, method=method, setting=json.dumps(kwargs),
                                             calibration_columns=json.dumps(calibration_columns),
                                             width_ratio_on_calibration_columns=ratios[-1], target_ratio=target_ratio))
            chosen = int(np.argmin(np.abs(np.array(ratios) - target_ratio)))
            kwargs = options[chosen]
            tag = '_'.join(f"{k}{v}" for k, v in kwargs.items())
            mod_letters, _, mod_raw, mod_normalized, _ = load_letters(
                [path_of[c] for c in modified], os.path.join(cache_dir, f"sim_{part_name}_{tag}.npz"), run_log, **kwargs)
            keep = in_part & ~letters['column'].isin(modified).values
            sim_letters = pd.concat([letters[keep], mod_letters], ignore_index=True)
            order = np.argsort(sim_letters['column'].values, kind='stable')
            sim_letters = sim_letters.iloc[order].reset_index(drop=True)
            sim_raw = np.concatenate([hog_raw[keep], mod_raw])[order]
            sim_normalized = np.concatenate([hog_normalized[keep], mod_normalized])[order]
            after = base.scan_feature_sets(sim_letters, sim_raw, sim_normalized, 3, n_perm, rng)

            original_modified = letters[letters['column'].isin(modified)]
            retained = lambda d: d[(d['line'] >= 0) & ~d['touches_border'].astype(bool)]
            counts_after = population_counts(sim_letters)
            for scan_name, name in SCAN_NAMES.items():
                b, a = before[scan_name], after[scan_name]
                f_before = base.f_at_column_boundary(b, boundary)
                f_after = base.f_at_column_boundary(a, boundary)
                rows.append(dict(
                    row_type='simulation', stretch=part_name, method=method, feature=name, setting=json.dumps(kwargs),
                    stretch_from_column=columns[0], stretch_to_column=columns[-1], n_columns_in_stretch=len(columns),
                    modified_from_column=modified[0], modified_to_column=modified[-1],
                    boundary_definition='artificial boundary: column boundary between modified and unmodified columns',
                    boundary_after_column=boundary,
                    target_width_ratio=target_ratio,
                    target_definition='relative stroke width, mean over retained components of whole columns after '
                                      f'column {cut_column} divided by the same through column {cut_column}',
                    width_ratio_on_calibration_columns=ratios[chosen],
                    calibration_columns=json.dumps(calibration_columns),
                    calibration_population='all extracted letter-sized components of the calibration columns',
                    achieved_width_ratio_all_extracted=mod_letters['stroke_rel'].mean() / original_modified['stroke_rel'].mean(),
                    achieved_width_ratio_retained=retained(mod_letters)['stroke_rel'].mean() / retained(original_modified)['stroke_rel'].mean(),
                    achieved_population='modified columns after perturbation divided by the same columns before',
                    F_at_boundary_before=f_before, F_at_boundary_after=f_after,
                    F_at_boundary_difference=f_after - f_before,
                    **{f'{k}_before': v for k, v in scan_description(b).items()},
                    **{f'{k}_after': v for k, v in scan_description(a).items()},
                    F_max_before_lines_from_boundary=lines_between(b, b['after_column'], b['after_line'], boundary),
                    F_max_after_lines_from_boundary=lines_between(a, a['after_column'], a['after_line'], boundary),
                    n_extracted_before=counts_before['n_extracted'], n_extracted_after=counts_after['n_extracted'],
                    n_retained_before=counts_before['n_retained'], n_retained_after=counts_after['n_retained'],
                    n_lines_before=counts_before['n_lines'], n_lines_after=counts_after['n_lines']))

    # the real transition on a stretch of comparable length, for scale
    span = len(parts['first_part']) // 2
    around = [c for c in all_columns if cut_column - span < c <= cut_column + span]
    mask = letters['column'].isin(around).values
    real_letters = letters[mask].reset_index(drop=True)
    real = base.scan_feature_sets(real_letters, hog_raw[mask], hog_normalized[mask], 3, n_perm, rng)
    counts_real = population_counts(real_letters)
    for scan_name, name in SCAN_NAMES.items():
        r = real[scan_name]
        description = scan_description(r)
        common = dict(stretch='real transition', method='none', feature=name, setting='{}',
                      stretch_from_column=around[0], stretch_to_column=around[-1], n_columns_in_stretch=len(around),
                      n_extracted_before=counts_real['n_extracted'], n_retained_before=counts_real['n_retained'],
                      n_lines_before=counts_real['n_lines'], **{f'{k}_before': v for k, v in description.items()})
        rows.append(dict(
            common, row_type='real reference at a column boundary',
            boundary_definition=f'column boundary after column {cut_column}, the column that contains the strongest '
                                'full-data raw-shape cut; not necessarily the strongest line-level cut',
            boundary_after_column=cut_column, F_at_boundary_before=base.f_at_column_boundary(r, cut_column),
            F_max_before_lines_from_boundary=lines_between(r, r['after_column'], r['after_line'], cut_column)))
        cut_col, cut_line = cut_position
        units = r['units']
        at_cut = np.where((r['table']['column'].values[units['last_line']] == cut_col) &
                          (r['table']['line'].values[units['last_line']] == cut_line - 1))[0]
        rows.append(dict(
            common, row_type='real reference at the exact line cut',
            boundary_definition=f'after column {cut_col}, line {cut_line}: the strongest full-data raw-shape cut',
            boundary_after_column=cut_col, boundary_after_line=cut_line,
            F_at_boundary_before=float(r['curve'][at_cut[0]]) if len(at_cut) else np.nan))
    return pd.DataFrame(rows), pd.DataFrame(calibration_rows)


# ==========================================
# Tables
# ==========================================
FILE_DESCRIPTIONS = {
    'run_metadata.json': "Provenance of this run: resolved paths, SHA-256 of the image, crops and scripts, configuration, seed, package versions, stage timings, cache hits and misses, and whether the run was clean or used caches.",
    'line_level_v4_summary.json': "Headline numbers of the revised (v4) line-level run. Stage: line level; run: see run_metadata.json.",
    'baseline_check.json': "Column-level results recomputed by this run and compared with the values recorded from scroll.py. The column pipeline fits two groups and compares two, three and four; it does not estimate the number of writers freely.",
    'component_accounting.csv': "Letter-sized components: total extracted, outside text lines only, clipped at a crop border only, both, and retained. Overall and per column.",
    'line_segmentation_metadata.json': "Per column: size, line count, line pitch, line centres, slant. Lines come from a row profile rebuilt from component areas spread over bounding-box heights, aligned across vertical strips, then peak detection; not a pixelwise projection.",
    'letter_features.csv.gz': "One row per retained letter-sized component. stroke_rel = ink area / skeleton pixel count on the size-normalised patch (primary width). stroke_px = twice the mean distance-transform value on skeleton pixels, in source pixels. stroke_px_median = twice the median of the same.",
    'letter_vectors.npz': "Full-data shape vectors per retained component: deviation from the centre of its k-means type, whitened PCA retaining 80% of variance (raw and stroke-normalized). Frequency-free by construction, but type assignment can still depend on spelling-related shape variants.",
    'line_features.csv': "One row per text line: components, relative stroke width, and held-out score per feature with the representation, cut and centroids fitted without the line's own column.",
    'column_summary.csv': "One row per column: sheet, lines, components, widths, mean held-out scores, reference side from the training cut (or ambiguous) per feature.",
    'cut_scan_curves.csv': "Full-data descriptive scan: F-like weighted separation statistic for a cut after every line, per feature. Units are single lines.",
    'cut_by_window.csv': "Strongest full-data cut per feature and unit size. Units are non-overlapping within-column groups of 1, 2, 3 or 5 lines.",
    'permutation_tests.csv': "Block permutation of whole columns and whole sheets: observed maximum, number of permutations reaching it, p = (exceedances + 1) / (permutations + 1). Calibrates the F-like statistic against block reordering only; no parametric F distribution is assumed.",
    'permutation_null.csv': "Maximum of the scan in every permutation.",
    'bootstrap_cuts.csv': "Location of the strongest full-data cut in every resample, two schemes: components resampled within lines, and lines resampled within columns (sampled line indices sorted, so order is kept).",
    'bootstrap_summary.csv': "2.5th and 97.5th percentiles of the bootstrap cut location. Conditional on the fitted representation and on preprocessing; not a coverage guarantee under spatial dependence.",
    'column_held_out_folds.csv': "One row per held-out column and feature: training cut bracket, reference side or ambiguity reason, component and line counts.",
    'column_held_out_window_accuracy.csv': "Column held out, representation refitted: for each window length, n_correct, n_evaluated, n_ambiguous, n_candidate_snippets, columns too short, accuracy and coverage. Windows overlap. Agreement with a training-derived division, not writer identification.",
    'column_held_out_window_accuracy_by_column.csv': "The same per column, with the share of windows predicted on side B (also for ambiguous columns).",
    'sheet_held_out_folds.csv': "One row per held-out sheet, letters variant and vector type: training cut bracket, reference side or ambiguity reason, counts.",
    'sheet_held_out_snippet_accuracy.csv': "Sheet held out, representation refitted: counts, accuracy and coverage per snippet length.",
    'sheet_held_out_snippet_accuracy_by_column.csv': "The same per column, with descriptive predictions for ambiguous sheets.",
    'held_out_audit.csv': "For every fold and fitted quantity: components used and how many of them were held-out components (must be zero).",
    'change_models.csv': "Constant, trend, step, ramp and step-plus-ramp least-squares fits to the stroke-width series and to the held-out score series. BIC treats line residuals as independent.",
    'further_cuts.csv': "Binary segmentation inside each part of the full-data scan, with column-block permutation p.",
    'sensitivity_table.csv': "Strongest full-data cut under every configuration.",
    'dropout.csv': "Column of the strongest full-data cut when letter types are removed.",
    'seam_distances.csv': "Distance between the mean shape vectors of neighbouring columns. Adjacent pairs share a column, so distances are not independent.",
    'seam_tests.csv': "One-sided Mann-Whitney test (across seams greater than within sheets). The seam map is supplied by hand; four neighbouring pairs around the data-derived strongest cut are excluded.",
    'thickness_simulation.csv': "Artificial thickening and the real transition. Boundary statistics and maxima are separate fields; each maximum has its own location and distance from the boundary; stretch length, units, components and dimensionality are given because F-like values depend on them.",
    'thickness_simulation_calibration.csv': "Stroke-width ratio reached by every candidate perturbation setting on the calibration columns.",
    'before_after_comparison.csv': "Baseline (line_level_output) against this run: metric, definition, old value, new value, denominator or coverage, reason for change, and whether the two are directly comparable.",
    'position_in_column.csv': "Mean stroke width and held-out scores by third of the column.",
    'MANIFEST.json': "This index.",
}


def export_scan_tables(out, results, curves, line_units, nulls, boots, table):
    where = lambda i: (int(table['column'][i]), int(table['line'][i]) + 1)
    names = list(results)
    frame = pd.DataFrame(dict(cut_after_global_line=line_units[names[0]]['last_line'][:-1]))
    frame['column'], frame['line'] = zip(*[where(i) for i in frame['cut_after_global_line']])
    for name in names:
        frame[f'F_like_{name}'] = pd.Series(curves[name], index=line_units[name]['last_line'][:-1]) \
            .reindex(frame['cut_after_global_line']).values
    frame.to_csv(out('cut_scan_curves.csv'), index=False)

    pd.DataFrame([dict(feature=name, window_lines=int(w), **v)
                  for name in names for w, v in results[name]['by_window'].items()]).to_csv(out('cut_by_window.csv'), index=False)
    tests = []
    for name in names:
        for blocks in ('columns', 'sheets'):
            t = results[name][f'permutation_{blocks}']
            exceed = int((nulls[(name, blocks)] >= t['observed']).sum())
            tests.append(dict(feature=name, blocks=blocks, observed_F_like_max=t['observed'], n_permutations=t['n_perm'],
                              n_exceedances=exceed, p=(exceed + 1) / (t['n_perm'] + 1),
                              null_95=t['null_95'], null_99=t['null_99'], null_max=t['null_max']))
    pd.DataFrame(tests).to_csv(out('permutation_tests.csv'), index=False)
    pd.concat([pd.DataFrame(dict(feature=name, blocks=blocks, permutation=np.arange(len(v)), max_F_like=v))
               for (name, blocks), v in nulls.items()]).to_csv(out('permutation_null.csv'), index=False)

    cuts, summaries = [], []
    for name in names:
        for scheme, values, key in (('components_within_lines', boots[name][0], 'bootstrap_letters'),
                                    ('lines_within_columns', boots[name][1], 'bootstrap_lines')):
            f = pd.DataFrame(dict(feature=name, scheme=scheme, resample=np.arange(len(values)), after_global_line=values))
            f['column'], f['line'] = zip(*[where(i) for i in values])
            cuts.append(f)
            v = results[name][key]
            summaries.append(dict(feature=name, scheme=scheme, n_resamples=len(values),
                                  from_position=v['interval_95'][0], to_position=v['interval_95'][1],
                                  from_global_line=v['interval_95_global_lines'][0], to_global_line=v['interval_95_global_lines'][1],
                                  share_on_a_column_boundary=v['share_on_a_column_boundary'],
                                  most_frequent_column=v['most_frequent_column'], share_in_that_column=v['share_in_that_column']))
    pd.concat(cuts).to_csv(out('bootstrap_cuts.csv'), index=False)
    pd.DataFrame(summaries).to_csv(out('bootstrap_summary.csv'), index=False)
    pd.DataFrame([dict(feature=name, depth_order=i, segment_from_column=c['segment_columns'][0],
                       segment_to_column=c['segment_columns'][1], **{k: v for k, v in c.items() if k != 'segment_columns'})
                  for name in names for i, c in enumerate(results[name]['further_cuts'])]).to_csv(out('further_cuts.csv'), index=False)
    return pd.DataFrame(tests)


def comparison_table(baseline_dir, new):
    """Old against new, with denominators. `new` holds this run's tables and summary values."""
    rows = []

    def add(metric, definition, old, value, denominator, reason, comparable):
        rows.append(dict(metric=metric, definition=definition, baseline_value=old, revised_value=value,
                         denominator_or_coverage=denominator, reason_for_change=reason, directly_comparable=comparable))

    path = lambda name: os.path.join(baseline_dir, name)
    if not os.path.exists(path('summary.json')):
        return pd.DataFrame(rows)
    old_summary = json.load(open(path('summary.json')))
    rename = lambda name: name.replace('shape_stroke_normalized', 'shape_thin')

    add('retained components', 'letter-sized components used', old_summary['letters_used'], new['n_retained'], '', 'none: rerun', True)
    add('text lines', 'lines found by segmentation', old_summary['n_lines'], new['n_lines'], '', 'none: rerun', True)
    for name in FEATURES:
        old = old_summary['features'][rename(name)]
        cut = new['results'][name]['by_window'][1]
        add(f'{name}: full-data scan maximum', 'F-like statistic at the strongest cut, single-line units',
            old['strongest_cut']['F'], cut['F'], f"{cut['n_units']} units", 'none: baseline computation rerun with the same seed', True)
        add(f'{name}: strongest cut', 'column, line', f"{old['strongest_cut']['after_column']}, {old['strongest_cut']['after_line']}",
            f"{cut['after_column']}, {cut['after_line']}", '', 'none: rerun', True)
        tests = new['tests']
        for blocks in ('columns', 'sheets'):
            t = tests[(tests['feature'] == name) & (tests['blocks'] == blocks)].iloc[0]
            add(f'{name}: permutation p ({blocks})', '(exceedances + 1) / (permutations + 1)', old[f'p_{blocks}'], t['p'],
                f"{int(t['n_exceedances'])} / {int(t['n_permutations'])} exceedances", 'none: rerun; exceedance count now exported', True)
        add(f'{name}: bootstrap 95% (components within lines)', 'percentile interval of the cut location',
            ' to '.join(old['bootstrap_95_letters']), ' to '.join(new['results'][name]['bootstrap_letters']['interval_95']),
            '', 'none: rerun', True)
        accuracy = new['column_accuracy'][new['column_accuracy']['feature'] == name].set_index('window_lines')
        for size in WINDOW_SIZES:
            a = accuracy.loc[size]
            add(f'{name}: column-held-out window accuracy, {size} lines',
                'share of windows on the reference side of their column',
                old['window_accuracy'].get(str(size)), a['accuracy'],
                f"{int(a['n_correct'])} / {int(a['n_evaluated'])} evaluated; {int(a['n_ambiguous'])} ambiguous of {int(a['n_candidate_snippets'])}",
                'representation now refitted without the column; reference side from the training cut only; ambiguous columns excluded',
                False)
    if os.path.exists(path('snippet_accuracy.csv')):
        old_snip = pd.read_csv(path('snippet_accuracy.csv'))
        for (letters_variant, vectors), group in new['sheet_accuracy'].groupby(['letters', 'vectors']):
            old_name = 'thin' if letters_variant == 'stroke_normalized' else letters_variant
            for _, a in group.iterrows():
                match = old_snip[(old_snip['letters'] == old_name) & (old_snip['vectors'] == vectors) &
                                 (old_snip['snippet_lines'] == a['window_lines'])]
                add(f'sheet-held-out snippet accuracy ({letters_variant} letters, {vectors}), {int(a["window_lines"])} lines',
                    'share of snippets on the reference side of their sheet',
                    float(match['accuracy'].iloc[0]) if len(match) else None, a['accuracy'],
                    f"{int(a['n_correct'])} / {int(a['n_evaluated'])} evaluated; {int(a['n_ambiguous'])} ambiguous of {int(a['n_candidate_snippets'])}",
                    'full-data cut no longer used to label ambiguous sheets; they are excluded and counted', False)
    if os.path.exists(path('column_summary.csv')):
        old_columns = pd.read_csv(path('column_summary.csv')).set_index('column')
        for column in range(23, 32):
            for name, old_key in (('shape_raw', 'axis_score_shape_raw'), ('shape_stroke_normalized', 'axis_score_shape_thin')):
                add(f'{name}: mean held-out score, column {column}', 'component-weighted mean of line scores',
                    float(old_columns.loc[column, old_key]), float(new['column_summary'].set_index('column').loc[column, f'score_{name}']),
                    '', 'representation refitted without the column', False)
    return pd.DataFrame(rows)


# ==========================================
# Run
# ==========================================
def run(args):
    started = time.time()
    rng = np.random.default_rng(SEED)
    n_perm, n_perm_small, n_boot = (500, 200, 100) if args.fast else (10000, 2000, 1000)
    output_dir = args.output_dir
    plots_dir, cache_dir = os.path.join(output_dir, 'plots'), os.path.join(output_dir, 'cache')
    for d in (plots_dir, cache_dir, os.path.join(plots_dir, 'line_overlays')):
        os.makedirs(d, exist_ok=True)
    out = lambda name: os.path.join(output_dir, name)
    run_log, timings = [], []
    stage_started = [time.time()]

    def stage_done(name):
        timings.append(dict(stage=name, seconds=round(time.time() - stage_started[0], 1)))
        print(f"[{time.time() - started:6.0f}s] {name}", flush=True)
        stage_started[0] = time.time()

    column_paths = sorted(os.path.join(args.columns_dir, f) for f in os.listdir(args.columns_dir) if f.endswith('.png')) \
        if os.path.isdir(args.columns_dir) else []
    if len(column_paths) != 54:
        column_paths = scroll.split_scroll_into_columns(args.image, args.columns_dir)

    # ---- letters, lines, features
    letters, patches, hog_raw, hog_normalized, columns_info = load_letters(
        column_paths, os.path.join(cache_dir, 'letters_c12.npz'), run_log, overlay_dir=os.path.join(plots_dir, 'line_overlays'))
    line_index, table = base.index_lines(letters)
    used = line_index >= 0
    n_lines = len(table)
    letters['global_line'] = line_index
    outside = (letters['line'] < 0).values
    border = letters['touches_border'].astype(bool).values
    accounting = [dict(column='all', total_extracted=len(letters), outside_text_lines_only=int((outside & ~border).sum()),
                       clipped_at_border_only=int((border & ~outside).sum()), both=int((outside & border).sum()),
                       retained=int(used.sum()))]
    for column, d in letters.assign(outside=outside, border=border, used=used).groupby('column'):
        accounting.append(dict(column=int(column), total_extracted=len(d), outside_text_lines_only=int((d['outside'] & ~d['border']).sum()),
                               clipped_at_border_only=int((d['border'] & ~d['outside']).sum()),
                               both=int((d['outside'] & d['border']).sum()), retained=int(d['used'].sum())))
    accounting = pd.DataFrame(accounting)
    assert (accounting['total_extracted'] - accounting['outside_text_lines_only'] - accounting['clipped_at_border_only']
            - accounting['both'] == accounting['retained']).all()
    accounting.to_csv(out('component_accounting.csv'), index=False)
    stage_done(f"letters and lines: {len(letters)} components, {n_lines} lines, {int(used.sum())} retained")

    baseline = base.baseline_check(letters, hog_raw, hog_normalized)
    write_json(out('baseline_check.json'), baseline)
    stage_done(f"column-level baseline reproduced: {baseline['all_match']}")

    # ---- full-data representation and descriptive scan (baseline computations, same seed and order)
    li = line_index[used]
    types_raw, shape_raw, both_raw = base.apply_letter_model(hog_raw[used], base.fit_letter_model(hog_raw[used]))
    types_normalized, shape_normalized, _ = base.apply_letter_model(hog_normalized[used], base.fit_letter_model(hog_normalized[used]))
    width = letters['stroke_rel'].values[used]
    feature_sets = dict(stroke_width=((width - width.mean()) / width.std())[:, None], shape_raw=shape_raw,
                        shape_stroke_normalized=shape_normalized, shape_plus_frequency_raw=both_raw)
    sheet_of_column = np.searchsorted(scroll.SHEET_FIRST_COLUMNS, np.arange(1, 55), side='right')
    column_starts = list(np.where(np.diff(table['column'].values) > 0)[0] + 1)

    results, curves, line_units, nulls, boots = {}, {}, {}, {}, {}
    for name in FEATURES:
        vectors = feature_sets[name]
        sums, counts = base.line_sums(vectors, li, n_lines)
        entry = {'by_window': {}}
        for window in base.WINDOWS:
            units = base.make_units(sums, counts, table, window)
            margin = base.margin_for(units)
            c, f, curve = base.strongest_cut(units, margin)
            entry['by_window'][window] = dict(F=f, n_units=len(units['counts']), **base.describe_cut(units, c, table))
            if window == 1:
                line_units[name], curves[name] = units, curve
                entry['permutation_columns'] = base.block_permutation_test(units, units['column'], margin, f, n_perm, rng)
                entry['permutation_sheets'] = base.block_permutation_test(
                    units, sheet_of_column[units['column'] - 1], margin, f, n_perm, rng)
                for blocks in ('columns', 'sheets'):
                    nulls[(name, blocks)] = entry[f'permutation_{blocks}'].pop('null_values')
                boots[name] = base.bootstrap_cuts(vectors, li, table, margin, n_boot, rng)
                entry['bootstrap_letters'] = base.summarise_bootstrap(boots[name][0], table)
                entry['bootstrap_lines'] = base.summarise_bootstrap(boots[name][1], table)
                entry['F_at_strip_boundaries'] = {f"after_column_{b}": float(curve[(units['column'] <= b).sum() - 1]) for b in (22, 37)}
                entry['F_at_column_boundary_27_28'] = float(curve[(units['column'] <= 27).sum() - 1])
                entry['further_cuts'] = base.further_cuts(units, table, n_perm_small, rng)
        results[name] = entry
    stage_done("full-data scan, permutation tests, bootstrap, further cuts")

    # ---- column held out, representation refitted (instructions, sections 2 and 3)
    data = dict(ids=np.where(used)[0], hog_raw=hog_raw[used], hog_normalized=hog_normalized[used], width=width,
                line_index=li, column=letters['column'].values[used])
    by_column = held_out_analysis(data, table, np.arange(1, 55), 'column')
    stage_done("column-held-out scores with fold-specific representations")

    change_models = []
    for name in FEATURES:
        series = pd.Series(by_column['scores'][name]).interpolate(limit_direction='both').values
        fits = base.fit_change_models(series, column_starts, base.margin_for(line_units[name]))
        results[name]['change_models_on_held_out_score'] = fits
        change_models += [dict(series=f'held_out_score_{name}', model=m, **v) for m, v in fits.items()]
    width_sums, width_counts = base.line_sums(width[:, None], li, n_lines)
    line_width = pd.Series(np.where(width_counts > 0, width_sums[:, 0] / np.maximum(width_counts, 1), np.nan)) \
        .interpolate(limit_direction='both').values
    width_models = base.fit_change_models(line_width, column_starts, base.margin_for(line_units['stroke_width']))
    change_models += [dict(series='stroke_width', model=m, **v) for m, v in width_models.items()]
    change_models = pd.DataFrame(change_models)
    for col in [c for c in change_models.columns if c.endswith('_line') and c != 'slope_per_line']:
        position = change_models[col].dropna().astype(int)
        change_models.loc[position.index, col.replace('_line', '_column')] = \
            [int(table['column'][min(i, n_lines - 1)]) for i in position]
    change_models.to_csv(out('change_models.csv'), index=False)

    cut = results['shape_raw']['by_window'][1]
    cut_col, cut_line, cut_global = cut['after_column'], cut['after_line'], cut['after_global_line']
    px = letters['stroke_px'].values[used]
    columns_used = letters['column'].values[used]
    whole = columns_used <= cut_col
    exact = li <= cut_global
    width_split = dict(
        whole_columns=dict(definition=f'retained components of whole columns through column {cut_col} against whole columns after it',
                           relative=[float(width[whole].mean()), float(width[~whole].mean())],
                           source_pixels_mean_edt=[float(px[whole].mean()), float(px[~whole].mean())],
                           n_components=[int(whole.sum()), int((~whole).sum())]),
        exact_line_cut=dict(definition=f'retained components up to and including column {cut_col}, line {cut_line} against all later lines',
                            relative=[float(width[exact].mean()), float(width[~exact].mean())],
                            source_pixels_mean_edt=[float(px[exact].mean()), float(px[~exact].mean())],
                            n_components=[int(exact.sum()), int((~exact).sum())]))
    stage_done("change models and stroke-width splits")

    # ---- sensitivity and dropout (baseline computations)
    sensitivity = []

    def add_rows(tag, raw, normalized, index, tbl, **config):
        for feature, feats in (('shape_raw', raw), ('shape_stroke_normalized', normalized)):
            for k in config.get('ks', (30,)):
                for seed in config.get('seeds', (0,)):
                    for whiten in config.get('whitens', (True,)):
                        vec = base.apply_letter_model(feats, base.fit_letter_model(feats, k, seed, whiten=whiten))[1]
                        sums, counts = base.line_sums(vec, index, len(tbl))
                        for window in base.WINDOWS:
                            units = base.make_units(sums, counts, tbl, window)
                            c, f, _ = base.strongest_cut(units, base.margin_for(units))
                            d = base.describe_cut(units, c, tbl)
                            sensitivity.append(dict(setting=tag, feature=feature, n_types=k, seed=seed, whiten=whiten,
                                                    window=window, after_column=d['after_column'], after_line=d['after_line'],
                                                    lines_in_column=d['lines_in_column'], F=f))
    add_rows('default', hog_raw[used], hog_normalized[used], li, table, ks=(20, 30, 50, 80), seeds=(0, 1, 2))
    add_rows('not whitened', hog_raw[used], hog_normalized[used], li, table, whitens=(False,))
    no_last = used & (letters['column'].values < 54)
    add_rows('without column 54', hog_raw[no_last], hog_normalized[no_last], line_index[no_last],
             table[table['column'] < 54].reset_index(drop=True))
    alt_letters, _, alt_raw, alt_normalized, _ = load_letters(column_paths, os.path.join(cache_dir, 'letters_c9.npz'), run_log, threshold_c=9)
    alt_index, alt_table = base.index_lines(alt_letters)
    add_rows('binarisation constant 9', alt_raw[alt_index >= 0], alt_normalized[alt_index >= 0], alt_index[alt_index >= 0], alt_table)
    sensitivity = pd.DataFrame(sensitivity)
    sensitivity.to_csv(out('sensitivity_table.csv'), index=False)

    dropout_rows = []
    for name, types, vectors in (('shape_raw', types_raw, shape_raw), ('shape_stroke_normalized', types_normalized, shape_normalized)):
        def cut_column_for(keep):
            units = base.make_units(*base.line_sums(vectors[keep], li[keep], n_lines), table)
            return int(units['column'][base.strongest_cut(units, base.margin_for(units))[0] - 1])
        one_out = [cut_column_for(types != t) for t in range(30)]
        halves = [cut_column_for(np.isin(types, rng.choice(30, 15, replace=False))) for _ in range(100)]
        for test, values in (('leave_one_type_out', one_out), ('random_half_of_types', halves)):
            for column, count in pd.Series(values).value_counts().sort_index().items():
                dropout_rows.append(dict(feature=name, test=test, cut_in_column=int(column), runs=int(count), n_runs=len(values)))
    dropout = pd.DataFrame(dropout_rows)
    dropout.to_csv(out('dropout.csv'), index=False)
    stage_done("sensitivity and dropout")

    # ---- seams (baseline computation; disclosure added)
    around_cut = list(range(cut_col - 1, cut_col + 3))
    seams = {name: base.seam_comparison(feature_sets[name], columns_used, around_cut)
             for name in ('shape_raw', 'shape_stroke_normalized')}
    first = seams['shape_raw']
    seam_table = pd.DataFrame(dict(pair=list(first['distance'])))
    seam_table['first_column'] = [int(p.split('|')[0]) for p in seam_table['pair']]
    seam_table['across_seam'] = seam_table['first_column'].isin(first['seams_after_columns'])
    seam_table['excluded_from_test'] = seam_table['pair'].isin(first['highlighted'])
    for name, seam in seams.items():
        seam_table[f'distance_{name}'] = list(seam['distance'].values())
        seam_table[f'rank_{name}'] = seam_table[f'distance_{name}'].rank(ascending=False).astype(int)
    seam_table.to_csv(out('seam_distances.csv'), index=False)
    seam_tests = pd.DataFrame([dict(
        feature=name, median_across_seams=s['median_across_seams'], n_across=s['n_across'],
        median_within_sheet=s['median_within_sheet'], n_within=s['n_within'], mann_whitney_p=s['mann_whitney_p'],
        alternative='one-sided: across-seam distances greater than within-sheet distances',
        n_pairs=s['n_pairs'], n_seams=s['n_seams'], excluded_pairs=json.dumps(list(s['highlighted'])),
        exclusion_rule=f'the four neighbouring pairs from column {cut_col - 1} to {cut_col + 3}, chosen from the '
                       'data-derived strongest full-data raw-shape cut',
        seam_map='supplied by hand (scroll.SHEET_FIRST_COLUMNS, read from the image by eye)') for name, s in seams.items()])
    seam_tests.to_csv(out('seam_tests.csv'), index=False)
    stage_done("seam comparison")

    # ---- thickness simulation
    target = width_split['whole_columns']['relative'][1] / width_split['whole_columns']['relative'][0]
    simulation, calibration = thickness_simulation(column_paths, letters, hog_raw, hog_normalized, cut_col,
                                                   (cut_col, cut_line), target, rng, n_perm_small, cache_dir, run_log)
    simulation.to_csv(out('thickness_simulation.csv'), index=False)
    calibration.to_csv(out('thickness_simulation_calibration.csv'), index=False)
    stage_done("thickness simulation")

    # ---- sheet held out (snippets)
    sheet_block = sheet_of_column.copy()
    by_sheet_tables = {'folds': [], 'accuracy': [], 'by_column': [], 'audit': []}
    for letters_variant, raw_key, features in (('raw', 'hog_raw', ('shape_raw', 'shape_plus_frequency_raw')),
                                               ('stroke_normalized', 'hog_normalized', ('shape_raw', 'shape_plus_frequency_raw'))):
        # the fold machinery names its shape inputs hog_raw; for the stroke-normalized variant they are swapped in
        variant_data = dict(data, hog_raw=data[raw_key])
        result = held_out_analysis(variant_data, table, sheet_block, 'sheet', features)
        vectors_name = {'shape_raw': 'shape', 'shape_plus_frequency_raw': 'shape_plus_frequency'}
        for key in ('folds', 'accuracy', 'by_column'):
            by_sheet_tables[key].append(result[key].assign(letters=letters_variant,
                                                           vectors=result[key]['feature'].map(vectors_name)).drop(columns='feature'))
        by_sheet_tables['audit'].append(result['audit'].assign(held_out='sheet', letters=letters_variant))
    sheet_folds = pd.concat(by_sheet_tables['folds'], ignore_index=True)
    sheet_accuracy = pd.concat(by_sheet_tables['accuracy'], ignore_index=True)
    sheet_by_column = pd.concat(by_sheet_tables['by_column'], ignore_index=True)
    audit = pd.concat([by_column['audit'].assign(held_out='column', letters='both')] + by_sheet_tables['audit'], ignore_index=True)
    assert audit['n_held_out_components_used'].sum() == 0, "held-out components entered a fit"
    sheet_folds.to_csv(out('sheet_held_out_folds.csv'), index=False)
    sheet_accuracy.to_csv(out('sheet_held_out_snippet_accuracy.csv'), index=False)
    sheet_by_column.to_csv(out('sheet_held_out_snippet_accuracy_by_column.csv'), index=False)
    by_column['folds'].to_csv(out('column_held_out_folds.csv'), index=False)
    by_column['accuracy'].to_csv(out('column_held_out_window_accuracy.csv'), index=False)
    by_column['by_column'].to_csv(out('column_held_out_window_accuracy_by_column.csv'), index=False)
    audit.to_csv(out('held_out_audit.csv'), index=False)
    stage_done("sheet-held-out snippets")

    # ---- remaining tables
    tests = export_scan_tables(out, results, curves, line_units, nulls, boots, table)
    line_features = table.assign(global_line=np.arange(n_lines), components=width_counts.astype(int), stroke_width_rel=line_width)
    for name in FEATURES:
        line_features[f'held_out_score_{name}'] = by_column['scores'][name]
    line_features.to_csv(out('line_features.csv'), index=False)

    weighted = lambda d, col: np.average(d[col].fillna(0), weights=d['components']) if d['components'].sum() else np.nan
    retained = letters[used]
    folds_by_column = by_column['folds'].assign(column=by_column['folds']['held_out_block'].str.split().str[1].astype(int))
    rows = []
    for column, d in line_features.groupby('column'):
        own = retained[retained['column'] == column]
        row = dict(column=int(column), sheet=int(sheet_of_column[column - 1]), n_lines=len(d), components_retained=len(own),
                   stroke_width_rel=own['stroke_rel'].mean(), stroke_width_px_mean_edt=own['stroke_px'].mean(),
                   stroke_width_px_median_edt=own['stroke_px_median'].mean())
        for name in FEATURES:
            row[f'score_{name}'] = weighted(d, f'held_out_score_{name}')
            fold = folds_by_column[(folds_by_column['column'] == column) & (folds_by_column['feature'] == name)].iloc[0]
            row[f'reference_side_{name}'] = fold['reference_side'] if fold['reference_side'] else 'ambiguous'
        rows.append(row)
    column_summary = pd.DataFrame(rows)
    column_summary.to_csv(out('column_summary.csv'), index=False)

    thirds = line_features.assign(third=line_features.groupby('column')['line'].transform(
        lambda v: np.minimum(3 * v // (v.max() + 1), 2)))
    position = pd.DataFrame([dict(third={0: 'top', 1: 'middle', 2: 'bottom'}[t], lines=len(d),
                                  stroke_width_rel=weighted(d, 'stroke_width_rel'),
                                  **{f'held_out_score_{name}': weighted(d, f'held_out_score_{name}') for name in FEATURES})
                             for t, d in thirds.groupby('third')])
    position.to_csv(out('position_in_column.csv'), index=False)

    out_letters = retained.drop(columns=['cx', 'cy']).copy()
    out_letters['type_raw'], out_letters['type_stroke_normalized'] = types_raw, types_normalized
    out_letters.to_csv(out('letter_features.csv.gz'), index=False)
    np.savez_compressed(out('letter_vectors.npz'), shape_raw=shape_raw.astype(np.float32),
                        shape_stroke_normalized=shape_normalized.astype(np.float32), global_line=li,
                        component_id=np.where(used)[0])
    write_json(out('line_segmentation_metadata.json'), dict(
        image=args.image, columns=columns_info, lines=table.assign(global_line=np.arange(n_lines)).to_dict('records'),
        outside_text_lines=letters[letters['line'] < 0][['column', 'x', 'y', 'w', 'h']].to_dict('records')))

    comparison = comparison_table(args.baseline_dir, dict(
        n_retained=int(used.sum()), n_lines=n_lines, results=results, tests=tests,
        column_accuracy=by_column['accuracy'], sheet_accuracy=sheet_accuracy, column_summary=column_summary))
    comparison.to_csv(out('before_after_comparison.csv'), index=False)

    ambiguous_columns = {name: sorted(int(c) for c in column_summary['column'][column_summary[f'reference_side_{name}'] == 'ambiguous'])
                         for name in FEATURES}
    lines_per_column = [c['n_lines'] for c in columns_info]
    summary = dict(
        stage='line level', pipeline_version=PIPELINE_VERSION, see='run_metadata.json for provenance',
        components=accounting.iloc[0].drop('column').to_dict(), n_lines=n_lines,
        mean_retained_components_per_line=float(used.sum() / n_lines),
        lines_per_column=dict(min=min(lines_per_column), median=float(np.median(lines_per_column)), max=max(lines_per_column)),
        column_level_baseline_reproduced=baseline['all_match'],
        full_data_scan={name: dict(
            strongest_cut={k: results[name]['by_window'][1][k] for k in ('after_column', 'after_line', 'lines_in_column', 'F')},
            F_at_column_boundary_27_28=results[name]['F_at_column_boundary_27_28'],
            F_at_strip_boundaries=results[name]['F_at_strip_boundaries'],
            permutation={blocks: tests[(tests['feature'] == name) & (tests['blocks'] == blocks)]
                         .iloc[0][['n_exceedances', 'n_permutations', 'p']].to_dict() for blocks in ('columns', 'sheets')},
            bootstrap_95_components_within_lines=results[name]['bootstrap_letters']['interval_95'],
            bootstrap_95_lines_within_columns=results[name]['bootstrap_lines']['interval_95'],
        ) for name in FEATURES},
        stroke_width_split=width_split,
        column_held_out=dict(
            ambiguous_columns=ambiguous_columns,
            window_accuracy={name: by_column['accuracy'][by_column['accuracy']['feature'] == name]
                             .drop(columns='feature').to_dict('records') for name in FEATURES},
            bic={name: {m: v['bic'] for m, v in results[name]['change_models_on_held_out_score'].items()} for name in FEATURES},
            scores_columns_23_to_31=column_summary[column_summary['column'].between(23, 31)]
                [['column'] + [f'score_{n}' for n in FEATURES]].to_dict('records')),
        stroke_width_bic={m: v['bic'] for m, v in width_models.items()},
        sheet_held_out=dict(
            ambiguous_sheets=sheet_folds[sheet_folds['reference_side'].isna()]
                [['held_out_block', 'held_out_columns', 'letters', 'vectors', 'ambiguity_reason']].to_dict('records'),
            snippet_accuracy=sheet_accuracy.to_dict('records')),
        held_out_components_entering_any_fit=int(audit['n_held_out_components_used'].sum()),
        sensitivity={feature: {int(k): int(v) for k, v in d['after_column'].value_counts().sort_index().items()}
                     for feature, d in sensitivity.groupby('feature')},
        seams=seam_tests.to_dict('records'),
        n_permutations=n_perm, n_bootstrap=n_boot,
    )
    write_json(out('line_level_v4_summary.json'), summary)
    stage_done("tables")

    make_plots(plots_dir, table, results, curves, line_units, tests, boots, by_column, line_width, width_models,
               seam_table, simulation, sheet_accuracy, sheet_by_column, n_lines)
    stage_done("plots")

    scripts = {name: sha256_file(os.path.join(os.path.dirname(os.path.abspath(__file__)), name))
               for name in ('scroll.py', 'scroll_lines.py', 'scroll_lines_v4.py')}
    write_json(out('run_metadata.json'), dict(
        pipeline_version=PIPELINE_VERSION, finished=time.strftime('%Y-%m-%d %H:%M:%S'), seed=SEED, fast_mode=bool(args.fast),
        paths=dict(image=os.path.abspath(args.image), columns_dir=os.path.abspath(args.columns_dir),
                   output_dir=os.path.abspath(output_dir), baseline_dir=os.path.abspath(args.baseline_dir)),
        image_sha256=sha256_file(args.image) if os.path.exists(args.image) else None,
        crops_sha256={os.path.basename(p): sha256_file(p) for p in column_paths},
        scripts_sha256=scripts, extraction_code_sha256=extraction_code_hash(), source_control='not a git repository',
        configuration=dict(extraction=EXTRACTION_SETTINGS, n_letter_types=30, pca_variance=0.8, whiten=True,
                           unit_sizes=list(base.WINDOWS), window_sizes=list(WINDOW_SIZES),
                           min_side_columns=base.MIN_SIDE_COLUMNS, n_permutations=n_perm, n_permutations_small=n_perm_small,
                           n_bootstrap=n_boot, sheet_first_columns=list(scroll.SHEET_FIRST_COLUMNS)),
        versions=package_versions(), caches=run_log,
        run_kind='clean (no cache reused)' if not any(c['cache_hit'] for c in run_log) else 'used validated caches',
        stage_timings=timings, total_seconds=round(time.time() - started, 1),
        rerun_in_this_run="everything; the full-data scan, permutation, bootstrap, further cuts, sensitivity, dropout "
                          "and seam computations are the baseline code rerun with the same seed",
        retained_from_baseline="nothing is copied from the baseline outputs; they are read only for before_after_comparison.csv"))

    manifest = {}
    for name, description in FILE_DESCRIPTIONS.items():
        if name != 'MANIFEST.json' and not os.path.exists(out(name)):
            continue
        entry = dict(description=description, stage='line level', pipeline_version=PIPELINE_VERSION)
        if name.endswith('.csv') or name.endswith('.csv.gz'):
            frame = pd.read_csv(out(name))
            entry.update(rows=len(frame), columns=list(frame.columns))
        manifest[name] = entry
    manifest['plots/'] = dict(description="Figures; every plotted value comes from a named field of the tables above.")
    write_json(out('MANIFEST.json'), manifest)
    print(f"[{time.time() - started:6.0f}s] done; outputs in '{output_dir}'", flush=True)


# ==========================================
# Plots
# ==========================================
def make_plots(plots_dir, table, results, curves, line_units, tests, boots, by_column, line_width, width_models,
               seam_table, simulation, sheet_accuracy, sheet_by_column, n_lines):
    save = lambda fig, name: fig.savefig(os.path.join(plots_dir, name), dpi=140)
    three = ('stroke_width', 'shape_raw', 'shape_stroke_normalized')

    fig, axes = plt.subplots(len(base.WINDOWS), 1, figsize=(15, 11), sharex=True)
    scores = pd.Series(by_column['scores']['shape_raw']).interpolate(limit_direction='both').values
    for ax, window in zip(axes, base.WINDOWS):
        ax.plot(base.rolling(scores, np.ones(n_lines), window), linewidth=0.6)
        ax.axhline(0, color='black', linewidth=0.5)
        ax.set_ylabel(f'{window}-line mean')
        ax.set_ylim(-4, 4)
        base._mark_columns(ax, table)
    axes[0].set_title('Raw-shape held-out score (line_features.csv: held_out_score_shape_raw); representation, cut and '
                      'centroids fitted without the column', fontsize=10)
    axes[-1].set_xlabel('column (red lines = sheet seams)')
    fig.tight_layout()
    save(fig, 'held_out_score_trajectory.png')

    fig, axes = plt.subplots(2, 1, figsize=(15, 8), sharex=True)
    ones = np.ones(n_lines)
    axes[0].plot(base.rolling(line_width, ones, 20), color='gray', linewidth=0.8, label='rolling 20-line mean')
    for name, style in (('step', '-'), ('ramp', '--'), ('step_plus_ramp', ':')):
        axes[0].plot(base.model_curve(name, width_models[name], line_width, n_lines), style,
                     label=f"{name.replace('_', ' ')} (BIC {width_models[name]['bic']:.0f})")
    axes[0].set_ylabel('relative stroke width (stroke_width_rel)')
    axes[0].legend(fontsize=8)
    axes[1].plot(base.rolling(line_width, ones, 20, 'var'), color='C4', linewidth=0.8)
    axes[1].set_ylabel('rolling 20-line variance')
    for ax in axes:
        base._mark_columns(ax, table)
    fig.tight_layout()
    save(fig, 'stroke_width_trajectory.png')

    fig, axes = plt.subplots(3, 1, figsize=(15, 10), sharex=True)
    for ax, name in zip(axes, three):
        ax.plot(line_units[name]['last_line'][:-1], curves[name], linewidth=0.9)
        t = tests[(tests['feature'] == name) & (tests['blocks'] == 'columns')].iloc[0]
        ax.axhline(t['null_95'], color='black', linestyle=':', linewidth=0.8, label='95th percentile of the permutation maximum (columns)')
        ax.axhline(t['null_99'], color='black', linestyle='--', linewidth=0.8, label='99th percentile')
        ax.set_ylabel(f'F-like  ({name})', fontsize=8)
        ax.legend(fontsize=7, loc='upper right')
        base._mark_columns(ax, table)
    axes[0].set_title('Full-data descriptive cut scan (cut_scan_curves.csv)')
    fig.tight_layout()
    save(fig, 'cut_scan_permutation.png')

    fig, axes = plt.subplots(3, 2, figsize=(14, 9), sharex=True)
    for row, name in zip(axes, three):
        for ax, values, title in zip(row, boots[name], ('components resampled within lines', 'lines resampled within columns')):
            ax.hist(values, bins=np.arange(0, n_lines + 1, 4), color='C0')
            ax.set_title(f'{name}: {title}', fontsize=9)
            base._mark_columns(ax, table)
    fig.tight_layout()
    save(fig, 'bootstrap_break_histogram.png')

    fig, axes = plt.subplots(2, 1, figsize=(14, 7), sharex=True)
    for ax, name in zip(axes, ('shape_raw', 'shape_stroke_normalized')):
        bars = ax.bar(range(len(seam_table)), seam_table[f'distance_{name}'],
                      color=['C1' if s else 'C0' for s in seam_table['across_seam']])
        for bar, excluded in zip(bars, seam_table['excluded_from_test']):
            if excluded:
                bar.set_edgecolor('black')
                bar.set_linewidth(1.8)
        ax.set_ylim(seam_table[f'distance_{name}'].min() * 0.9, seam_table[f'distance_{name}'].max() * 1.03)
        ax.set_ylabel(f'distance_{name}', fontsize=8)
        ax.set_title(f'{name}: neighbouring columns (orange = across a seam, black outline = excluded from the test)', fontsize=10)
    axes[1].set_xticks(range(len(seam_table)))
    axes[1].set_xticklabels(seam_table['pair'], rotation=90, fontsize=6)
    fig.tight_layout()
    save(fig, 'seam_distances.png')

    sims = simulation[simulation['row_type'] == 'simulation']
    fig, axes = plt.subplots(2, 3, figsize=(16, 8))
    for col, name in enumerate(three):
        s = sims[sims['feature'] == name]
        labels = [f"{a}\n{b}" for a, b in zip(s['stretch'], s['method'])]
        x = np.arange(len(s))
        real = simulation[(simulation['feature'] == name) & (simulation['row_type'] == 'real reference at a column boundary')].iloc[0]
        for ax, before, after, reference, title in (
                (axes[0, col], 'F_at_boundary_before', 'F_at_boundary_after', real['F_at_boundary_before'],
                 'at the boundary (F_at_boundary_before / _after)'),
                (axes[1, col], 'F_max_before', 'F_max_after', real['F_max_before'], 'maximum of the scan (F_max_before / _after)')):
            ax.bar(x - 0.2, s[before], 0.4, label='before')
            ax.bar(x + 0.2, s[after], 0.4, label='after perturbation')
            ax.axhline(reference, color='C3', linestyle='--', label='real transition, same statistic')
            ax.set_xticks(x)
            ax.set_xticklabels(labels, fontsize=7)
            ax.set_yscale('log')
            ax.set_title(f'{name}: {title}', fontsize=9)
            ax.legend(fontsize=7)
    fig.tight_layout()
    save(fig, 'thickness_simulation.png')

    fig, axes = plt.subplots(1, 2, figsize=(15, 5), gridspec_kw=dict(width_ratios=[1, 2.2]))
    for (letters_variant, vectors), group in sheet_accuracy.groupby(['letters', 'vectors']):
        axes[0].plot(group['window_lines'], group['accuracy'], '-' if letters_variant == 'raw' else '--', marker='o',
                     color='C0' if vectors == 'shape' else 'C1', label=f'{letters_variant}, {vectors.replace("_", " ")}')
    coverage = sheet_accuracy['coverage'].dropna()
    axes[0].set_xlabel('snippet length (lines)')
    axes[0].set_ylabel('accuracy among evaluated snippets')
    axes[0].set_ylim(0.5, 1)
    axes[0].set_title(f'Sheet held out (coverage {coverage.min():.0%} to {coverage.max():.0%})', fontsize=10)
    axes[0].legend(fontsize=8)
    raw = sheet_by_column[(sheet_by_column['letters'] == 'raw') & (sheet_by_column['vectors'] == 'shape')]
    grid = raw.pivot(index='window_lines', columns='column', values='accuracy')
    im = axes[1].imshow(np.ma.masked_invalid(grid.values), aspect='auto', cmap='RdYlGn', vmin=0, vmax=1)
    axes[1].set_facecolor('lightgray')
    axes[1].set_yticks(range(len(grid.index)))
    axes[1].set_yticklabels(grid.index)
    axes[1].set_xticks(range(len(grid.columns)))
    axes[1].set_xticklabels(grid.columns, fontsize=6)
    axes[1].set_xlabel('column (grey = sheet ambiguous, not evaluated)')
    axes[1].set_title('Raw letters, shape vectors: accuracy by column and snippet length', fontsize=10)
    fig.colorbar(im, ax=axes[1])
    fig.tight_layout()
    save(fig, 'snippet_localisation.png')
    plt.close('all')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description="Line-level analysis of the Great Isaiah Scroll, revision v4.")
    parser.add_argument('--image', default=base.SCROLL_IMAGE, help='source image of the scroll')
    parser.add_argument('--columns-dir', default=base.COLUMNS_DIR, help='folder with the 54 column crops')
    parser.add_argument('--output-dir', default='line_level_output_v4', help='where results are written')
    parser.add_argument('--baseline-dir', default='line_level_output', help='baseline outputs, read only for the comparison table')
    parser.add_argument('--fast', action='store_true', help='fewer permutations and resamples, for a quick check')
    run(parser.parse_args())
