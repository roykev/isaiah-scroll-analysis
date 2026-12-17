"""Part 3: composite strips and photographic appearance per Wikimedia column, compared with width and shape profiles; held-out width prediction from fixed photographic predictors."""
import json, os, sys, numpy as np, pandas as pd, cv2
sys.path.insert(0, 'code'); import scroll
from scipy.stats import pearsonr, spearmanr
W = '../isaiah_run_20261005T112916Z'; M = '../wikimedia_matched_20261005T150210Z/results'
# 1. strips -> physical columns, from the frozen splitter on the source image geometry (strip rows, column order within strips)
img = cv2.imread(os.path.join(W, 'input', 'Great_Isaiah_Scroll.jpg'), 0)
parch = (cv2.GaussianBlur(img, (0, 0), 15) > 90).astype(np.uint8); rows = parch.sum(1) > 0.2 * img.shape[1]
edges = np.diff(np.r_[0, rows.astype(int), 0]); strips = [(int(a), int(b)) for a, b in zip(np.where(edges == 1)[0], np.where(edges == -1)[0]) if b - a > 300]
n_per_strip = []
for y1, y2 in strips:                               # count the columns the splitter finds in each strip, by re-running its per-strip logic on the saved crops' heights
    pass
crops = {c: cv2.imread(os.path.join(W, 'columns', f'col_{c:02d}.png')) for c in range(1, 55)}
heights = pd.Series({c: crops[c].shape[0] for c in crops}); strip_h = [y2 - y1 for y1, y2 in strips]
strip_of = {c: int(np.argmin([abs(h - sh) for sh in strip_h])) + 1 for c, h in heights.items()}
strip_table = pd.DataFrame([dict(physical_column=c, composite_strip=strip_of[c], strip_rows=f'{strips[strip_of[c] - 1][0]}-{strips[strip_of[c] - 1][1]}', crop_height=int(heights[c])) for c in range(1, 55)])
strip_table.to_csv('photography/p3_composite_strips.csv', index=False)
bounds = strip_table.groupby('composite_strip')['physical_column'].agg(['min', 'max'])
# 2. per-column appearance measures with fixed masks
acc = pd.read_csv(os.path.join(W, 'results', 'component_accounting.csv')); acc = acc[acc['column'] != 'all'].astype({'column': int}).set_index('column')
rows = []
for c, im in crops.items():
    g = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY); p = cv2.erode((cv2.GaussianBlur(g, (0, 0), 15) > 90).astype(np.uint8), np.ones((41, 41), np.uint8)) > 0
    ink = cv2.adaptiveThreshold(cv2.GaussianBlur(g, (3, 3), 0), 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY_INV, 25, 12) > 0; ink &= p
    bg = p & ~(cv2.dilate(ink.astype(np.uint8), np.ones((7, 7), np.uint8)) > 0)
    lap = cv2.Laplacian(g, cv2.CV_64F)
    rows.append(dict(physical_column=c, composite_strip=strip_of[c], background_mean=float(g[bg].mean()), background_sd=float(g[bg].std()), ink_mean=float(g[ink].mean()),
                     contrast=float(g[bg].mean() - g[ink].mean()), sharpness_proxy=float(lap[p].var()), foreground_share=float(ink.sum() / p.sum()),
                     rejected_share=float((acc.loc[c, 'outside_text_lines_only'] + acc.loc[c, 'clipped_at_border_only'] + acc.loc[c, 'both']) / acc.loc[c, 'total_extracted']), parchment_pixels=int(p.sum())))
A = pd.DataFrame(rows).set_index('physical_column')
# 3. profiles (matched run, 52 columns): width and held-out shape scores, column means weighted by components
L = pd.read_csv(f'{M}/line_features.csv'); prof = L.groupby('physical_column').apply(lambda d: pd.Series(dict(width=np.average(d['stroke_width_rel'], weights=d['n_components']),
    raw=np.average(d['column_held_out_score_shape_raw'], weights=d['n_components']), norm=np.average(d['column_held_out_score_shape_stroke_normalized'], weights=d['n_components']))))
T = A.join(prof, how='inner'); T.to_csv('photography/p3_column_appearance_and_profiles.csv')
corr = []
for region, mask in [('all 52', T.index >= 1), ('strip 1', T['composite_strip'] == 1), ('strip 2', T['composite_strip'] == 2), ('strip 3', T['composite_strip'] == 3), ('columns 1-25', T.index <= 25), ('columns 30-54', T.index >= 30)]:
    S = T[mask]
    for m in ('background_mean', 'background_sd', 'contrast', 'sharpness_proxy', 'foreground_share', 'rejected_share'):
        for y in ('width', 'raw', 'norm'):
            corr.append(dict(region=region, n_columns=len(S), appearance_measure=m, profile=y, pearson=pearsonr(S[m], S[y])[0], spearman=spearmanr(S[m], S[y])[0]))
C = pd.DataFrame(corr); C.to_csv('photography/p3_correlations.csv', index=False)
# strip means
T.groupby('composite_strip')[['background_mean', 'background_sd', 'contrast', 'sharpness_proxy', 'foreground_share', 'rejected_share', 'width', 'raw', 'norm']].mean().to_csv('photography/p3_strip_means.csv')
# 4. held-out width prediction, unit = column, six spatial folds, one-column buffer
FOLDS = [(1, 9), (10, 18), (19, 27), (28, 36), (37, 45), (47, 54)]; X3 = ['background_mean', 'contrast', 'sharpness_proxy']; cols = T.index.values; pos = cols.astype(float)
def fit(Xtr, ytr, Xte): b = np.linalg.lstsq(np.column_stack([np.ones(len(Xtr)), Xtr]), ytr, rcond=None)[0]; return np.column_stack([np.ones(len(Xte)), Xte]) @ b
res = []
for lo, hi in FOLDS:
    held = (cols >= lo) & (cols <= hi); tr = ~held & (cols != lo - 1) & (cols != hi + 1); y = T['width'].values
    mu, sd = T.loc[tr, X3].mean(), T.loc[tr, X3].std(); Z = ((T[X3] - mu) / sd).values
    models = {'constant': np.full(held.sum(), y[tr].mean()), 'photo_3': fit(Z[tr], y[tr], Z[held]), 'position_linear': fit(pos[tr, None], y[tr], pos[held, None])}
    best = min(((((y[tr] - np.where(pos[tr] >= s, y[tr][pos[tr] >= s].mean(), y[tr][pos[tr] < s].mean())) ** 2).sum(), s) for s in pos[tr][3:-3] + 0.5))[1]
    models['position_step'] = np.where(pos[held] >= best, y[tr][pos[tr] >= best].mean(), y[tr][pos[tr] < best].mean())
    models['photo_3_plus_step'] = fit(np.column_stack([Z[tr], pos[tr] >= best]), y[tr], np.column_stack([Z[held], pos[held] >= best]))
    for m, p in models.items(): res.append(dict(fold=f'{lo}-{hi}', model=m, n_held_out_columns=int(held.sum()), mse=float(((y[held] - p) ** 2).mean()), step_at=best if 'step' in m else np.nan))
R = pd.DataFrame(res); R.to_csv('photography/p3_width_prediction_folds.csv', index=False)
S = R.pivot(index='fold', columns='model', values='mse'); summ = pd.DataFrame(dict(mean_mse=S.mean(), mean_relative_to_constant=(S.div(S['constant'], axis=0)).mean(), folds_better_than_constant=(S.lt(S['constant'], axis=0)).sum()))
summ.to_csv('photography/p3_width_prediction_summary.csv')
pd.set_option('display.width', 250); print(bounds); print(T.groupby('composite_strip')[['background_mean', 'contrast', 'sharpness_proxy', 'width', 'raw']].mean().round(3))
print(C[C['profile'] == 'width'].pivot(index='appearance_measure', columns='region', values='pearson').round(2)); print(C[(C['profile'] == 'raw')].pivot(index='appearance_measure', columns='region', values='pearson').round(2)); print(summ.round(4))
