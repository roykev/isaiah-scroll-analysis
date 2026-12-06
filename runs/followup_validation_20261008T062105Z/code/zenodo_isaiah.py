"""
Standalone analysis of the Zenodo 1QIsaa column images (record 4469996) with the corrected v4 line-level method.

The method is imported unchanged from the staged scroll.py, scroll_lines.py and scroll_lines_v4.py. This file adds
only what binary column images need: decoding, a scale rule, physical column identifiers with gaps, and exports.
Every learned quantity is fitted on these images alone. Nothing from any earlier run is read.

Stages:  inventory -> preprocessing and segmentation QC -> (freeze) -> analysis -> exports.
`--stage preprocess` stops after the QC, so segmentation can be inspected before any scan exists.
"""
import argparse
import hashlib
import json
import os
import platform
import re
import resource
import sys
import time
import warnings

import cv2
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import scipy
import skimage
import sklearn
from skimage.morphology import skeletonize
from threadpoolctl import threadpool_info

import scroll
import scroll_lines as base
import scroll_lines_v4 as v4

FEATURES = ('stroke_width', 'shape_raw', 'shape_stroke_normalized')
FILE_PATTERN = re.compile(r'^1QIsaa_col(\d+)(_cleaned)?\.pbm$')
CAPTURED_WARNINGS = []


def sha256_bytes(data):
    return hashlib.sha256(data).hexdigest()


def read_bytes(path):
    with open(path, 'rb') as f:
        return f.read()


def read_json(path):
    with open(path) as f:
        return json.load(f)


# ==========================================
# Inventory and decoding
# ==========================================
def decode_p4(path):
    """Minimal NetPBM P4 decoder, independent of OpenCV: returns a boolean array, True where the file bit is 1 (black)."""
    data = read_bytes(path)
    tokens, position = [], 0
    while len(tokens) < 3:
        while data[position:position + 1].isspace():
            position += 1
        if data[position:position + 1] == b'#':
            position = data.index(b'\n', position) + 1
            continue
        end = position
        while not data[end:end + 1].isspace():
            end += 1
        tokens.append(data[position:end])
        position = end
    if tokens[0] != b'P4':
        raise ValueError(f'not a P4 file: {tokens[0]!r}')
    width, height = int(tokens[1]), int(tokens[2])
    row_bytes = (width + 7) // 8
    bits = np.unpackbits(np.frombuffer(data, np.uint8, row_bytes * height, position + 1).reshape(height, row_bytes), axis=1)
    return bits[:, :width].astype(bool)


def read_ink(path):
    """Ink mask of a PBM file as decoded by OpenCV (black pixels)."""
    image = cv2.imread(path, cv2.IMREAD_UNCHANGED)
    if image is None or image.ndim != 2:
        raise ValueError('not readable as a single-channel image')
    return image == 0


def column_line_pitch(ink):
    """Line pitch of one column from the pixelwise row-ink profile (config: scale_adaptation.column_line_pitch)."""
    profile = ink.sum(axis=1).astype(float)
    centred = profile - profile.mean()
    autocorr = np.correlate(centred, centred, mode='full')[len(centred) - 1:]
    negative = np.where(autocorr < 0)[0]
    if not len(negative):
        return np.nan
    start, stop = int(negative[0]), max(int(negative[0]) + 2, len(profile) // 6)
    return float(start + np.argmax(autocorr[start:stop]))


def inventory(images_dir, config, source_url):
    """
    One row per file in the images folder: variant, physical column, hashes, size, polarity, pitch,
    duplicate group and eligibility. Files that do not match the documented naming are listed and ignored.
    """
    rows = []
    for name in sorted(os.listdir(images_dir)):
        path = os.path.join(images_dir, name)
        match = FILE_PATTERN.match(name)
        row = dict(file=name, source_url=source_url, bytes=os.path.getsize(path),
                   file_sha256=sha256_bytes(read_bytes(path)))
        if not match:
            rows.append(dict(row, variant='', eligible=False,
                             reason='AppleDouble metadata file' if name.startswith('._') else 'name does not match the documented pattern'))
            continue
        row.update(variant='binet_cleaned' if match.group(2) else 'binet_direct', physical_column=int(match.group(1)))
        try:
            ink = read_ink(path)
            own = decode_p4(path)
        except Exception as error:
            rows.append(dict(row, eligible=False, reason=f'not decodable: {error}'))
            continue
        thumb = cv2.resize(ink.astype(np.float32), (64, 96), interpolation=cv2.INTER_AREA).ravel()
        rows.append(dict(row, height=ink.shape[0], width=ink.shape[1], ink_share=float(ink.mean()),
                         decoders_agree=bool(np.array_equal(ink, own)), polarity_ok=bool(ink.mean() < 0.5),
                         decoded_sha256=sha256_bytes(np.packbits(ink).tobytes() + str(ink.shape).encode()),
                         column_line_pitch_px=column_line_pitch(ink), _thumb=thumb, eligible=True, reason=''))
    table = pd.DataFrame(rows)

    table['duplicate_group'] = ''
    table['max_thumbnail_correlation'] = np.nan
    table['most_similar_file'] = ''
    for variant, group in table[table['variant'] != ''].groupby('variant'):
        group = group[group['eligible']].sort_values('physical_column')
        thumbs = np.array([t - t.mean() for t in group['_thumb']])
        norms = np.linalg.norm(thumbs, axis=1)
        corr = (thumbs @ thumbs.T) / np.outer(norms, norms)
        np.fill_diagonal(corr, -1)
        seen = {}
        for position, (index, r) in enumerate(group.iterrows()):
            best = int(np.argmax(corr[position]))
            table.loc[index, 'max_thumbnail_correlation'] = float(corr[position, best])
            table.loc[index, 'most_similar_file'] = group.iloc[best]['file']
            earlier = [j for j in range(position) if corr[position, j] > 0.9]
            if not (r['decoders_agree'] and r['polarity_ok']):
                table.loc[index, ['eligible', 'reason']] = [False, 'polarity or decoder check failed']
            elif r['decoded_sha256'] in seen:
                table.loc[index, ['eligible', 'reason', 'duplicate_group']] = \
                    [False, f"decoded pixels equal {seen[r['decoded_sha256']]}", seen[r['decoded_sha256']]]
            elif earlier:
                first = group.iloc[earlier[0]]['file']
                table.loc[index, ['eligible', 'reason', 'duplicate_group']] = \
                    [False, f'thumbnail correlation above 0.9 with {first}', first]
            else:
                seen[r['decoded_sha256']] = r['file']
    return table.drop(columns='_thumb')


# ==========================================
# Components and lines at the reference scale
# ==========================================
def extract_components(ink, k, size):
    """
    Letter-sized connected components of a binary column image. The v4 size limits are applied to the geometry
    divided by k. Patches, stroke measures and the border flag are computed exactly as in scroll_lines.extract_letters.
    """
    height, width = ink.shape
    n, cc_labels, stats, _ = cv2.connectedComponentsWithStats(ink.astype(np.uint8), connectivity=8)
    patch_size, inner = size['patch']['size'], size['patch']['inner']
    limits = size['component_size_at_reference_scale']
    patches, rows, n_too_small, n_too_large = [], [], 0, 0
    for i in range(1, n):
        x, y, w, h, area = stats[i]
        if w / k < limits['min_width'] or h / k < limits['min_height'] or area / k ** 2 < limits['min_area']:
            n_too_small += 1
            continue
        if w / k > limits['max_width'] or h / k > limits['max_height']:
            n_too_large += 1
            continue
        crop = (cc_labels[y:y + h, x:x + w] == i).astype(np.uint8)
        scale = inner / max(w, h)
        resized = cv2.resize(crop * 255, (max(1, round(w * scale)), max(1, round(h * scale))), interpolation=cv2.INTER_AREA)
        patch = np.zeros((patch_size, patch_size), np.uint8)
        oy, ox = (patch_size - resized.shape[0]) // 2, (patch_size - resized.shape[1]) // 2
        patch[oy:oy + resized.shape[0], ox:ox + resized.shape[1]] = resized
        patches.append(patch)
        distance = cv2.distanceTransform(cv2.copyMakeBorder(crop, 1, 1, 1, 1, cv2.BORDER_CONSTANT), cv2.DIST_L2, 5)
        on_skeleton = distance[1:-1, 1:-1][skeletonize(crop > 0)]
        rows.append(dict(x=x, y=y, w=w, h=h, area=area, cx=x + w / 2, cy=y + h / 2,
                         touches_border=bool(x == 0 or x + w >= width),
                         stroke_px=2 * on_skeleton.mean(), stroke_px_median=2 * np.median(on_skeleton)))
    counts = dict(n_connected_components=n - 1, n_too_small=n_too_small, n_too_large=n_too_large, n_letter_sized=len(rows))
    return np.array(patches), pd.DataFrame(rows), counts


def segment_at_reference_scale(letters, height, width, k):
    """Runs the unchanged v4 line segmentation on component geometry divided by k (area by k squared)."""
    reference = pd.DataFrame(dict(
        y=np.round(letters['y'] / k).astype(int), h=np.maximum(1, np.round(letters['h'] / k)).astype(int),
        w=letters['w'] / k, area=letters['area'] / k ** 2, cx=letters['cx'] / k, cy=letters['cy'] / k))
    line, centres, pitch, (strip_centres, shifts) = base.segment_lines(reference, int(round(height / k)), width / k)
    return line, centres * k, pitch * k, (strip_centres * k, shifts * k)


def save_overlay(ink, letters, centres, slant, path, max_height=1400):
    image = cv2.cvtColor(np.where(ink, 60, 255).astype(np.uint8), cv2.COLOR_GRAY2BGR)
    palette = [(40, 40, 220), (220, 120, 30)]
    for r in letters.itertuples():
        colour = (0, 170, 0) if r.line < 0 else (150, 150, 150) if r.touches_border else palette[int(r.line) % 2]
        cv2.rectangle(image, (int(r.x), int(r.y)), (int(r.x + r.w), int(r.y + r.h)), colour, 3)
    xs = np.arange(0, image.shape[1], 16)
    for index, centre in enumerate(centres):
        ys = centre + np.interp(xs, slant[0], slant[1])
        cv2.polylines(image, [np.stack([xs, ys], axis=1).astype(np.int32)], False, (0, 140, 255), 2)
        cv2.putText(image, str(index + 1), (4, int(ys[0]) + 12), cv2.FONT_HERSHEY_SIMPLEX, 1.2, (0, 0, 255), 3)
    factor = min(1.0, max_height / image.shape[0])
    cv2.imwrite(path, cv2.resize(image, None, fx=factor, fy=factor, interpolation=cv2.INTER_AREA))


def preprocess_variant(variant, files, images_dir, config, overlay_dir):
    """Components, lines and per-component features for every eligible file of one variant, plus the QC table."""
    k = float(files['column_line_pitch_px'].median() / config['scale_adaptation']['reference_line_pitch_px'])
    flags_cfg = config['qc_flags']
    frames, all_patches, qc = [], [], []
    for r in files.sort_values('physical_column').itertuples():
        column = int(r.physical_column)
        ink = read_ink(os.path.join(images_dir, r.file))
        patches, letters, counts = extract_components(ink, k, config['inherited_from_v4'])
        if len(letters):
            line, centres, pitch, slant = segment_at_reference_scale(letters, ink.shape[0], ink.shape[1], k)
        else:
            line, centres, pitch, slant = np.array([], int), np.array([]), np.nan, (np.array([0.0, 1.0]), np.zeros(2))
        if not len(letters):
            letters = pd.DataFrame(columns=['x', 'y', 'w', 'h', 'area', 'cx', 'cy', 'touches_border', 'stroke_px', 'stroke_px_median'])
        letters['line'], letters['column'] = line, column
        save_overlay(ink, letters, centres, slant, os.path.join(overlay_dir, f'{variant}_col{column:02d}.png'))
        outside = (letters['line'] < 0).values
        border = letters['touches_border'].astype(bool).values
        retained = ~outside & ~border
        n_lines = len(centres)
        qc.append(dict(
            variant=variant, physical_column=column, file=r.file, scale_k=k, **counts,
            outside_text_lines_only=int((outside & ~border).sum()), touching_border_only=int((border & ~outside).sum()),
            both=int((outside & border).sum()), retained=int(retained.sum()), n_lines=n_lines,
            segmentation_line_pitch_px=pitch, column_line_pitch_px=r.column_line_pitch_px,
            mean_retained_per_line=float(retained.sum() / n_lines) if n_lines else np.nan,
            share_outside_lines=float(outside.mean()) if len(letters) else np.nan))
        frames.append(letters)
        all_patches.append(patches)
    qc = pd.DataFrame(qc)
    variant_pitch = k * config['scale_adaptation']['reference_line_pitch_px']
    median_lines = qc['n_lines'].median()
    qc['flag_line_count_outlier'] = (qc['n_lines'] - median_lines).abs() > 0.25 * median_lines
    qc['flag_pitch_outlier'] = (qc['segmentation_line_pitch_px'] - variant_pitch).abs() > 0.2 * variant_pitch
    qc['flag_many_outside_lines'] = qc['share_outside_lines'] > 0.2
    qc['flag_few_components_per_line'] = qc['mean_retained_per_line'] < 10
    qc['flagged'] = qc[[c for c in qc.columns if c.startswith('flag_')]].any(axis=1)
    qc['eligible'] = (qc['n_lines'] >= 5) & (qc['retained'] >= 100)
    qc['ineligibility_reason'] = np.where(qc['eligible'], '', 'fewer than 5 text lines or fewer than 100 retained components')
    sample = sorted(qc['physical_column'])[::6]
    qc['in_fixed_inspection_sample'] = qc['physical_column'].isin(sample)

    letters = pd.concat(frames, ignore_index=True)
    patches = np.concatenate([p for p in all_patches if len(p)])
    keep = letters['column'].isin(qc['physical_column'][qc['eligible']]).values
    letters, patches = letters[keep].reset_index(drop=True), patches[keep]
    hog_raw = scroll.compute_hog_features(patches)
    normalized, relative_width = scroll.thin_patches(patches)
    letters['stroke_rel'] = relative_width
    return dict(letters=letters, hog_raw=hog_raw, hog_normalized=scroll.compute_hog_features(normalized), qc=qc, k=k)


# ==========================================
# Analysis of one variant (v4 computations)
# ==========================================
def physical(table, i):
    return int(table['column'][i]), int(table['line'][i]) + 1


def analyse_variant(variant, pre, config, sheet_first_columns, n_perm, n_boot, run_id):
    rng = np.random.default_rng(config['seed'])
    letters, hog_raw, hog_normalized = pre['letters'], pre['hog_raw'], pre['hog_normalized']
    line_index, table = base.index_lines(letters)
    used = line_index >= 0
    n_lines, li = len(table), line_index[used]
    columns_used = letters['column'].values[used]
    present = np.array(sorted(table['column'].unique()))
    max_column = int(max(present.max(), max(sheet_first_columns)))
    tag = dict(run_id=run_id, variant=variant, seed=config['seed'])

    # sheet of every physical column; -1 for columns without an eligible image
    sheet_of_column = np.searchsorted(sheet_first_columns, np.arange(1, max_column + 1), side='right')
    sheet_block = np.where(np.isin(np.arange(1, max_column + 1), present), sheet_of_column, -1)

    # ---- full-data representation (fitted on this variant only)
    types_raw, shape_raw, _ = base.apply_letter_model(hog_raw[used], base.fit_letter_model(hog_raw[used], seed=config['seed']))
    types_normalized, shape_normalized, _ = base.apply_letter_model(
        hog_normalized[used], base.fit_letter_model(hog_normalized[used], seed=config['seed']))
    width = letters['stroke_rel'].values[used]
    vectors = dict(stroke_width=((width - width.mean()) / width.std())[:, None], shape_raw=shape_raw,
                   shape_stroke_normalized=shape_normalized)

    curves, summary, null_rows, tests, boot_rows, boot_summary = [], [], [], [], [], []
    for name in FEATURES:
        sums, counts = base.line_sums(vectors[name], li, n_lines)
        for window in config['inherited_from_v4']['scan']['unit_sizes_lines']:
            units = base.make_units(sums, counts, table, window)
            margin = base.margin_for(units)
            c, f, curve = base.strongest_cut(units, margin)
            left = int(units['last_line'][c - 1])                  # last text line before the cut
            right = int(units['last_line'][c]) if window == 1 else left + 1   # first text line after it
            cumulative = np.cumsum(units['counts'])
            summary.append(dict(
                tag, feature=name, unit_lines=window, n_units=len(units['counts']), margin_units=margin,
                n_eligible_cuts=int(np.isfinite(curve).sum()), F_like_max=f,
                left_column=physical(table, left)[0], left_line=physical(table, left)[1],
                right_column=physical(table, right)[0], right_line=physical(table, right)[1],
                cut_on_column_boundary=physical(table, left)[0] != physical(table, right)[0],
                missing_columns_in_bracket=json.dumps([c0 for c0 in range(physical(table, left)[0] + 1, physical(table, right)[0])]),
                n_components_before=int(cumulative[c - 1]), n_components_after=int(cumulative[-1] - cumulative[c - 1]),
                feature_dimensions=int(vectors[name].shape[1])))
            if window != 1:
                continue
            for i in range(len(curve)):
                lc, ll = physical(table, units['last_line'][i])
                rc, rl = physical(table, units['last_line'][i + 1])
                curves.append(dict(tag, feature=name, cut_index=i + 1, left_column=lc, left_line=ll, right_column=rc,
                                   right_line=rl, bridges_missing_columns=rc - lc > 1, eligible=bool(np.isfinite(curve[i])),
                                   F_like=curve[i], n_components_before=int(cumulative[i]),
                                   n_components_after=int(cumulative[-1] - cumulative[i])))
            for blocks, block_ids in (('columns', units['column']), ('sheets', sheet_of_column[units['column'] - 1])):
                test = base.block_permutation_test(units, block_ids, margin, f, n_perm, rng)
                null = test.pop('null_values')
                exceed = int((null >= f).sum())
                null_rows.append(pd.DataFrame(dict(tag, feature=name, blocks=blocks, permutation=np.arange(n_perm), max_F_like=null)))
                tests.append(dict(tag, feature=name, blocks=blocks, n_blocks=len(np.unique(block_ids)),
                                  observed_F_like_max=f, n_permutations=n_perm, n_exceedances=exceed,
                                  p_raw=(exceed + 1) / (n_perm + 1), null_95=test['null_95'], null_99=test['null_99']))
            by_components, by_lines = base.bootstrap_cuts(vectors[name], li, table, margin, n_boot, rng)
            for scheme, values in (('components_within_lines', by_components), ('lines_within_columns', by_lines)):
                frame = pd.DataFrame(dict(tag, feature=name, scheme=scheme, resample=np.arange(n_boot), left_global_line=values))
                frame['left_column'], frame['left_line'] = zip(*[physical(table, i) for i in values])
                boot_rows.append(frame)
                lo, hi = np.percentile(values, [2.5, 97.5]).astype(int)
                top = int(frame['left_column'].mode()[0])
                last_in_column = table.groupby('column')['line'].max()[frame['left_column']].values + 1
                boot_summary.append(dict(
                    tag, feature=name, scheme=scheme, n_resamples=n_boot,
                    from_column=physical(table, lo)[0], from_line=physical(table, lo)[1],
                    to_column=physical(table, hi)[0], to_line=physical(table, hi)[1],
                    most_frequent_column=top, share_in_that_column=float((frame['left_column'] == top).mean()),
                    share_on_a_column_boundary=float((frame['left_line'].values == last_in_column).mean())))

    # ---- held out: columns (core) and sheets (auxiliary), representation refitted in every fold
    data = dict(ids=np.where(used)[0], hog_raw=hog_raw[used], hog_normalized=hog_normalized[used], width=width,
                line_index=li, column=columns_used)
    held = {'column': v4.held_out_analysis(data, table, np.arange(1, max_column + 1), 'column', FEATURES, config['seed']),
            'sheet': v4.held_out_analysis(data, table, sheet_block, 'sheet', FEATURES, config['seed'])}

    line_counts = base.line_sums(width[:, None], li, n_lines)[1]
    metrics, by_block, folds, audit = [], [], [], []
    for scheme, result in held.items():
        for name in FEATURES:
            overall = result['accuracy'][result['accuracy']['feature'] == name]
            for row in overall.to_dict('records'):
                size = row['window_lines']
                sizes = [np.convolve(line_counts[table['column'].values == c], np.ones(size), 'valid')
                         for c in present if (table['column'].values == c).sum() >= size]
                sizes = np.concatenate(sizes) if sizes else np.array([np.nan])
                metrics.append(dict(tag, held_out_unit=scheme, feature=name, snippet_lines=size,
                                    n_correct=row['n_correct'], n_evaluated=row['n_evaluated'], n_ambiguous=row['n_ambiguous'],
                                    n_candidate_snippets=row['n_candidate_snippets'], n_columns_too_short=row['n_columns_too_short'],
                                    agreement=row['accuracy'], coverage=row['coverage'],
                                    mean_components_per_snippet=float(np.mean(sizes)), min_components_per_snippet=float(np.min(sizes))))
        by_block.append(result['by_column'].rename(columns={'accuracy': 'agreement', 'window_lines': 'snippet_lines', 'column': 'physical_column'})
                        .assign(held_out_unit=scheme, **tag))
        fold_table = result['folds'].assign(held_out_unit=scheme, **tag)
        for key in ('left_training_line', 'right_training_line'):
            fold_table[key.replace('_line', '_column')] = [physical(table, i)[0] for i in fold_table[key]]
        folds.append(fold_table)
        # audit: add the physical hold-out and a hash of the training component IDs of each fold
        audit_table = result['audit'].assign(held_out_unit=scheme, **tag)
        block_of = np.arange(1, max_column + 1) if scheme == 'column' else sheet_block
        references = {}
        for block in np.unique(block_of[present - 1]):
            held_columns = [int(c) for c in np.where(block_of == block)[0] + 1]
            training_ids = data['ids'][~np.isin(columns_used, held_columns)]
            references[f'{scheme} {int(block)}'] = (json.dumps(held_columns), sha256_bytes(training_ids.astype(np.int64).tobytes()),
                                                    len(training_ids))
        audit_table['held_out_physical_columns'] = audit_table['fold'].map(lambda f: references[f][0])
        audit_table['training_component_ids_sha256'] = audit_table['fold'].map(lambda f: references[f][1])
        audit_table['n_training_components'] = audit_table['fold'].map(lambda f: references[f][2])
        audit.append(audit_table)

    # ---- per-component and per-line tables
    components = letters[used].drop(columns=['cx', 'cy']).copy()
    components.insert(0, 'component_id', [f'{variant}:{i}' for i in np.where(used)[0]])
    components['global_line'] = li
    components['line'] = components['line'] + 1
    components['type_raw'], components['type_stroke_normalized'] = types_raw, types_normalized
    components = components.rename(columns={'column': 'physical_column'}).assign(**tag)
    width_sums = base.line_sums(width[:, None], li, n_lines)[0][:, 0]
    lines = pd.DataFrame(dict(tag, physical_column=table['column'], line=table['line'] + 1, global_line=np.arange(n_lines),
                              n_components=line_counts.astype(int),
                              stroke_width_rel=np.where(line_counts > 0, width_sums / np.maximum(line_counts, 1), np.nan)))
    for name in FEATURES:
        lines[f'column_held_out_score_{name}'] = held['column']['scores'][name]
        lines[f'sheet_held_out_score_{name}'] = held['sheet']['scores'][name]
    sheets = pd.DataFrame(dict(tag, sheet=np.arange(1, len(sheet_first_columns) + 1), first_column=sheet_first_columns,
                               last_column=list(np.array(sheet_first_columns[1:]) - 1) + [max_column]))
    sheets['available_columns'] = [json.dumps([int(c) for c in present if a <= c <= b]) for a, b in zip(sheets['first_column'], sheets['last_column'])]
    sheets['complete'] = [len(json.loads(a)) == b - f + 1 for a, f, b in zip(sheets['available_columns'], sheets['first_column'], sheets['last_column'])]

    return dict(curves=pd.DataFrame(curves), summary=pd.DataFrame(summary), null=pd.concat(null_rows, ignore_index=True),
                tests=pd.DataFrame(tests), boot=pd.concat(boot_rows, ignore_index=True), boot_summary=pd.DataFrame(boot_summary),
                metrics=pd.DataFrame(metrics), by_block=pd.concat(by_block, ignore_index=True), folds=pd.concat(folds, ignore_index=True),
                audit=pd.concat(audit, ignore_index=True), components=components, lines=lines, sheets=sheets,
                shape_vectors=dict(shape_raw=shape_raw.astype(np.float32), shape_stroke_normalized=shape_normalized.astype(np.float32)),
                table=table, present=present)


def holm(p):
    """Holm step-down adjusted p-values."""
    p = np.asarray(p, float)
    order = np.argsort(p)
    adjusted = np.empty(len(p))
    running = 0.0
    for rank, index in enumerate(order):
        running = max(running, (len(p) - rank) * p[index])
        adjusted[index] = min(1.0, running)
    return adjusted


# ==========================================
# Figures (missing physical columns appear as gaps)
# ==========================================
def position(column, line, lines_in_column):
    """x coordinate on a physical-column axis: column c spans [c, c + 1)."""
    return column + (line - 0.5) / lines_in_column


def with_gaps(x, y):
    """Insert NaN where consecutive points are more than one column apart, so lines break at missing columns."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    breaks = np.where(np.diff(x) > 1.0)[0] + 1
    return np.insert(x, breaks, np.nan), np.insert(y, breaks, np.nan)


def make_figures(plots_dir, results, sheet_first_columns):
    variants = list(results)

    def decorate(ax, present):
        for c in range(int(present.min()), int(present.max()) + 2):
            ax.axvline(c, color='C3' if c in sheet_first_columns else 'gray', linewidth=0.6 if c in sheet_first_columns else 0.2, alpha=0.5)
        for c in sorted(set(range(int(present.min()), int(present.max()) + 1)) - set(present)):
            ax.axvspan(c, c + 1, color='black', alpha=0.12)
        ax.set_xlim(present.min(), present.max() + 1)

    for kind in ('cut_curves', 'held_out_trajectories', 'bootstrap_distributions'):
        fig, axes = plt.subplots(len(FEATURES), len(variants), figsize=(8 * len(variants), 9), squeeze=False, sharex=True)
        for col, variant in enumerate(variants):
            r = results[variant]
            per_column = r['lines'].groupby('physical_column')['line'].max()
            for row, name in enumerate(FEATURES):
                ax = axes[row, col]
                if kind == 'cut_curves':
                    c = r['curves'][r['curves']['feature'] == name]
                    x = c['left_column'].values + c['left_line'].values / per_column[c['left_column']].values
                    ax.plot(*with_gaps(x, c['F_like'].values), linewidth=0.8)
                    t = r['tests'][(r['tests']['feature'] == name) & (r['tests']['blocks'] == 'columns')].iloc[0]
                    ax.axhline(t['null_95'], color='black', linestyle=':', linewidth=0.8)
                    ax.axhline(t['null_99'], color='black', linestyle='--', linewidth=0.8)
                    ax.set_ylabel(f'F-like, {name}', fontsize=8)
                elif kind == 'held_out_trajectories':
                    l = r['lines']
                    x = position(l['physical_column'].values, l['line'].values, per_column[l['physical_column']].values)
                    smooth = l.groupby('physical_column')[f'column_held_out_score_{name}'].transform(
                        lambda v: v.rolling(5, center=True, min_periods=1).mean()).values
                    ax.plot(*with_gaps(x, smooth), linewidth=0.6)
                    ax.axhline(0, color='black', linewidth=0.5)
                    ax.set_ylim(-4, 4)
                    ax.set_ylabel(f'held-out score, {name}', fontsize=8)
                else:
                    b = r['boot'][r['boot']['feature'] == name]
                    for scheme, colour in (('components_within_lines', 'C0'), ('lines_within_columns', 'C1')):
                        s = b[b['scheme'] == scheme]
                        x = position(s['left_column'].values, s['left_line'].values, per_column[s['left_column']].values)
                        ax.hist(x, bins=np.arange(r['present'].min(), r['present'].max() + 1.01, 0.2), alpha=0.6, color=colour, label=scheme)
                    ax.set_ylabel(f'resamples, {name}', fontsize=8)
                    if row == 0:
                        ax.legend(fontsize=7)
                decorate(ax, r['present'])
                if row == 0:
                    ax.set_title(f'{variant}: {kind.replace("_", " ")}', fontsize=10)
                if row == len(FEATURES) - 1:
                    ax.set_xlabel('physical column (grey bands = no image; red lines = sheet starts of the declared map)')
        fig.tight_layout()
        fig.savefig(os.path.join(plots_dir, f'{kind}.png'), dpi=130)
        plt.close(fig)

    fig, axes = plt.subplots(2, len(variants), figsize=(7 * len(variants), 8), squeeze=False, sharex=True)
    for col, variant in enumerate(variants):
        m = results[variant]['metrics']
        for row, scheme in enumerate(('column', 'sheet')):
            ax = axes[row, col]
            for name in FEATURES:
                s = m[(m['held_out_unit'] == scheme) & (m['feature'] == name)]
                ax.plot(s['snippet_lines'], s['agreement'], marker='o', label=f"{name} (coverage {s['coverage'].min():.0%}-{s['coverage'].max():.0%})")
            ax.set_ylim(0.4, 1)
            ax.set_ylabel('agreement among evaluated snippets')
            ax.set_title(f'{variant}: {scheme} held out', fontsize=10)
            ax.legend(fontsize=7)
        axes[1, col].set_xlabel('snippet length (lines)')
    fig.tight_layout()
    fig.savefig(os.path.join(plots_dir, 'snippet_agreement.png'), dpi=130)
    plt.close(fig)


# ==========================================
# Run
# ==========================================
def main(args):
    started_utc = time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())
    started = time.time()
    warnings.simplefilter('default')
    original_showwarning = warnings.showwarning

    def record_warning(message, category, filename, lineno, file=None, line=None):
        CAPTURED_WARNINGS.append(dict(category=category.__name__, message=str(message), where=f'{os.path.basename(filename)}:{lineno}'))
        original_showwarning(message, category, filename, lineno, file, line)
    warnings.showwarning = record_warning

    config = read_json(args.config)
    run_id = args.run_id
    out = lambda name: os.path.join(args.output_dir, name)
    plots_dir, overlay_dir = out('plots'), args.overlay_dir
    for d in (args.output_dir, plots_dir, overlay_dir):
        os.makedirs(d, exist_ok=True)
    timings, stage_start = [], [time.time()]

    def stage_done(name):
        timings.append(dict(stage=name, seconds=round(time.time() - stage_start[0], 1)))
        print(f"[{time.time() - started:6.0f}s] {name}", flush=True)
        stage_start[0] = time.time()

    n_perm = 200 if args.fast else config['resampling']['permutations']
    n_boot = 50 if args.fast else config['resampling']['bootstrap_resamples']
    sheet_first_columns = config['sheet_map']['first_columns']

    # ---- inventory
    manifest = inventory(args.images_dir, config, args.source_url)
    present_by_variant = {v: sorted(g['physical_column'].astype(int)) for v, g in manifest[manifest['variant'] != ''].groupby('variant')}
    all_ids = sorted(set(c for cols in present_by_variant.values() for c in cols))
    expected = list(range(1, max(max(all_ids), max(sheet_first_columns) + 1) + 1))
    inventory_notes = {v: dict(n_files=len(cols), missing_physical_columns=[c for c in expected if c not in cols],
                               repeated_physical_columns=sorted({c for c in cols if cols.count(c) > 1}))
                       for v, cols in present_by_variant.items()}
    stage_done(f"inventory: {len(manifest)} files; " + '; '.join(f"{v} {n['n_files']} columns, missing {n['missing_physical_columns']}"
                                                                 for v, n in inventory_notes.items()))

    # ---- preprocessing and segmentation QC
    pre, qc_tables = {}, []
    for variant in config['variants']:
        files = manifest[(manifest['variant'] == variant) & manifest['eligible']]
        pre[variant] = preprocess_variant(variant, files, args.images_dir, config, overlay_dir)
        qc = pre[variant]['qc']
        qc_tables.append(qc)
        failed = qc[~qc['eligible']]
        for r in failed.itertuples():
            manifest.loc[manifest['file'] == r.file, ['eligible', 'reason']] = [False, r.ineligibility_reason]
        manifest.loc[manifest['variant'] == variant, 'scale_k'] = pre[variant]['k']
        stage_done(f"{variant}: scale k = {pre[variant]['k']:.3f}; {int(qc['n_letter_sized'].sum())} letter-sized components, "
                   f"{int(qc['retained'].sum())} retained, {int(qc['n_lines'].sum())} lines; {int(qc['flagged'].sum())} columns flagged, "
                   f"{len(failed)} ineligible")
    qc = pd.concat(qc_tables, ignore_index=True).assign(run_id=run_id)
    qc.to_csv(out('segmentation_qc.csv'), index=False)
    manifest.assign(run_id=run_id).to_csv(out('input_manifest.csv'), index=False)
    if args.stage == 'preprocess':
        print("stopped after preprocessing (no scan computed)")
        return

    # ---- analysis
    results = {}
    for variant in config['variants']:
        results[variant] = analyse_variant(variant, pre[variant], config, sheet_first_columns, n_perm, n_boot, run_id)
        stage_done(f"{variant}: scans, permutation tests, bootstrap, held-out evaluation")

    # ---- multiple testing over the declared family
    tests = pd.concat([r['tests'] for r in results.values()], ignore_index=True)
    tests['p_holm'] = holm(tests['p_raw'].values)
    tests['family'] = f"{len(tests)} tests: {len(FEATURES)} features x {len(results)} variants x {tests['blocks'].nunique()} block schemes"
    tests['auxiliary'] = tests['blocks'] == 'sheets'

    # ---- tables
    join = lambda key: pd.concat([r[key] for r in results.values()], ignore_index=True)
    join('curves').to_csv(out('cut_curves.csv'), index=False)
    join('summary').to_csv(out('cut_summary.csv'), index=False)
    join('null').to_csv(out('permutation_null.csv'), index=False)
    tests.to_csv(out('permutation_tests.csv'), index=False)
    join('boot').to_csv(out('bootstrap_positions.csv'), index=False)
    join('boot_summary').to_csv(out('bootstrap_summary.csv'), index=False)
    join('metrics').to_csv(out('held_out_snippet_metrics.csv'), index=False)
    join('by_block').to_csv(out('held_out_snippet_metrics_by_column.csv'), index=False)
    join('folds').to_csv(out('held_out_folds.csv'), index=False)
    audit = join('audit')
    audit.to_csv(out('held_out_audit.csv'), index=False)
    join('components').to_csv(out('component_features.csv.gz'), index=False)
    join('lines').to_csv(out('line_features.csv'), index=False)
    join('sheets').to_csv(out('sheet_map_used.csv'), index=False)
    for variant, r in results.items():
        np.savez_compressed(out(f'component_shape_vectors_{variant}.npz'),
                            component_id=r['components']['component_id'].values.astype(str), **r['shape_vectors'])
    stage_done("tables")

    make_figures(plots_dir, results, sheet_first_columns)
    stage_done("figures")

    code_dir = os.path.dirname(os.path.abspath(__file__))
    usage = resource.getrusage(resource.RUSAGE_SELF)
    v4.write_json(out('run_metadata.json'), dict(
        run_id=run_id, started_utc=started_utc, finished_utc=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()),
        fast_mode=bool(args.fast), seed=config['seed'], command=' '.join(sys.argv),
        paths=dict(images_dir=os.path.abspath(args.images_dir), config=os.path.abspath(args.config),
                   output_dir=os.path.abspath(args.output_dir), overlay_dir=os.path.abspath(overlay_dir), code_dir=code_dir),
        source=dict(url=args.source_url, record='https://zenodo.org/records/4469996', doi='10.5281/zenodo.4469996'),
        config_sha256=sha256_bytes(read_bytes(args.config)),
        code_sha256={n: sha256_bytes(read_bytes(os.path.join(code_dir, n)))
                     for n in ('scroll.py', 'scroll_lines.py', 'scroll_lines_v4.py', 'zenodo_isaiah.py')},
        input_files_sha256=dict(zip(manifest['file'], manifest['file_sha256'])),
        inventory=inventory_notes,
        eligible_inputs={v: sorted(int(c) for c in results[v]['present']) for v in results},
        effective_settings=dict(permutations=n_perm, bootstrap_resamples=n_boot, features=list(FEATURES),
                                scale_k={v: pre[v]['k'] for v in pre}),
        analyses=dict(completed=['inventory', 'segmentation QC', 'cut curves', 'column-block permutation tests',
                                 'bootstrap (two schemes)', 'column-held-out trajectories and snippet agreement',
                                 'sheet-block permutation tests (auxiliary)', 'sheet-held-out snippet agreement (auxiliary)',
                                 'Holm adjustment'],
                      unavailable=[], not_part_of_this_run=['comparison with any other image source', 'cross-source transfer']),
        environment=dict(python=sys.version, executable=sys.executable, platform=platform.platform(),
                         cpu_count=os.cpu_count(), versions=dict(numpy=np.__version__, opencv=cv2.__version__, pandas=pd.__version__,
                                                                 scipy=scipy.__version__, scikit_image=skimage.__version__,
                                                                 scikit_learn=sklearn.__version__, matplotlib=matplotlib.__version__),
                         thread_pools=threadpool_info(), opencv_threads=cv2.getNumThreads(),
                         thread_environment={k: os.environ.get(k, 'unset') for k in
                                             ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS', 'NUMEXPR_NUM_THREADS')}),
        resources=dict(wall_seconds_internal=round(time.time() - started, 1), cpu_user_seconds=usage.ru_utime,
                       cpu_system_seconds=usage.ru_stime, peak_rss_kb=usage.ru_maxrss),
        feature_caches='disabled', cache_history=[], stage_timings=timings,
        warnings=dict(n=len(CAPTURED_WARNINGS), distinct=pd.DataFrame(CAPTURED_WARNINGS).drop_duplicates().to_dict('records')
                      if CAPTURED_WARNINGS else [])))
    print(f"[{time.time() - started:6.0f}s] done; {len(CAPTURED_WARNINGS)} warnings captured", flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--images-dir', required=True, help='folder with the extracted Zenodo PBM images')
    parser.add_argument('--config', required=True, help='frozen settings (config.json)')
    parser.add_argument('--output-dir', required=True, help='where result tables and figures are written')
    parser.add_argument('--overlay-dir', required=True, help='where segmentation overlays (which show source imagery) are written')
    parser.add_argument('--run-id', required=True)
    parser.add_argument('--source-url', default='https://zenodo.org/api/records/4469996/files/1QIsaa-data.tar.gz/content')
    parser.add_argument('--stage', choices=('preprocess', 'all'), default='all')
    parser.add_argument('--fast', action='store_true', help='few permutations and resamples; for code checks only')
    main(parser.parse_args())
