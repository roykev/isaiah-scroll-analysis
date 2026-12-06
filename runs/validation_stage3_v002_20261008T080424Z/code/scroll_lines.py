"""
Line-level unsupervised analysis of the Great Isaiah Scroll (1QIsa-a).

Implements docs/isaiah-scroll-line-level-spec-v3.md. The column-level baseline stays in scroll.py and is
imported from there; nothing here uses letter identities, writer labels or a known break location.
"""
import argparse
import json
import os
import time

import cv2
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.ndimage import gaussian_filter1d
from scipy.signal import find_peaks
from scipy.stats import mannwhitneyu
from skimage.morphology import skeletonize
from sklearn.cluster import MiniBatchKMeans
from sklearn.decomposition import PCA
from sklearn.metrics import silhouette_score

import scroll

SCROLL_IMAGE = "/home/roy/FS/Dropbox/WORK/Code/Python/scrolls/Great_Isaiah_Scroll.jpg"
COLUMNS_DIR = "extracted_columns"
OUTPUT_DIR = "line_level_output"

WINDOWS = (1, 2, 3, 5)
MIN_SIDE_COLUMNS = 6          # no cut is considered closer than this many columns to either end
LETTER_SIZE = dict(min_size=(5, 8), max_size=(45, 40), min_area=25, patch_size=32)


# ==========================================
# Step 1. Column ingestion & cleansing
# ==========================================
def extract_letters(image_path, threshold_c=12, ink_spread=0.0):
    """
    Letter-sized connected components of one column crop: a size-normalised patch for each, plus where it
    sits and how wide its stroke is. With the default arguments the patches equal scroll.extract_letter_patches.
    ink_spread > 0 blends the image with its grey-level erosion, which widens every stroke by a fraction of
    a pixel (used only by the thickness simulation).
    """
    img = cv2.imread(image_path, cv2.IMREAD_GRAYSCALE)
    height, width = img.shape

    parchment = (cv2.GaussianBlur(img, (0, 0), 15) > 90).astype(np.uint8)
    parchment = cv2.erode(parchment, np.ones((41, 41), np.uint8))

    if ink_spread > 0:
        img = cv2.addWeighted(img, 1 - ink_spread, cv2.erode(img, np.ones((3, 3), np.uint8)), ink_spread, 0)

    thresh = cv2.adaptiveThreshold(
        cv2.GaussianBlur(img, (3, 3), 0), 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
        cv2.THRESH_BINARY_INV, 25, threshold_c
    )
    thresh[parchment == 0] = 0
    n, cc_labels, stats, _ = cv2.connectedComponentsWithStats(thresh, connectivity=8)

    (min_w, min_h), (max_w, max_h) = LETTER_SIZE['min_size'], LETTER_SIZE['max_size']
    patch_size = LETTER_SIZE['patch_size']
    inner = patch_size - 8

    patches, rows = [], []
    for i in range(1, n):
        x, y, w, h, area = stats[i]
        if not (min_w <= w <= max_w and min_h <= h <= max_h and area >= LETTER_SIZE['min_area']):
            continue
        crop = (cc_labels[y:y + h, x:x + w] == i).astype(np.uint8)

        scale = inner / max(w, h)
        resized = cv2.resize(crop * 255, (max(1, round(w * scale)), max(1, round(h * scale))),
                             interpolation=cv2.INTER_AREA)
        patch = np.zeros((patch_size, patch_size), np.uint8)
        oy = (patch_size - resized.shape[0]) // 2
        ox = (patch_size - resized.shape[1]) // 2
        patch[oy:oy + resized.shape[0], ox:ox + resized.shape[1]] = resized
        patches.append(patch)

        # stroke width in source pixels: twice the distance-transform value along the skeleton
        distance = cv2.distanceTransform(cv2.copyMakeBorder(crop, 1, 1, 1, 1, cv2.BORDER_CONSTANT), cv2.DIST_L2, 5)
        on_skeleton = distance[1:-1, 1:-1][skeletonize(crop > 0)]
        rows.append(dict(
            x=x, y=y, w=w, h=h, area=area, cx=x + w / 2, cy=y + h / 2,
            touches_border=bool(x == 0 or x + w >= width),
            stroke_px=2 * on_skeleton.mean(), stroke_px_median=2 * np.median(on_skeleton),
        ))

    return np.array(patches), pd.DataFrame(rows), (height, width)


# ==========================================
# Step 2. Line segmentation
# ==========================================
def _row_profile(letters, height, shift=None):
    """Ink per image row, each letter spread evenly over the rows of its bounding box."""
    profile = np.zeros(height)
    shift = np.zeros(len(letters)) if shift is None else shift
    for y, h, area, s in zip(letters['y'].values, letters['h'].values, letters['area'].values, shift):
        top = int(np.clip(round(y - s), 0, height - 1))
        profile[top:top + h] += area / h
    return profile


def segment_lines(letters, height, width, n_strips=4, interlinear_fraction=0.35, min_letters_per_line=4,
                  min_ink_fraction=0.12):
    """
    Assigns every letter of one column to a text line.
    1. Line pitch from the autocorrelation of the row profile.
    2. Slant/curvature of the column: the row profiles of overlapping vertical strips are aligned to each
       other by cross-correlation, giving a vertical shift as a function of x.
    3. Line centres are the peaks of the straightened row profile; each letter goes to the nearest centre,
       and letters far from every centre are flagged as interlinear.
    """
    smooth = lambda p: gaussian_filter1d(p, 3)
    profile = smooth(_row_profile(letters, height))

    centred = profile - profile.mean()
    autocorr = np.correlate(centred, centred, mode='full')[len(centred) - 1:]
    lags, _ = find_peaks(autocorr[:80], distance=8)
    lags = lags[lags >= 20]
    pitch = float(lags[np.argmax(autocorr[lags])]) if len(lags) else 36.0

    # vertical shift of each strip relative to its left neighbour
    strip_width = width / (n_strips + 1) * 2
    strip_centres = np.linspace(strip_width / 2, width - strip_width / 2, n_strips)
    strip_profiles = [
        smooth(_row_profile(letters[np.abs(letters['cx'] - c) <= strip_width / 2], height)) for c in strip_centres
    ]
    max_lag = int(0.4 * pitch)
    shifts = [0.0]
    for left, right in zip(strip_profiles[:-1], strip_profiles[1:]):
        scores = [np.dot(left[max_lag:-max_lag], np.roll(right, -lag)[max_lag:-max_lag])
                  for lag in range(-max_lag, max_lag + 1)]
        shifts.append(shifts[-1] + (int(np.argmax(scores)) - max_lag))
    shifts = np.array(shifts) - np.mean(shifts)
    letter_shift = np.interp(letters['cx'].values, strip_centres, shifts)

    straight = smooth(_row_profile(letters, height, letter_shift))
    centres, _ = find_peaks(straight, distance=max(1, int(0.6 * pitch)),
                            prominence=0.15 * np.percentile(straight, 90))

    straight_cy = letters['cy'].values - letter_shift

    def assign(centres):
        nearest = np.abs(straight_cy[:, None] - centres[None, :]).argmin(axis=1)
        offset = np.abs(straight_cy - centres[nearest])
        return np.where(offset <= interlinear_fraction * pitch, nearest, -1)

    # short or faint lines give weak peaks: a group of unassigned letters that sits a full line away from
    # its neighbours is a line of its own (a group squeezed between two lines stays interlinear)
    line = assign(centres)
    leftover = smooth(_row_profile(letters[line < 0], height, letter_shift[line < 0]))
    extra, _ = find_peaks(leftover, distance=max(1, int(0.6 * pitch)))
    extra = [c for c in extra
             if np.abs(centres - c).min() >= 0.7 * pitch
             and ((line < 0) & (np.abs(straight_cy - c) <= 0.25 * pitch)).sum() >= min_letters_per_line]
    if extra:
        centres = np.sort(np.concatenate([centres, extra]))
        line = assign(centres)

    # a "line" made of a few scattered specks (margins, stains, blank parchment) is not text
    widths = letters['w'].values
    is_text = np.array([
        (line == k).sum() >= min_letters_per_line + 2 and widths[line == k].sum() >= min_ink_fraction * width
        for k in range(len(centres))
    ], dtype=bool)
    renumber = np.where(is_text, np.cumsum(is_text) - 1, -1)
    line = np.where(line >= 0, renumber[np.clip(line, 0, None)], -1)
    centres = centres[is_text]

    return line, centres, pitch, (strip_centres, shifts)


def save_line_overlay(image_path, letters, centres, slant, out_path):
    """Column image with the line paths and the letters coloured by line, for inspection by eye."""
    img = cv2.imread(image_path)
    strip_centres, shifts = slant
    palette = [(40, 40, 220), (220, 120, 30)]
    for _, r in letters.iterrows():
        colour = (0, 200, 0) if r['line'] < 0 else (150, 150, 150) if r['touches_border'] else palette[int(r['line']) % 2]
        cv2.rectangle(img, (int(r['x']), int(r['y'])), (int(r['x'] + r['w']), int(r['y'] + r['h'])), colour, 1)
    xs = np.arange(0, img.shape[1], 8)
    for k, centre in enumerate(centres):
        ys = centre + np.interp(xs, strip_centres, shifts)
        cv2.polylines(img, [np.stack([xs, ys], axis=1).astype(np.int32)], False, (0, 160, 255), 1)
        cv2.putText(img, str(k + 1), (2, int(ys[0]) + 4), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (0, 0, 255), 1)
    cv2.imwrite(out_path, img)


def load_scroll_letters(column_paths, cache_path=None, threshold_c=12, ink_spread=0.0, overlay_dir=None):
    """
    Steps 1-3 for a list of column crops: letters, their lines, and the per-letter features
    (raw HOG, thickness-free HOG, stroke width). Results are cached because the features take minutes.
    """
    if cache_path and os.path.exists(cache_path):
        cached = np.load(cache_path, allow_pickle=True)
        letters = pd.DataFrame({k: cached[k] for k in cached['meta_columns']})
        return letters, cached['patches'], cached['hog_raw'], cached['hog_thin'], json.loads(str(cached['columns_info']))

    all_patches, frames, columns_info = [], [], []
    for path in column_paths:
        column = int(os.path.basename(path).split('_')[1].split('.')[0])
        patches, letters, (height, width) = extract_letters(path, threshold_c, ink_spread)
        line, centres, pitch, slant = segment_lines(letters, height, width)
        letters['line'] = line
        letters['column'] = column
        if overlay_dir:
            save_line_overlay(path, letters, centres, slant, os.path.join(overlay_dir, f"col_{column:02d}.png"))
        all_patches.append(patches)
        frames.append(letters)
        columns_info.append(dict(
            column=column, height=height, width=width, n_lines=len(centres), pitch=pitch,
            line_centres=[int(c) for c in centres], slant_x=[float(v) for v in slant[0]],
            slant_shift=[float(v) for v in slant[1]],
        ))

    letters = pd.concat(frames, ignore_index=True)
    patches = np.concatenate(all_patches)
    hog_raw = scroll.compute_hog_features(patches)
    thinned, relative_width = scroll.thin_patches(patches)
    hog_thin = scroll.compute_hog_features(thinned)
    letters['stroke_rel'] = relative_width

    if cache_path:
        np.savez_compressed(cache_path, patches=patches, hog_raw=hog_raw, hog_thin=hog_thin,
                            meta_columns=np.array(letters.columns), columns_info=json.dumps(columns_info),
                            **{k: letters[k].values for k in letters.columns})
    return letters, patches, hog_raw, hog_thin, columns_info


def index_lines(letters):
    """
    Global reading-order index of every text line, and for each letter the index of its line
    (-1 for letters left out of the analysis: interlinear, speck lines, or clipped at the crop border).
    """
    used = (letters['line'] >= 0) & ~letters['touches_border'].astype(bool)
    table = (letters[letters['line'] >= 0][['column', 'line']].drop_duplicates()
             .sort_values(['column', 'line']).reset_index(drop=True))
    lookup = {(c, l): i for i, (c, l) in enumerate(zip(table['column'], table['line']))}
    line_index = np.array([lookup[(c, l)] if u else -1
                           for c, l, u in zip(letters['column'], letters['line'], used)])
    return line_index, table


# ==========================================
# Step 4. Letter types and unit vectors
# ==========================================
def fit_letter_model(features, n_types=30, seed=0, variance=0.8, whiten=True):
    """k-means letter types, then PCA (whitened) of each letter's deviation from its type centre."""
    kmeans = MiniBatchKMeans(n_types, random_state=seed, n_init=3, batch_size=4096).fit(features)
    types = kmeans.predict(features)
    pca = PCA(n_components=variance, whiten=whiten, random_state=seed).fit(features - kmeans.cluster_centers_[types])
    share = np.bincount(types, minlength=n_types) / len(types)
    return dict(kmeans=kmeans, pca=pca, share=share)


def apply_letter_model(features, model):
    """
    Returns for every letter: its type, its frequency-free shape vector, and the shape vector joined with
    a standardised type indicator (which adds letter frequencies, and with them spelling).
    """
    types = model['kmeans'].predict(features)
    shape = model['pca'].transform(features - model['kmeans'].cluster_centers_[types])
    share = model['share']
    indicator = (np.eye(len(share))[types] - share) / np.sqrt(share * (1 - share) + 1e-9)
    return types, shape, np.hstack([shape, indicator])


def line_sums(vectors, line_index, n_lines):
    """Sum of the letter vectors and number of letters in every line."""
    sums = np.stack([np.bincount(line_index, weights=vectors[:, j], minlength=n_lines)
                     for j in range(vectors.shape[1])], axis=1)
    return sums, np.bincount(line_index, minlength=n_lines).astype(float)


def make_units(sums, counts, line_table, window=1):
    """Groups consecutive lines of a column into non-overlapping units of `window` lines; drops empty units."""
    key = line_table['column'].values * 1000 + line_table['line'].values // window
    _, unit_of_line = np.unique(key, return_inverse=True)
    n_units = unit_of_line.max() + 1
    unit_sums = np.stack([np.bincount(unit_of_line, weights=sums[:, j], minlength=n_units)
                          for j in range(sums.shape[1])], axis=1)
    unit_counts = np.bincount(unit_of_line, weights=counts, minlength=n_units)
    last_line = np.zeros(n_units, int)
    last_line[unit_of_line] = np.arange(len(unit_of_line))   # global index of the last line in each unit
    keep = unit_counts > 0
    return dict(sums=unit_sums[keep], counts=unit_counts[keep],
                column=line_table['column'].values[last_line][keep], last_line=last_line[keep])


# ==========================================
# Step 5. Cut scan
# ==========================================
def cut_scan(sums, counts, margin):
    """
    F(c) for every cut after unit c-1 (c units before the cut), as an array indexed by c-1.
    Between-part difference of the weighted means, scaled by nA*nB/(nA+nB), over the pooled
    within-part variation. Cuts closer than `margin` units to either end are NaN.
    """
    n = len(counts)
    cum_sums, cum_counts = np.cumsum(sums, axis=0), np.cumsum(counts)
    spread = np.sum((sums ** 2).sum(axis=1) / counts)                # sum of n_i * |z_i|^2
    n_a, s_a = cum_counts[:-1], cum_sums[:-1]
    n_b, s_b = cum_counts[-1] - n_a, cum_sums[-1] - s_a
    between = n_a * n_b / (n_a + n_b) * ((s_a / n_a[:, None] - s_b / n_b[:, None]) ** 2).sum(axis=1)
    within = spread - (s_a ** 2).sum(axis=1) / n_a - (s_b ** 2).sum(axis=1) / n_b
    f = between / (within / (n - 2))
    f[:margin - 1] = np.nan
    f[n - margin:] = np.nan
    return f


def strongest_cut(units, margin):
    f = cut_scan(units['sums'], units['counts'], margin)
    c = int(np.nanargmax(f)) + 1
    return c, float(f[c - 1]), f


def margin_for(units, min_side_columns=MIN_SIDE_COLUMNS):
    return max(2, round(len(units['counts']) * min_side_columns / len(np.unique(units['column']))))


def describe_cut(units, c, line_table):
    """Where a cut falls: the last line before it, and whether that is the last line of its column."""
    last = int(units['last_line'][c - 1])
    column, line = int(line_table['column'][last]), int(line_table['line'][last])
    lines_in_column = int(line_table['line'][line_table['column'] == column].max()) + 1
    return dict(units_before=c, after_global_line=last, after_column=column, after_line=line + 1,
                lines_in_column=lines_in_column, on_column_boundary=bool(line + 1 >= lines_in_column))


def block_permutation_test(units, blocks, margin, observed, n_perm, rng):
    """Permutes whole blocks of units (columns or sheets), keeping the order inside each block."""
    groups = [np.where(blocks == b)[0] for b in np.unique(blocks)]
    null = np.empty(n_perm)
    for m in range(n_perm):
        order = np.concatenate([groups[g] for g in rng.permutation(len(groups))])
        null[m] = np.nanmax(cut_scan(units['sums'][order], units['counts'][order], margin))
    return dict(p=float((1 + (null >= observed).sum()) / (n_perm + 1)), n_perm=n_perm, observed=float(observed),
                null_values=null, null_95=float(np.percentile(null, 95)), null_99=float(np.percentile(null, 99)),
                null_max=float(null.max()))


def bootstrap_cuts(vectors, line_index, line_table, margin, n_boot, rng):
    """
    Order-preserving bootstrap of the strongest cut at single-line resolution.
    letters: resample the letters inside every line.  lines: resample the lines inside every column.
    """
    n_lines = len(line_table)
    order = np.argsort(line_index, kind='stable')
    li, v = line_index[order], vectors[order]
    per_line = np.bincount(li, minlength=n_lines)
    starts = np.cumsum(per_line) - per_line

    sums, counts = line_sums(vectors, line_index, n_lines)
    units = make_units(sums, counts, line_table)
    column_groups = [np.where(units['column'] == c)[0] for c in np.unique(units['column'])]

    by_letters, by_lines = [], []
    for _ in range(n_boot):
        pick = starts[li] + (rng.random(len(li)) * per_line[li]).astype(int)
        s, n = line_sums(v[pick], li, n_lines)
        boot = make_units(s, n, line_table)
        by_letters.append(boot['last_line'][strongest_cut(boot, margin)[0] - 1])

        idx = np.concatenate([np.sort(rng.choice(g, len(g))) for g in column_groups])
        f = cut_scan(units['sums'][idx], units['counts'][idx], margin)
        by_lines.append(units['last_line'][idx][int(np.nanargmax(f))])
    return np.array(by_letters), np.array(by_lines)


def summarise_bootstrap(last_lines, line_table):
    lo, hi = np.percentile(last_lines, [2.5, 97.5]).astype(int)
    column = line_table['column'].values[last_lines]
    line = line_table['line'].values[last_lines]
    lines_in_column = line_table.groupby('column')['line'].max()[column].values
    where = lambda i: f"column {int(line_table['column'][i])}, line {int(line_table['line'][i]) + 1}"
    top_column = int(np.bincount(column).argmax())
    return dict(interval_95=[where(lo), where(hi)], interval_95_global_lines=[int(lo), int(hi)],
                share_on_a_column_boundary=float((line >= lines_in_column).mean()),
                most_frequent_column=top_column, share_in_that_column=float((column == top_column).mean()))


def cross_fitted_axis(units, margin):
    """
    Score of every unit on the axis between the two parts, where the axis (and the cut that defines the
    parts) is estimated without the unit's own column. About -1 is typical of the first part, +1 of the second.
    Also returns, per column, the cut found without it and which side the column then lies on.
    """
    z = units['sums'] / units['counts'][:, None]
    scores = np.full(len(z), np.nan)
    info = {}
    full_cut = strongest_cut(units, margin)[0]
    for column in np.unique(units['column']):
        rest = units['column'] != column
        sub = dict(sums=units['sums'][rest], counts=units['counts'][rest])
        sub_margin = max(2, round(margin * rest.sum() / len(rest)))
        c = strongest_cut(sub, sub_margin)[0]
        mean_a = sub['sums'][:c].sum(axis=0) / sub['counts'][:c].sum()
        mean_b = sub['sums'][c:].sum(axis=0) / sub['counts'][c:].sum()
        axis = mean_b - mean_a
        scores[~rest] = 2 * ((z[~rest] - (mean_a + mean_b) / 2) @ axis) / (axis @ axis)
        before = int(np.where(~rest)[0][0])                 # units ahead of this column
        side = 'B' if before > c else 'A' if before < c else ('B' if before >= full_cut else 'A')
        info[int(column)] = dict(side=side, cut_without_column=int(c))
    return scores, info


def window_accuracy(scores, counts, units_column, sides, sizes=(1, 2, 3, 5, 10)):
    """Share of contiguous windows of n lines whose mean score falls on the side of their column."""
    result, per_column = {}, {}
    for size in sizes:
        hits, total = 0, 0
        for column in np.unique(units_column):
            idx = np.where(units_column == column)[0]
            if len(idx) < size:
                continue
            weighted = np.convolve(scores[idx] * counts[idx], np.ones(size), 'valid')
            weight = np.convolve(counts[idx], np.ones(size), 'valid')
            correct = ((weighted / weight) > 0) == (sides[int(column)]['side'] == 'B')
            hits, total = hits + correct.sum(), total + len(correct)
            per_column.setdefault(int(column), {})[size] = float(correct.mean())
        result[size] = float(hits / total)
    return result, per_column


# ==========================================
# Section 2.3. Step, slope, or several breaks
# ==========================================
def fit_change_models(y, column_starts, margin):
    """
    Least-squares fits of a series along the lines: constant, straight trend, one step, one ramp
    (flat - linear - flat) and step plus ramp. Ramp ends and the step in the combined model are
    restricted to column starts. BIC = n ln(RSS/n) + k ln(n), counting locations as parameters.
    """
    n = len(y)
    t = np.arange(n)
    bic = lambda rss, k: float(n * np.log(rss / n) + k * np.log(n))

    def rss_of(columns):
        design = np.column_stack([np.ones(n)] + columns)
        coef = np.linalg.lstsq(design, y, rcond=None)[0]
        return float(((y - design @ coef) ** 2).sum()), coef

    models = {}
    rss, _ = rss_of([])
    models['constant'] = dict(bic=bic(rss, 1))
    rss, coef = rss_of([t])
    models['trend'] = dict(bic=bic(rss, 2), slope_per_line=float(coef[1]))

    cum, cum2 = np.cumsum(y), np.cumsum(y ** 2)
    c = np.arange(margin, n - margin)
    step_rss = (cum2[c - 1] - cum[c - 1] ** 2 / c) + (cum2[-1] - cum2[c - 1] - (cum[-1] - cum[c - 1]) ** 2 / (n - c))
    best = int(c[np.argmin(step_rss)])
    models['step'] = dict(bic=bic(float(step_rss.min()), 3), at_line=best,
                          jump=float(y[best:].mean() - y[:best].mean()))

    starts = [s for s in column_starts if margin // 2 <= s <= n - margin // 2]
    best_ramp, best_both = (np.inf,), (np.inf,)
    for i, a in enumerate(starts):
        for b in starts[i + 1:]:
            ramp = np.clip((t - a) / (b - a), 0, 1)
            rss, coef = rss_of([ramp])
            if rss < best_ramp[0]:
                best_ramp = (rss, a, b, coef[1])
    models['ramp'] = dict(bic=bic(best_ramp[0], 4), from_line=int(best_ramp[1]), to_line=int(best_ramp[2]),
                          rise=float(best_ramp[3]))
    # step + ramp: coarse grid of ramp ends (every other column start) to keep the search small
    coarse = starts[::2]
    for i, a in enumerate(coarse):
        for b in coarse[i + 1:]:
            ramp = np.clip((t - a) / (b - a), 0, 1)
            for s in starts:
                rss, coef = rss_of([ramp, (t >= s).astype(float)])
                if rss < best_both[0]:
                    best_both = (rss, a, b, s, coef[1], coef[2])
    models['step_plus_ramp'] = dict(bic=bic(best_both[0], 6), ramp_from_line=int(best_both[1]),
                                    ramp_to_line=int(best_both[2]), step_at_line=int(best_both[3]),
                                    rise=float(best_both[4]), jump=float(best_both[5]))
    return models


def further_cuts(units, line_table, n_perm, rng, alpha=0.01, max_depth=2, min_columns=12):
    """Binary segmentation: scan again inside each part, while a column-block permutation test supports a cut."""
    found = []

    def recurse(lo, hi, depth):
        columns = np.unique(units['column'][lo:hi])
        if depth > max_depth or len(columns) < min_columns:
            return
        seg = dict(sums=units['sums'][lo:hi], counts=units['counts'][lo:hi], column=units['column'][lo:hi],
                   last_line=units['last_line'][lo:hi])
        margin = margin_for(seg, 3)
        c, f, _ = strongest_cut(seg, margin)
        test = block_permutation_test(seg, seg['column'], margin, f, n_perm, rng)
        entry = dict(segment_columns=[int(columns[0]), int(columns[-1])], F=f, p=test['p'],
                     **describe_cut(seg, c, line_table))
        found.append(entry)
        if test['p'] < alpha:
            recurse(lo, lo + c, depth + 1)
            recurse(lo + c, hi, depth + 1)

    recurse(0, len(units['counts']), 0)
    return found


# ==========================================
# Stage 0. Column-level baseline (regression check)
# ==========================================
BASELINE_EXPECTED = dict(letters=50834, silhouette=0.072, loo_ari=0.68, half_ari=0.43,
                         shape_cut_after_column=27, held_out_correct=53, held_out_correct_thinned=46)


def baseline_check(letters, hog_raw, hog_thin):
    """Re-runs the column-level analysis of scroll.py on the same letters and compares with its recorded results."""
    pages = letters['column'].values - 1
    n_pages = pages.max() + 1
    signatures, hist, _ = scroll.compute_page_signatures(hog_raw, pages, n_pages)
    groups = scroll.cluster_pages(signatures)
    loo_ari, half_ari, _, _ = scroll.clustering_stability(hist, groups)
    got = dict(letters=len(letters), silhouette=round(float(silhouette_score(signatures, groups)), 3),
               loo_ari=round(float(loo_ari.mean()), 2), half_ari=round(float(half_ari.mean()), 2),
               two_group_split=''.join(map(str, groups)))
    for name, features in (('', hog_raw), ('_thinned', hog_thin)):
        _, profiles = scroll.letter_shape_profiles(features, pages, n_pages)
        cuts, f_scores, correct = scroll.shape_cut_scan(profiles, n_pages)
        best = int(np.argmax(f_scores.mean(axis=0)))
        got[f'shape_cut_after_column{name}'] = int(cuts[best])
        got[f'held_out_correct{name}'] = int(correct[best])
    tolerance = dict(silhouette=0.005, loo_ari=0.02, half_ari=0.03)
    matches = {k: bool(abs(got[k] - v) <= tolerance.get(k, 0)) for k, v in BASELINE_EXPECTED.items()}
    return dict(expected=BASELINE_EXPECTED, got=got, matches=matches, all_match=all(matches.values()))


# ==========================================
# Sections 2.4 - 2.6. Seams, controls, held-out localisation
# ==========================================
def seam_comparison(vectors, columns, highlight):
    """
    Distance between the mean shape vectors of neighbouring columns: across a sheet seam against within a
    sheet. `highlight` lists the first column of the pairs whose rank is reported (the pairs around the cut).
    """
    ids = np.unique(columns)
    means = np.array([vectors[columns == c].mean(axis=0) for c in ids])
    distance = np.linalg.norm(means[1:] - means[:-1], axis=1)
    first = ids[:-1]                                       # pair (c, c+1) is labelled by c
    is_seam = np.isin(first + 1, scroll.SHEET_FIRST_COLUMNS)
    is_highlight = np.isin(first, highlight)
    across, within = distance[is_seam & ~is_highlight], distance[~is_seam & ~is_highlight]
    order = np.argsort(-distance)
    return dict(
        distance={f"{int(c)}|{int(c) + 1}": float(d) for c, d in zip(first, distance)},
        seams_after_columns=[int(c) for c in first[is_seam]],
        median_across_seams=float(np.median(across)), median_within_sheet=float(np.median(within)),
        n_across=len(across), n_within=len(within),
        mann_whitney_p=float(mannwhitneyu(across, within, alternative='greater').pvalue),
        highlighted={f"{int(c)}|{int(c) + 1}": dict(
            distance=float(distance[first == c][0]), is_seam=bool(is_seam[first == c][0]),
            rank_among_all=int((distance > distance[first == c][0]).sum()) + 1,
            rank_among_seams=int((distance[is_seam] > distance[first == c][0]).sum()) + 1) for c in highlight},
        n_pairs=len(distance), n_seams=int(is_seam.sum()),
        largest_pairs=[f"{int(first[i])}|{int(first[i]) + 1}" for i in order[:6]],
    )


def scan_feature_sets(letters, hog_raw, hog_thin, min_side_columns, n_perm, rng, seed=0):
    """Line-level cut scan for stroke width, raw shape and thickness-free shape on one set of letters."""
    line_index, table = index_lines(letters)
    used = line_index >= 0
    width = letters['stroke_rel'].values[used]
    sets = {'stroke_width': ((width - width.mean()) / width.std())[:, None]}
    for name, features in (('shape_raw', hog_raw), ('shape_thin', hog_thin)):
        sets[name] = apply_letter_model(features[used], fit_letter_model(features[used], seed=seed))[1]
    out = {}
    for name, vectors in sets.items():
        units = make_units(*line_sums(vectors, line_index[used], len(table)), table)
        margin = margin_for(units, min_side_columns)
        c, f, curve = strongest_cut(units, margin)
        test = block_permutation_test(units, units['column'], margin, f, n_perm, rng)
        out[name] = dict(F=f, p_columns=test['p'], null_95=test['null_95'], curve=curve, units=units,
                         table=table, **describe_cut(units, c, table))
    return out


def f_at_column_boundary(result, column):
    """Scan value for the cut that falls right after the last line of `column`."""
    units = result['units']
    c = int((units['column'] <= column).sum())
    return float(result['curve'][c - 1])


def thickness_simulation(column_paths, letters, hog_raw, hog_thin, cut_column, target_ratio, rng, n_perm, cache_dir):
    """
    Inside each part of the scroll (where no break was found), the ink of one contiguous half is made
    bolder by re-extracting its letters with (i) a lower binarisation threshold, which mimics darker ink,
    or (ii) a sub-pixel spread of the ink, which mimics a broader stroke. The strength is calibrated to
    come as close as it can to the stroke-width ratio observed across the real cut.
    Reports whether the pipeline then finds a "break" at the artificial boundary.
    """
    all_columns = sorted(letters['column'].unique())
    parts = {'first_part': [c for c in all_columns if c <= cut_column],
             'second_part': [c for c in all_columns if c > cut_column]}
    path_of = {int(os.path.basename(p).split('_')[1].split('.')[0]): p for p in column_paths}
    candidates = {'threshold': [dict(threshold_c=c) for c in (11, 10, 9, 8, 7, 6)],
                  'ink_spread': [dict(ink_spread=a) for a in (0.05, 0.1, 0.15, 0.2, 0.3, 0.4, 0.5)]}
    results = {}

    for part_name, columns in parts.items():
        half = len(columns) // 2
        modified = columns[:half] if part_name == 'first_part' else columns[half:]
        boundary = modified[-1] if part_name == 'first_part' else modified[0] - 1
        in_part = letters['column'].isin(columns).values
        before = scan_feature_sets(letters[in_part].reset_index(drop=True), hog_raw[in_part], hog_thin[in_part],
                                   3, n_perm, rng)
        original_width = letters['stroke_rel'][letters['column'].isin(modified[:4])].mean()

        for method, options in candidates.items():
            # calibrate on four columns
            ratios = []
            for kwargs in options:
                widths = np.concatenate([scroll.thin_patches(extract_letters(path_of[c], **kwargs)[0])[1]
                                         for c in modified[:4]])
                ratios.append(widths.mean() / original_width)
            kwargs = options[int(np.argmin(np.abs(np.array(ratios) - target_ratio)))]
            tag = '_'.join(f"{k}{v}" for k, v in kwargs.items())
            mod_letters, _, mod_raw, mod_thin, _ = load_scroll_letters(
                [path_of[c] for c in modified], os.path.join(cache_dir, f"sim_{part_name}_{tag}.npz"), **kwargs)
            keep = in_part & ~letters['column'].isin(modified).values
            sim_letters = pd.concat([letters[keep], mod_letters], ignore_index=True)
            order = np.argsort(sim_letters['column'].values, kind='stable')
            sim_letters = sim_letters.iloc[order].reset_index(drop=True)
            sim_raw = np.concatenate([hog_raw[keep], mod_raw])[order]
            sim_thin = np.concatenate([hog_thin[keep], mod_thin])[order]
            after = scan_feature_sets(sim_letters, sim_raw, sim_thin, 3, n_perm, rng)

            achieved = mod_letters['stroke_rel'].mean() / letters['stroke_rel'][letters['column'].isin(modified)].mean()
            entry = dict(columns=[columns[0], columns[-1]], modified_columns=[modified[0], modified[-1]],
                         artificial_boundary_after_column=boundary, setting=kwargs,
                         stroke_width_ratio_achieved=float(achieved), stroke_width_ratio_target=float(target_ratio))
            for name in after:
                entry[name] = dict(
                    F_at_boundary_before=f_at_column_boundary(before[name], boundary),
                    F_at_boundary_after=f_at_column_boundary(after[name], boundary),
                    strongest_cut_before=f"column {before[name]['after_column']}, line {before[name]['after_line']}",
                    strongest_cut_after=f"column {after[name]['after_column']}, line {after[name]['after_line']}",
                    F_max_before=before[name]['F'], F_max_after=after[name]['F'],
                    p_columns_before=before[name]['p_columns'], p_columns_after=after[name]['p_columns'],
                    null_95_after=after[name]['null_95'],
                )
            results[f"{part_name}/{method}"] = entry

    # the real cut on a stretch of comparable length, for scale
    span = len(parts['first_part']) // 2
    around = [c for c in all_columns if cut_column - span < c <= cut_column + span]
    mask = letters['column'].isin(around).values
    real = scan_feature_sets(letters[mask].reset_index(drop=True), hog_raw[mask], hog_thin[mask], 3, n_perm, rng)
    results['real_cut_reference'] = dict(columns=[around[0], around[-1]], **{
        name: dict(F_at_boundary=f_at_column_boundary(real[name], cut_column), F_max=real[name]['F'],
                   strongest_cut=f"column {real[name]['after_column']}, line {real[name]['after_line']}",
                   p_columns=real[name]['p_columns']) for name in real})
    return results


def snippet_localisation(letters, features, line_index, table, sizes=(1, 2, 3, 5, 10), seed=0):
    """
    Leave-one-sheet-out. Without the sheet: rebuild the letter model, re-estimate the cut and the two part
    means. Then place every contiguous snippet of the held-out sheet on the nearer side. A snippet's
    "correct" side is where its sheet lies relative to the cut estimated without it.
    """
    used = line_index >= 0
    columns = letters['column'].values
    sheet_starts = list(scroll.SHEET_FIRST_COLUMNS) + [columns.max() + 1]
    n_lines = len(table)
    hits = {name: {s: [0, 0] for s in sizes} for name in ('shape', 'shape_plus_frequency')}
    per_column = {}
    full_model = fit_letter_model(features[used], seed=seed)
    full_units = make_units(*line_sums(apply_letter_model(features[used], full_model)[1], line_index[used], n_lines), table)
    full_cut_line = full_units['last_line'][strongest_cut(full_units, margin_for(full_units))[0] - 1]

    for first, nxt in zip(sheet_starts[:-1], sheet_starts[1:]):
        held = used & (columns >= first) & (columns < nxt)
        train = used & ~held
        model = fit_letter_model(features[train], seed=seed)
        _, train_shape, train_both = apply_letter_model(features[train], model)
        _, held_shape, held_both = apply_letter_model(features[held], model)
        train_table_mask = ~table['column'].between(first, nxt - 1).values
        for name, tr, he in (('shape', train_shape, held_shape), ('shape_plus_frequency', train_both, held_both)):
            sums, counts = line_sums(tr, line_index[train], n_lines)
            units = make_units(sums, counts, table)
            units = {k: v[np.isin(units['last_line'], np.where(train_table_mask)[0])] for k, v in units.items()}
            c = strongest_cut(units, margin_for(units))[0]
            mean_a = units['sums'][:c].sum(axis=0) / units['counts'][:c].sum()
            mean_b = units['sums'][c:].sum(axis=0) / units['counts'][c:].sum()
            axis = mean_b - mean_a
            cut_line = units['last_line'][c - 1]
            sheet_lines = np.where(~train_table_mask)[0]
            if sheet_lines[0] > cut_line + 1 or (sheet_lines[0] == cut_line + 1 and sheet_lines[0] > full_cut_line):
                side_b = True
            elif sheet_lines[-1] < cut_line:
                side_b = False
            else:
                side_b = bool(sheet_lines[0] > full_cut_line)
            h_sums, h_counts = line_sums(he, line_index[held], n_lines)
            for column in range(first, nxt):
                idx = np.where((table['column'].values == column) & (h_counts > 0))[0]
                score = ((h_sums[idx] / h_counts[idx, None]) - (mean_a + mean_b) / 2) @ axis
                for size in sizes:
                    if len(idx) < size:
                        continue
                    weighted = np.convolve(score * h_counts[idx], np.ones(size), 'valid')
                    correct = (weighted > 0) == side_b
                    hits[name][size][0] += int(correct.sum())
                    hits[name][size][1] += len(correct)
                    if name == 'shape':
                        per_column.setdefault(column, {})[size] = float(correct.mean())
    accuracy = {name: {s: h[0] / h[1] for s, h in by_size.items()} for name, by_size in hits.items()}
    return dict(accuracy=accuracy, per_column=per_column)


# ==========================================
# Plots
# ==========================================
def _mark_columns(ax, table, cut_column=None, every=3):
    starts = np.where(np.diff(table['column'].values) > 0)[0] + 1
    columns = table['column'].values[starts]
    for s, c in zip(starts, columns):
        seam = c in scroll.SHEET_FIRST_COLUMNS
        ax.axvline(s, color='C3' if seam else 'gray', linewidth=0.7 if seam else 0.3, alpha=0.6 if seam else 0.4)
    shown = [0] + list(starts[every - 1::every])
    ax.set_xticks(shown)
    ax.set_xticklabels([str(table['column'].values[s]) for s in shown], fontsize=7)
    ax.set_xlim(0, len(table))


def rolling(values, weights, size, how='mean'):
    out = np.full(len(values), np.nan)
    half = size // 2
    for i in range(len(values)):
        lo, hi = max(0, i - half), min(len(values), i + half + 1)
        v, w = values[lo:hi], weights[lo:hi]
        if w.sum() > 0:
            mean = np.average(v, weights=w)
            out[i] = mean if how == 'mean' else np.average((v - mean) ** 2, weights=w)
    return out


def model_curve(name, model, y, n):
    t = np.arange(n)
    if name == 'step':
        cols = [(t >= model['at_line']).astype(float)]
    elif name == 'ramp':
        cols = [np.clip((t - model['from_line']) / (model['to_line'] - model['from_line']), 0, 1)]
    elif name == 'step_plus_ramp':
        cols = [np.clip((t - model['ramp_from_line']) / (model['ramp_to_line'] - model['ramp_from_line']), 0, 1),
                (t >= model['step_at_line']).astype(float)]
    else:
        cols = [t] if name == 'trend' else []
    design = np.column_stack([np.ones(n)] + cols)
    return design @ np.linalg.lstsq(design, y, rcond=None)[0]


# ==========================================
# Result tables
# ==========================================
FILE_DESCRIPTIONS = {
    'summary.json': "Headline numbers of the line-level analysis, one entry per feature set plus controls.",
    'baseline_check.json': "Column-level results recomputed by this script, compared with the values recorded from scroll.py.",
    'cut_scan_results.json': "Full nested results: per feature the cut by window, permutation tests, bootstrap summaries, change models, further cuts, window accuracy; plus dropout, snippets and the scan curves.",
    'controls.json': "Seam comparison and thickness-only simulation, nested.",
    'line_segmentation_metadata.json': "Per column: size, line count, line pitch, line centres and slant; every line with its global index; components left outside text lines.",
    'letter_features.csv.gz': "One row per letter used: position, size, column, line, global line, stroke width (relative and in pixels), letter type (raw and thinned).",
    'letter_vectors.npz': "Frequency-free shape vector of every letter used (raw and thinned), with its global line index.",
    'line_features.csv': "One row per text line: column, line, letters, relative stroke width, and score on the cross-fitted axis (raw and thinned shape).",
    'column_summary.csv': "One row per column: sheet, lines, letters, stroke width, mean axis scores, side given by the cut found without the column, and accuracy of windows and held-out snippets by length.",
    'cut_scan_curves.csv': "Scan value F for a cut after every line, for each feature set (single-line units).",
    'cut_by_window.csv': "Strongest cut for each feature set and unit size (1, 2, 3, 5 lines).",
    'permutation_tests.csv': "Block permutation tests (columns and sheets as blocks): observed maximum, p, and percentiles of the null maximum.",
    'permutation_null.csv': "Maximum scan value in every permutation, for each feature set and block type.",
    'bootstrap_cuts.csv': "Location of the strongest cut in every bootstrap resample, for each feature set and resampling scheme.",
    'bootstrap_summary.csv': "95% interval of the strongest cut and how concentrated the resamples are.",
    'window_accuracy.csv': "Share of contiguous windows of n lines falling on the side of their column (cut and axis estimated without the column; letter types from all letters).",
    'change_models.csv': "Constant, trend, step, ramp and step-plus-ramp fits to the line-by-line series, with BIC and fitted positions.",
    'further_cuts.csv': "Binary segmentation: cuts found when scanning again inside each part, with their permutation p.",
    'sensitivity_table.csv': "Strongest cut under every configuration (letter types, seed, whitening, unit size, binarisation, without the last column).",
    'dropout.csv': "Column of the strongest cut when letter types are removed (each one in turn, and random halves).",
    'seam_distances.csv': "Distance between each column and the next (raw and thinned shape), with seam flag and rank.",
    'seam_tests.csv': "Mann-Whitney comparison of neighbour distances across seams against within sheets.",
    'thickness_simulation.csv': "Artificial thickening: scan value at the artificial boundary before and after, strongest cut and permutation p, per stretch, method and feature set; plus the real transition on a comparable stretch.",
    'snippet_accuracy.csv': "Held-out snippets (sheet left out): accuracy by snippet length, feature and vector type.",
    'snippet_accuracy_by_column.csv': "Held-out snippet accuracy by column and snippet length (shape vectors).",
    'position_in_column.csv': "Mean stroke width and axis scores by third of the column (top, middle, bottom).",
}


def export_tables(r):
    """Writes every computed number as a flat CSV (in addition to the nested JSON files) and a MANIFEST."""
    out = lambda name: os.path.join(OUTPUT_DIR, name)
    table, results, line_features = r['table'], r['results'], r['line_features']
    where = lambda i: (int(table['column'][i]), int(table['line'][i]) + 1)
    names = list(results)

    curves = pd.DataFrame(dict(cut_after_global_line=r['line_units'][names[0]]['last_line'][:-1]))
    curves['column'], curves['line'] = zip(*[where(i) for i in curves['cut_after_global_line']])
    for name in names:
        curves[f'F_{name}'] = pd.Series(r['curves'][name], index=r['line_units'][name]['last_line'][:-1]) \
            .reindex(curves['cut_after_global_line']).values
    curves.to_csv(out('cut_scan_curves.csv'), index=False)

    pd.DataFrame([dict(feature=name, window_lines=int(w), **v)
                  for name in names for w, v in results[name]['by_window'].items()]).to_csv(out('cut_by_window.csv'), index=False)
    pd.DataFrame([dict(feature=name, blocks=blocks, **results[name][f'permutation_{blocks}'])
                  for name in names for blocks in ('columns', 'sheets')]).to_csv(out('permutation_tests.csv'), index=False)
    pd.concat([pd.DataFrame(dict(feature=name, blocks=blocks, permutation=np.arange(len(v)), max_F=v))
               for (name, blocks), v in r['nulls'].items()]).to_csv(out('permutation_null.csv'), index=False)

    boots = []
    for name, pair in r['boots'].items():
        for scheme, values in zip(('letters_within_lines', 'lines_within_columns'), pair):
            frame = pd.DataFrame(dict(feature=name, scheme=scheme, resample=np.arange(len(values)), after_global_line=values))
            frame['column'], frame['line'] = zip(*[where(i) for i in values])
            boots.append(frame)
    pd.concat(boots).to_csv(out('bootstrap_cuts.csv'), index=False)
    pd.DataFrame([dict(feature=name, scheme=scheme, from_position=v['interval_95'][0], to_position=v['interval_95'][1],
                       from_global_line=v['interval_95_global_lines'][0], to_global_line=v['interval_95_global_lines'][1],
                       share_on_a_column_boundary=v['share_on_a_column_boundary'],
                       most_frequent_column=v['most_frequent_column'], share_in_that_column=v['share_in_that_column'])
                  for name in names for scheme, v in (('letters_within_lines', results[name]['bootstrap_letters']),
                                                      ('lines_within_columns', results[name]['bootstrap_lines']))]
                 ).to_csv(out('bootstrap_summary.csv'), index=False)

    pd.DataFrame([dict(feature=name, window_lines=int(w), accuracy=a)
                  for name in names for w, a in results[name]['window_accuracy'].items()]).to_csv(out('window_accuracy.csv'), index=False)

    models = [dict(series='stroke_width', model=m, **v) for m, v in results['stroke_width']['change_models'].items()]
    models += [dict(series=f'axis_score_{name}', model=m, **v)
               for name in names for m, v in results[name]['change_models_on_axis'].items()]
    models = pd.DataFrame(models)
    for col in [c for c in models.columns if c.endswith('_line') and c != 'slope_per_line']:
        pos = models[col].dropna().astype(int)
        models.loc[pos.index, col.replace('_line', '_column')] = [where(min(i, len(table) - 1))[0] for i in pos]
    models.to_csv(out('change_models.csv'), index=False)

    pd.DataFrame([dict(feature=name, depth_order=i, segment_from_column=c['segment_columns'][0],
                       segment_to_column=c['segment_columns'][1],
                       **{k: v for k, v in c.items() if k != 'segment_columns'})
                  for name in names for i, c in enumerate(results[name]['further_cuts'])]).to_csv(out('further_cuts.csv'), index=False)

    pd.DataFrame([dict(feature=name, test=test, cut_in_column=int(column), runs=int(count))
                  for name, tests in r['dropout'].items() for test, counts in tests.items()
                  for column, count in counts.items()]).to_csv(out('dropout.csv'), index=False)

    seams = {k: v for k, v in r['controls']['seams'].items() if k != 'note'}
    first = next(iter(seams.values()))
    seam_table = pd.DataFrame(dict(pair=list(first['distance'])))
    seam_table['first_column'] = [int(p.split('|')[0]) for p in seam_table['pair']]
    seam_table['across_seam'] = seam_table['first_column'].isin(first['seams_after_columns'])
    seam_table['around_strongest_cut'] = seam_table['pair'].isin(first['highlighted'])
    for name, seam in seams.items():
        seam_table[f'distance_{name}'] = list(seam['distance'].values())
        seam_table[f'rank_{name}'] = seam_table[f'distance_{name}'].rank(ascending=False).astype(int)
    seam_table.to_csv(out('seam_distances.csv'), index=False)
    pd.DataFrame([dict(feature=name, **{k: seam[k] for k in ('median_across_seams', 'n_across', 'median_within_sheet',
                                                             'n_within', 'mann_whitney_p', 'n_pairs', 'n_seams')})
                  for name, seam in seams.items()]).to_csv(out('seam_tests.csv'), index=False)

    sim_rows = []
    for key, sim in r['controls']['thickness_simulation'].items():
        for name in ('stroke_width', 'shape_raw', 'shape_thin'):
            if key == 'real_cut_reference':
                sim_rows.append(dict(stretch='real transition', method='none', feature=name,
                                     from_column=sim['columns'][0], to_column=sim['columns'][1], **sim[name]))
            else:
                part, method = key.split('/')
                sim_rows.append(dict(
                    stretch=part, method=method, feature=name, from_column=sim['columns'][0], to_column=sim['columns'][1],
                    modified_from_column=sim['modified_columns'][0], modified_to_column=sim['modified_columns'][1],
                    artificial_boundary_after_column=sim['artificial_boundary_after_column'], setting=json.dumps(sim['setting']),
                    stroke_width_ratio_achieved=sim['stroke_width_ratio_achieved'],
                    stroke_width_ratio_target=sim['stroke_width_ratio_target'], **sim[name]))
    pd.DataFrame(sim_rows).to_csv(out('thickness_simulation.csv'), index=False)

    pd.DataFrame([dict(letters=name, vectors=kind, snippet_lines=int(size), accuracy=acc)
                  for name, snip in r['snippets'].items() for kind, by_size in snip['accuracy'].items()
                  for size, acc in by_size.items()]).to_csv(out('snippet_accuracy.csv'), index=False)
    pd.DataFrame([dict(letters=name, column=int(column), snippet_lines=int(size), accuracy=acc)
                  for name, snip in r['snippets'].items() for column, by_size in snip['per_column'].items()
                  for size, acc in by_size.items()]).to_csv(out('snippet_accuracy_by_column.csv'), index=False)

    weighted = lambda d, col: np.average(d[col].fillna(0), weights=d['letters']) if d['letters'].sum() else np.nan
    letters = r['letters']
    summary_rows = []
    for column, d in line_features.groupby('column'):
        own = letters[letters['column'] == column]
        row = dict(column=int(column), sheet=int(r['sheet_of_column'][column - 1]), n_lines=len(d), letters_used=len(own),
                   stroke_width_rel=own['stroke_rel'].mean(), stroke_width_px=own['stroke_px'].mean(),
                   axis_score_shape_raw=weighted(d, 'axis_score_shape_raw'),
                   axis_score_shape_thin=weighted(d, 'axis_score_shape_thin'),
                   side_from_cut_without_column=r['axis_scores']['shape_raw'][1][int(column)]['side'])
        for size, acc in r['window_by_column']['shape_raw'].get(int(column), {}).items():
            row[f'window_accuracy_{size}_lines'] = acc
        for size, acc in r['snippets']['raw']['per_column'].get(column, {}).items():
            row[f'held_out_snippet_accuracy_{size}_lines'] = acc
        summary_rows.append(row)
    column_summary = pd.DataFrame(summary_rows)
    column_summary.to_csv(out('column_summary.csv'), index=False)

    thirds = line_features.assign(third=line_features.groupby('column')['line'].transform(
        lambda v: np.minimum(3 * v // (v.max() + 1), 2)))
    position = thirds.groupby('third').apply(lambda d: pd.Series(dict(
        lines=len(d), stroke_width_rel=weighted(d, 'stroke_width_rel'),
        axis_score_shape_raw=weighted(d, 'axis_score_shape_raw'),
        axis_score_shape_thin=weighted(d, 'axis_score_shape_thin')))).reset_index()
    position['third'] = position['third'].map({0: 'top', 1: 'middle', 2: 'bottom'})
    position.to_csv(out('position_in_column.csv'), index=False)

    to_plain = lambda o: o.item() if isinstance(o, np.generic) else str(o)
    json.dump(r['baseline'], open(out('baseline_check.json'), 'w'), indent=1, default=to_plain)
    lines_per_column = [c['n_lines'] for c in r['columns_info']]
    summary = dict(
        n_lines=len(table), letters_used=len(letters),
        lines_per_column=dict(min=min(lines_per_column), median=float(np.median(lines_per_column)), max=max(lines_per_column)),
        baseline_reproduced=r['baseline']['all_match'],
        features={name: dict(
            strongest_cut={k: results[name]['by_window'][1][k] for k in ('after_column', 'after_line', 'lines_in_column', 'F')},
            F_at_boundary_27_28=results[name]['column_boundary_27_28'],
            F_at_strip_boundaries=results[name]['strip_boundaries'],
            p_columns=results[name]['permutation_columns']['p'], p_sheets=results[name]['permutation_sheets']['p'],
            bootstrap_95_letters=results[name]['bootstrap_letters']['interval_95'],
            bootstrap_95_lines=results[name]['bootstrap_lines']['interval_95'],
            window_accuracy=results[name]['window_accuracy'],
            bic={m: v['bic'] for m, v in results[name]['change_models_on_axis'].items()},
        ) for name in names},
        stroke_width=dict(
            relative_before_after=results['stroke_width']['relative_width_before_after_shape_cut'],
            pixels_before_after=results['stroke_width']['pixel_width_before_after_shape_cut'],
            bic={m: v['bic'] for m, v in results['stroke_width']['change_models'].items()}),
        sensitivity={feature: {int(k): int(v) for k, v in d['after_column'].value_counts().sort_index().items()}
                     for feature, d in r['sensitivity'].groupby('feature')},
        dropout=r['dropout'],
        seams={name: {k: seam[k] for k in ('median_across_seams', 'median_within_sheet', 'mann_whitney_p', 'highlighted', 'largest_pairs')}
               for name, seam in seams.items()},
        snippets={name: snip['accuracy'] for name, snip in r['snippets'].items()},
        transition_columns={int(c): dict(raw=float(a), thin=float(b)) for c, a, b in zip(
            column_summary['column'], column_summary['axis_score_shape_raw'], column_summary['axis_score_shape_thin'])
            if 23 <= c <= 31},
        runtime_seconds=r['runtime_seconds'], n_permutations=r['n_perm'], n_bootstrap=r['n_boot'],
    )
    json.dump(summary, open(out('summary.json'), 'w'), indent=1, default=to_plain)

    manifest = {}
    for name, description in FILE_DESCRIPTIONS.items():
        if not os.path.exists(out(name)):
            continue
        entry = dict(description=description)
        if name.endswith('.csv') or name.endswith('.csv.gz'):
            frame = pd.read_csv(out(name))
            entry.update(rows=len(frame), columns=list(frame.columns))
        manifest[name] = entry
    manifest['plots/'] = dict(description="All figures, and one line-segmentation overlay per column in plots/line_overlays/.")
    json.dump(manifest, open(out('MANIFEST.json'), 'w'), indent=1)


# ==========================================
# Full pipeline
# ==========================================
def run(fast=False):
    started = time.time()
    rng = np.random.default_rng(0)
    n_perm, n_perm_small, n_boot = (500, 200, 100) if fast else (10000, 2000, 1000)
    plots_dir = os.path.join(OUTPUT_DIR, 'plots')
    cache_dir = os.path.join(OUTPUT_DIR, 'cache')
    for d in (plots_dir, cache_dir, os.path.join(plots_dir, 'line_overlays')):
        os.makedirs(d, exist_ok=True)
    log = lambda msg: print(f"[{time.time() - started:6.0f}s] {msg}", flush=True)
    to_plain = lambda o: o.item() if isinstance(o, np.generic) else str(o)
    save = lambda name, obj: json.dump(obj, open(os.path.join(OUTPUT_DIR, name), 'w'), indent=1, default=to_plain)

    column_paths = sorted(os.path.join(COLUMNS_DIR, f) for f in os.listdir(COLUMNS_DIR) if f.endswith('.png')) \
        if os.path.isdir(COLUMNS_DIR) else []
    if len(column_paths) != 54:
        column_paths = scroll.split_scroll_into_columns(SCROLL_IMAGE, COLUMNS_DIR)

    # ---- Stages 1-2: letters, lines, features
    letters, patches, hog_raw, hog_thin, columns_info = load_scroll_letters(
        column_paths, os.path.join(cache_dir, 'letters_c12.npz'), overlay_dir=os.path.join(plots_dir, 'line_overlays'))
    line_index, table = index_lines(letters)
    used = line_index >= 0
    n_lines = len(table)
    letters['global_line'] = line_index
    log(f"{len(letters)} letters, {n_lines} lines; {used.sum()} letters used "
        f"({(letters['line'] < 0).sum()} outside text lines, {int(letters['touches_border'].sum())} clipped at a crop border)")
    lines_per_column = [c['n_lines'] for c in columns_info]
    log(f"lines per column: min {min(lines_per_column)}, median {int(np.median(lines_per_column))}, max {max(lines_per_column)}")

    # ---- Stage 0: baseline regression
    baseline = baseline_check(letters, hog_raw, hog_thin)
    log(f"baseline reproduced: {baseline['all_match']}  {baseline['got']}")

    # ---- Stage 3: letter models and feature sets
    li = line_index[used]
    models = {'raw': fit_letter_model(hog_raw[used]), 'thin': fit_letter_model(hog_thin[used])}
    types_raw, shape_raw, both_raw = apply_letter_model(hog_raw[used], models['raw'])
    types_thin, shape_thin, _ = apply_letter_model(hog_thin[used], models['thin'])
    width = letters['stroke_rel'].values[used]
    feature_sets = {
        'stroke_width': ((width - width.mean()) / width.std())[:, None],
        'shape_raw': shape_raw,
        'shape_thin': shape_thin,
        'shape_plus_frequency_raw': both_raw,
    }
    sheet_of_column = np.searchsorted(scroll.SHEET_FIRST_COLUMNS, np.arange(1, 55), side='right')
    column_starts = list(np.where(np.diff(table['column'].values) > 0)[0] + 1)

    # ---- Stage 4: cut scan and validation
    results, curves, axis_scores, line_units, nulls, window_by_column = {}, {}, {}, {}, {}, {}
    for name, vectors in feature_sets.items():
        sums, counts = line_sums(vectors, li, n_lines)
        entry = {'by_window': {}}
        for window in WINDOWS:
            units = make_units(sums, counts, table, window)
            margin = margin_for(units)
            c, f, curve = strongest_cut(units, margin)
            entry['by_window'][window] = dict(F=f, n_units=len(units['counts']), **describe_cut(units, c, table))
            if window == 1:
                line_units[name], curves[name] = units, curve
                entry['permutation_columns'] = block_permutation_test(units, units['column'], margin, f, n_perm, rng)
                entry['permutation_sheets'] = block_permutation_test(
                    units, sheet_of_column[units['column'] - 1], margin, f, n_perm, rng)
                for blocks in ('columns', 'sheets'):
                    nulls[(name, blocks)] = entry[f'permutation_{blocks}'].pop('null_values')
                by_letters, by_lines = bootstrap_cuts(vectors, li, table, margin, n_boot, rng)
                entry['bootstrap_letters'] = summarise_bootstrap(by_letters, table)
                entry['bootstrap_lines'] = summarise_bootstrap(by_lines, table)
                entry['_boot'] = (by_letters, by_lines)
                entry['strip_boundaries'] = {f"after_column_{b}": float(curve[(units['column'] <= b).sum() - 1])
                                             for b in (22, 37)}
                entry['column_boundary_27_28'] = float(curve[(units['column'] <= 27).sum() - 1])
                scores, sides = cross_fitted_axis(units, margin)
                axis_scores[name] = (scores, sides)
                accuracy, per_column = window_accuracy(scores, units['counts'], units['column'], sides)
                entry['window_accuracy'] = accuracy
                window_by_column[name] = per_column
                entry['window_accuracy_columns_below_60pct_at_5_lines'] = [c for c, v in per_column.items() if v.get(5, 1) < 0.6]
                entry['change_models_on_axis'] = fit_change_models(np.nan_to_num(scores), column_starts, margin)
                entry['further_cuts'] = further_cuts(units, table, n_perm_small, rng)
        results[name] = entry
        w1 = entry['by_window'][1]
        log(f"{name}: strongest cut after column {w1['after_column']}, line {w1['after_line']}/{w1['lines_in_column']} "
            f"(F={w1['F']:.1f}, p_columns={entry['permutation_columns']['p']:.4f}, p_sheets={entry['permutation_sheets']['p']:.4f}); "
            f"95% letters-bootstrap {entry['bootstrap_letters']['interval_95']}")

    # column-level scan on the new features (stage 2 check against the baseline's column 27)
    for name in ('shape_raw', 'shape_thin'):
        sums, counts = line_sums(feature_sets[name], li, n_lines)
        whole = make_units(sums, counts, table, 1000)
        results[name]['column_level_cut_after_column'] = int(whole['column'][strongest_cut(whole, MIN_SIDE_COLUMNS)[0] - 1])

    # stroke-width series and its change models
    width_sums, width_counts = line_sums(width[:, None], li, n_lines)
    line_width = np.where(width_counts > 0, width_sums[:, 0] / np.maximum(width_counts, 1), np.nan)
    line_width = pd.Series(line_width).interpolate(limit_direction='both').values
    width_models = fit_change_models(line_width, column_starts, margin_for(line_units['stroke_width']))
    px = letters['stroke_px'].values[used]
    cut_col = results['shape_raw']['by_window'][1]['after_column']
    before = letters['column'].values[used] <= cut_col
    results['stroke_width']['change_models'] = width_models
    results['stroke_width']['relative_width_before_after_shape_cut'] = [float(width[before].mean()), float(width[~before].mean())]
    results['stroke_width']['pixel_width_before_after_shape_cut'] = [float(px[before].mean()), float(px[~before].mean())]
    log(f"change models (BIC), stroke width: { {k: round(v['bic']) for k, v in width_models.items()} }")
    log(f"change models (BIC), raw-shape axis: { {k: round(v['bic']) for k, v in results['shape_raw']['change_models_on_axis'].items()} }")

    # ---- Test 3: sensitivity
    sensitivity = []
    def add_rows(tag, raw, thin, index, tbl, **config):
        for feature, feats in (('shape_raw', raw), ('shape_thin', thin)):
            for k in config.get('ks', (30,)):
                for seed in config.get('seeds', (0,)):
                    for whiten in config.get('whitens', (True,)):
                        vec = apply_letter_model(feats, fit_letter_model(feats, k, seed, whiten=whiten))[1]
                        sums, counts = line_sums(vec, index, len(tbl))
                        for window in WINDOWS:
                            units = make_units(sums, counts, tbl, window)
                            c, f, _ = strongest_cut(units, margin_for(units))
                            d = describe_cut(units, c, tbl)
                            sensitivity.append(dict(setting=tag, feature=feature, n_types=k, seed=seed, whiten=whiten,
                                                    window=window, after_column=d['after_column'],
                                                    after_line=d['after_line'], lines_in_column=d['lines_in_column'], F=f))
    add_rows('default', hog_raw[used], hog_thin[used], li, table, ks=(20, 30, 50, 80), seeds=(0, 1, 2))
    add_rows('not whitened', hog_raw[used], hog_thin[used], li, table, whitens=(False,))
    no_last = used & (letters['column'].values < 54)
    add_rows('without column 54', hog_raw[no_last], hog_thin[no_last], line_index[no_last], table[table['column'] < 54].reset_index(drop=True))
    alt_letters, _, alt_raw, alt_thin, _ = load_scroll_letters(column_paths, os.path.join(cache_dir, 'letters_c9.npz'), threshold_c=9)
    alt_index, alt_table = index_lines(alt_letters)
    add_rows('binarisation constant 9', alt_raw[alt_index >= 0], alt_thin[alt_index >= 0], alt_index[alt_index >= 0], alt_table)
    sensitivity = pd.DataFrame(sensitivity)
    sensitivity.to_csv(os.path.join(OUTPUT_DIR, 'sensitivity_table.csv'), index=False)
    summary = sensitivity.groupby(['feature', 'after_column']).size().unstack(fill_value=0)
    log("sensitivity, configurations per column of the strongest cut:\n" + summary.to_string())

    # ---- Test 4: dropout of letter types
    dropout = {}
    for name, types, vectors in (('shape_raw', types_raw, shape_raw), ('shape_thin', types_thin, shape_thin)):
        def cut_column_for(keep):
            units = make_units(*line_sums(vectors[keep], li[keep], n_lines), table)
            return int(units['column'][strongest_cut(units, margin_for(units))[0] - 1])
        one_out = [cut_column_for(types != t) for t in range(30)]
        halves = [cut_column_for(np.isin(types, rng.choice(30, 15, replace=False))) for _ in range(100)]
        dropout[name] = dict(leave_one_type_out=dict(pd.Series(one_out).value_counts().sort_index().items()),
                             random_half_of_types=dict(pd.Series(halves).value_counts().sort_index().items()))
        dropout[name] = json.loads(json.dumps(dropout[name], default=int))
    log(f"dropout of letter types, column of the strongest cut: {dropout}")

    # ---- Stage 5: seams and controls
    around_cut = list(range(cut_col - 1, cut_col + 3))        # the column pairs around the strongest cut
    controls = {'seams': {name: seam_comparison(feature_sets[name], letters['column'].values[used], around_cut)
                          for name in ('shape_raw', 'shape_thin')}}
    controls['seams']['note'] = "Seam positions are scroll.SHEET_FIRST_COLUMNS, read from the image by eye."
    log(f"seams (raw shape): across {controls['seams']['shape_raw']['median_across_seams']:.3f} vs within "
        f"{controls['seams']['shape_raw']['median_within_sheet']:.3f}, p={controls['seams']['shape_raw']['mann_whitney_p']:.4f}; "
        f"pairs around the cut: { {k: v['rank_among_all'] for k, v in controls['seams']['shape_raw']['highlighted'].items()} } (rank of 53)")
    ratio = results['stroke_width']['relative_width_before_after_shape_cut']
    controls['thickness_simulation'] = thickness_simulation(
        column_paths, letters, hog_raw, hog_thin, cut_col, ratio[1] / ratio[0], rng, n_perm_small, cache_dir)
    for key, sim in controls['thickness_simulation'].items():
        if key != 'real_cut_reference':
            log(f"simulation {key} ({sim['setting']}, width x{sim['stroke_width_ratio_achieved']:.3f}): F at boundary "
                + ', '.join(f"{n} {sim[n]['F_at_boundary_before']:.1f}->{sim[n]['F_at_boundary_after']:.1f}"
                            for n in ('stroke_width', 'shape_raw', 'shape_thin')))
    log(f"real cut on a comparable stretch: {controls['thickness_simulation']['real_cut_reference']}")
    save('controls.json', controls)

    # ---- Stage 6: held-out snippets
    snippets = {name: snippet_localisation(letters, feats, line_index, table)
                for name, feats in (('raw', hog_raw), ('thin', hog_thin))}
    log(f"held-out snippets (raw shape): { {k: round(v, 2) for k, v in snippets['raw']['accuracy']['shape'].items()} }")
    log(f"held-out snippets (thin shape): { {k: round(v, 2) for k, v in snippets['thin']['accuracy']['shape'].items()} }")

    # ---- Outputs
    boots = {name: results[name].pop('_boot') for name in results}
    save('cut_scan_results.json', dict(
        baseline=baseline, results=results, dropout=dropout, snippets=snippets,
        curves={name: [None if np.isnan(v) else float(v) for v in curve] for name, curve in curves.items()},
        runtime_seconds=round(time.time() - started), n_permutations=n_perm, n_bootstrap=n_boot))
    save('line_segmentation_metadata.json', dict(
        image=SCROLL_IMAGE, columns=columns_info,
        lines=table.assign(global_line=np.arange(n_lines)).to_dict('records'),
        outside_text_lines=letters[letters['line'] < 0][['column', 'x', 'y', 'w', 'h']].to_dict('records'),
        versions=dict(numpy=np.__version__, opencv=cv2.__version__, pandas=pd.__version__)))
    out_letters = letters[used].drop(columns=['cx', 'cy']).copy()
    out_letters['type_raw'], out_letters['type_thin'] = types_raw, types_thin
    out_letters.to_csv(os.path.join(OUTPUT_DIR, 'letter_features.csv.gz'), index=False)
    np.savez_compressed(os.path.join(OUTPUT_DIR, 'letter_vectors.npz'), shape_raw=shape_raw.astype(np.float32),
                        shape_thin=shape_thin.astype(np.float32), global_line=li)
    line_features = table.assign(global_line=np.arange(n_lines), letters=width_counts.astype(int), stroke_width_rel=line_width)
    for name in ('shape_raw', 'shape_thin'):
        scores = np.full(n_lines, np.nan)
        scores[line_units[name]['last_line']] = axis_scores[name][0]
        line_features[f'axis_score_{name}'] = scores
    line_features.to_csv(os.path.join(OUTPUT_DIR, 'line_features.csv'), index=False)

    # ---- Plots
    fig, axes = plt.subplots(len(WINDOWS), 1, figsize=(15, 11), sharex=True)
    scores, _ = axis_scores['shape_raw']
    units = line_units['shape_raw']
    for ax, window in zip(axes, WINDOWS):
        ax.plot(units['last_line'], rolling(np.nan_to_num(scores), units['counts'], window), linewidth=0.6)
        ax.axhline(0, color='black', linewidth=0.5)
        ax.set_ylabel(f'{window}-line window')
        ax.set_ylim(-4, 4)
        _mark_columns(ax, table)
    axes[0].set_title('Raw-shape score on the cross-fitted axis between the two parts, line by line '
                      '(red lines = sheet seams, grey = columns)')
    axes[-1].set_xlabel('column')
    plt.tight_layout()
    fig.savefig(os.path.join(plots_dir, 'break_axis_trajectory.png'), dpi=140)

    fig, axes = plt.subplots(2, 1, figsize=(15, 8), sharex=True)
    ones = np.ones(n_lines)
    axes[0].plot(rolling(line_width, ones, 20), color='gray', linewidth=0.8, label='rolling 20-line mean')
    for name, style in (('step', '-'), ('ramp', '--'), ('step_plus_ramp', ':')):
        axes[0].plot(model_curve(name, width_models[name], line_width, n_lines), style,
                     label=f"{name.replace('_', ' ')} (BIC {width_models[name]['bic']:.0f})")
    axes[0].set_ylabel('relative stroke width')
    axes[0].set_title('Stroke width along the scroll with fitted change models')
    axes[0].legend(fontsize=8)
    axes[1].plot(rolling(line_width, ones, 20, 'var'), color='C4', linewidth=0.8)
    axes[1].set_ylabel('rolling 20-line variance')
    axes[1].set_xlabel('column')
    for ax in axes:
        _mark_columns(ax, table)
    plt.tight_layout()
    fig.savefig(os.path.join(plots_dir, 'stroke_width_trajectory.png'), dpi=140)

    fig, axes = plt.subplots(3, 1, figsize=(15, 10), sharex=True)
    for ax, name in zip(axes, ('stroke_width', 'shape_raw', 'shape_thin')):
        units = line_units[name]
        ax.plot(units['last_line'][:-1], curves[name], linewidth=0.9)
        for key, style in (('null_95', ':'), ('null_99', '--')):
            ax.axhline(results[name]['permutation_columns'][key], color='black', linestyle=style, linewidth=0.8,
                       label=f"{key[-2:]}th percentile of the permutation maximum (columns)")
        ax.set_ylabel(f'F  ({name})')
        ax.legend(fontsize=7, loc='upper right')
        _mark_columns(ax, table)
    axes[0].set_title('Cut scan at single-line resolution: stroke width, raw shape, thickness-free shape')
    axes[-1].set_xlabel('cut after this position (column)')
    plt.tight_layout()
    fig.savefig(os.path.join(plots_dir, 'cut_scan_permutation.png'), dpi=140)
    fig.savefig(os.path.join(plots_dir, 'boldness_vs_geometry.png'), dpi=140)

    fig, axes = plt.subplots(3, 2, figsize=(14, 9), sharex=True)
    for row, name in zip(axes, ('stroke_width', 'shape_raw', 'shape_thin')):
        for ax, values, title in zip(row, boots[name], ('letters resampled within lines', 'lines resampled within columns')):
            ax.hist(values, bins=np.arange(0, n_lines + 1, 4), color='C0')
            ax.set_title(f'{name}: {title}', fontsize=9)
            _mark_columns(ax, table)
    plt.tight_layout()
    fig.savefig(os.path.join(plots_dir, 'bootstrap_break_histogram.png'), dpi=140)

    fig, axes = plt.subplots(2, 1, figsize=(14, 7), sharex=True)
    for ax, name in zip(axes, ('shape_raw', 'shape_thin')):
        seam = controls['seams'][name]
        pairs = list(seam['distance'])
        colours = ['C1' if int(p.split('|')[0]) in seam['seams_after_columns'] else 'C0' for p in pairs]
        values = list(seam['distance'].values())
        bars = ax.bar(range(len(pairs)), values, color=colours)
        for bar, p in zip(bars, pairs):
            if p in seam['highlighted']:
                bar.set_edgecolor('black')
                bar.set_linewidth(1.8)
        ax.set_ylim(min(values) * 0.9, max(values) * 1.03)
        ax.set_ylabel('distance to next column')
        ax.set_title(f'{name}: neighbouring columns (orange = across a sheet seam, black outline = pairs around the strongest cut)', fontsize=10)
    axes[1].set_xticks(range(len(pairs)))
    axes[1].set_xticklabels(pairs, rotation=90, fontsize=6)
    plt.tight_layout()
    fig.savefig(os.path.join(plots_dir, 'seam_distances.png'), dpi=140)

    sims = {k: v for k, v in controls['thickness_simulation'].items() if k != 'real_cut_reference'}
    reference = controls['thickness_simulation']['real_cut_reference']
    fig, axes = plt.subplots(1, 3, figsize=(15, 4.5))
    for ax, name in zip(axes, ('stroke_width', 'shape_raw', 'shape_thin')):
        x = np.arange(len(sims))
        ax.bar(x - 0.2, [s[name]['F_at_boundary_before'] for s in sims.values()], 0.4, label='before')
        ax.bar(x + 0.2, [s[name]['F_at_boundary_after'] for s in sims.values()], 0.4, label='after artificial thickening')
        ax.axhline(reference[name]['F_max'], color='C3', linestyle='--', label='real cut, comparable stretch')
        ax.set_xticks(x)
        ax.set_xticklabels([k.replace('/', '\n') for k in sims], fontsize=8)
        ax.set_yscale('log')
        ax.set_title(f'{name}: F at the artificial boundary')
        ax.legend(fontsize=7)
    plt.tight_layout()
    fig.savefig(os.path.join(plots_dir, 'thickness_simulation.png'), dpi=140)

    fig, axes = plt.subplots(1, 2, figsize=(15, 5), gridspec_kw=dict(width_ratios=[1, 2.2]))
    for name, style in (('raw', '-'), ('thin', '--')):
        for kind, colour in (('shape', 'C0'), ('shape_plus_frequency', 'C1')):
            acc = snippets[name]['accuracy'][kind]
            axes[0].plot(list(acc), list(acc.values()), style, color=colour, marker='o', label=f'{name} {kind.replace("_", " ")}')
    axes[0].set_xlabel('snippet length (lines)')
    axes[0].set_ylabel('placed on the side of its sheet')
    axes[0].set_ylim(0.5, 1)
    axes[0].set_title('Held-out snippets (sheet left out)')
    axes[0].legend(fontsize=8)
    per_column = snippets['raw']['per_column']
    grid = np.array([[per_column[c].get(s, np.nan) for c in sorted(per_column)] for s in (1, 2, 3, 5, 10)])
    im = axes[1].imshow(grid, aspect='auto', cmap='RdYlGn', vmin=0, vmax=1)
    axes[1].set_yticks(range(5))
    axes[1].set_yticklabels(['1 line', '2', '3', '5', '10'])
    axes[1].set_xticks(range(len(per_column)))
    axes[1].set_xticklabels(sorted(per_column), fontsize=6)
    axes[1].set_xlabel('column')
    axes[1].set_title('Raw shape: accuracy by column and snippet length')
    fig.colorbar(im, ax=axes[1])
    plt.tight_layout()
    fig.savefig(os.path.join(plots_dir, 'snippet_localisation.png'), dpi=140)
    plt.close('all')

    export_tables(dict(
        results=results, curves=curves, line_units=line_units, nulls=nulls, boots=boots, table=table,
        window_by_column=window_by_column, axis_scores=axis_scores, dropout=dropout, controls=controls,
        snippets=snippets, baseline=baseline, letters=letters[used], line_features=line_features,
        sheet_of_column=sheet_of_column, columns_info=columns_info, sensitivity=sensitivity,
        runtime_seconds=round(time.time() - started), n_perm=n_perm, n_boot=n_boot))
    log(f"done; outputs in '{OUTPUT_DIR}'")


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--fast', action='store_true', help='fewer permutations and bootstrap resamples, for a quick check')
    run(parser.parse_args().fast)
