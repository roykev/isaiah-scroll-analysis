"""Multi-line units (1 / 5 / 10 lines), 128-dim residual means, PCA, first three PCs coloured by column. Run from the run directory."""
import hashlib, json, os, platform, sys, time, warnings
import numpy as np, pandas as pd, sklearn, scipy, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from sklearn.decomposition import PCA
from scipy.stats import spearmanr
sys.path.insert(0, 'code'); import scroll_lines as base, b4_model_comparison as b4
from s3_shape_prediction import load_zenodo_training_only
T0 = time.time(); WINDOWS = [1, 5, 10]; FAM = ['shape_raw', 'shape_stroke_normalized']; RUNS = {'wikimedia_matched': 'wikimedia_matched_20261005T150210Z', 'zenodo_cleaned': 'zenodo_isaiah_20261005T142538Z'}
checks = {}

def load(source):
    d = b4.load_wikimedia() if source == 'wikimedia_matched' else load_zenodo_training_only(); lines, comp, hog = d['lines'], d['comp'], d['hog']
    gl = comp['global_line'].values; n = len(lines); assert gl.max() + 1 == n and (lines['global_line'].values == np.arange(n)).all()
    resid = {}
    for f in FAM:
        h = hog[f]; model = base.fit_letter_model(h, seed=0); types = model['kmeans'].predict(h)
        assert (types == comp['type_raw' if f == 'shape_raw' else 'type_stroke_normalized'].values).all(), f'{source} {f}: dictionary assignments differ from the frozen table'
        resid[f] = h - model['kmeans'].cluster_centers_[types]
    checks[source] = dict(n_lines=int(n), n_components=int(len(comp)), dictionary_assignments_identical=True, loader=d['check'])
    return dict(lines=lines, gl=gl, resid=resid)
D = {s: load(s) for s in RUNS}; print(f'[{time.time()-T0:6.1f}s] loaded and verified', flush=True)

def units_of(lines, window):
    col = lines['physical_column'].values; ln = lines['line'].values                      # frozen line numbers are 1-based
    key = col * 1000 + (ln - 1) // window
    if window > 1:                                                                        # deviation 1: a trailing unit shorter than half the window joins the previous unit of its column
        for c in np.unique(col):
            m = col == c; n = m.sum(); rem = n % window
            if 0 < rem < window / 2: key[m & (ln > n - rem)] = c * 1000 + (n - rem - 1) // window
    uid, unit_of_line = np.unique(key, return_inverse=True); return unit_of_line, len(uid)

scores, ev, ctx = [], [], []
for s in D:
    L, gl = D[s]['lines'], D[s]['gl']
    for f in FAM:
        R = D[s]['resid'][f]
        for w in WINDOWS:
            unit_of_line, n_u = units_of(L, w); unit_of_comp = unit_of_line[gl]
            cnt = np.bincount(unit_of_comp, minlength=n_u).astype(float); X = np.stack([np.bincount(unit_of_comp, weights=R[:, j], minlength=n_u) for j in range(R.shape[1])], 1) / cnt[:, None]
            col = np.bincount(unit_of_line, weights=L['physical_column'].values, minlength=n_u) / np.bincount(unit_of_line, minlength=n_u); col = col.round().astype(int)
            first = pd.Series(L['line'].values).groupby(unit_of_line).min().values; last = pd.Series(L['line'].values).groupby(unit_of_line).max().values; nl = np.bincount(unit_of_line, minlength=n_u)
            pca = PCA(n_components=10, svd_solver='full').fit(X); Z = pca.transform(X)
            sign = np.array([1 if np.corrcoef(Z[:, j], col)[0, 1] >= 0 else -1 for j in range(10)]); Z = Z * sign      # display orientation only
            for j, (r, c) in enumerate(zip(pca.explained_variance_ratio_, np.cumsum(pca.explained_variance_ratio_))): ev.append(dict(source=s, family=f, window=w, component=j + 1, explained_variance_ratio=r, cumulative=c))
            t = pd.DataFrame(dict(source=s, family=f, window=w, unit=np.arange(n_u), physical_column=col, first_line=first, last_line=last, n_lines=nl, n_components=cnt.astype(int)))
            for j in range(10): t[f'pc{j+1}'] = Z[:, j]
            scores.append(t)
            for j in range(3):
                z = Z[:, j]; m = pd.Series(z).groupby(col).transform('mean').values; eta2 = ((m - z.mean()) ** 2).sum() / ((z - z.mean()) ** 2).sum()
                ctx.append(dict(source=s, family=f, window=w, pc=j + 1, n_units=n_u, spearman_with_column=spearmanr(z, col).statistic, pearson_with_column=np.corrcoef(z, col)[0, 1], eta2_between_column=eta2, explained_variance_ratio=pca.explained_variance_ratio_[j]))
S = pd.concat(scores, ignore_index=True); S.to_csv('tables/unit_scores.csv', index=False); pd.DataFrame(ev).to_csv('tables/pca_explained_variance.csv', index=False); C = pd.DataFrame(ctx); C.to_csv('tables/pc_column_context.csv', index=False)
print(f'[{time.time()-T0:6.1f}s] units and PCA', flush=True); pd.set_option('display.width', 220); print(C.round(3).to_string())

# figures: one per source and family; rows = windows; 3-D view + three 2-D projections, colour = column
for s in D:
    for f in FAM:
        fig = plt.figure(figsize=(22, 5.6 * len(WINDOWS)))
        for i, w in enumerate(WINDOWS):
            t = S[(S.source == s) & (S.family == f) & (S.window == w)]; c = t['physical_column'].values; ms = 10 if w == 1 else (22 if w == 5 else 34)
            ax = fig.add_subplot(len(WINDOWS), 4, 4 * i + 1, projection='3d'); p = ax.scatter(t['pc1'], t['pc2'], t['pc3'], c=c, cmap='viridis', vmin=1, vmax=54, s=ms, lw=0, alpha=0.85)
            ax.set_xlabel('PC1'); ax.set_ylabel('PC2'); ax.set_zlabel('PC3'); ax.set_title(f'{s} | {f} | units of {w} line{"s" if w > 1 else ""} (n={len(t)})', fontsize=9)
            for k, (a, b) in enumerate([('pc1', 'pc2'), ('pc1', 'pc3'), ('pc2', 'pc3')]):
                ax = fig.add_subplot(len(WINDOWS), 4, 4 * i + 2 + k); ax.scatter(t[a], t[b], c=c, cmap='viridis', vmin=1, vmax=54, s=ms, lw=0, alpha=0.85); ax.set_xlabel(a.upper()); ax.set_ylabel(b.upper())
                ev_ = C[(C.source == s) & (C.family == f) & (C.window == w)].set_index('pc'); ax.set_title(f'{a.upper()} ({100*ev_.loc[int(a[2]), "explained_variance_ratio"]:.1f}%) vs {b.upper()} ({100*ev_.loc[int(b[2]), "explained_variance_ratio"]:.1f}%); ρ(col) {ev_.loc[int(a[2]), "spearman_with_column"]:+.2f} / {ev_.loc[int(b[2]), "spearman_with_column"]:+.2f}', fontsize=8)
        fig.colorbar(p, ax=fig.axes, shrink=0.4, pad=0.01, label='physical column (1–54)')
        fig.suptitle(f'{s} | {f}: first three PCs of the unit residual mean (128-dim centroid residuals averaged over the unit\'s components), colour = column joined after fitting; PC signs oriented so the correlation with column is ≥ 0 (display only)', fontsize=10)
        fig.savefig(f'figures/pcs_by_column_{s}_{f}.png', dpi=100, bbox_inches='tight'); plt.close(fig)
print(f'[{time.time()-T0:6.1f}s] figures', flush=True)
code = sorted(x for x in os.listdir('code') if x.endswith('.py'))
json.dump(dict(run_id=os.path.basename(os.getcwd()), parent='position_free_clustering_v001_20261008T185132Z', windows=WINDOWS, checks=checks, code_sha256={x: hashlib.sha256(open(f'code/{x}', 'rb').read()).hexdigest() for x in code}, plan_sha256=hashlib.sha256(open('analysis_plan.md', 'rb').read()).hexdigest(),
               environment=dict(python=sys.version, platform=platform.platform(), numpy=np.__version__, pandas=pd.__version__, scipy=scipy.__version__, sklearn=sklearn.__version__, matplotlib=matplotlib.__version__), threads={k: os.environ.get(k) for k in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS')},
               seconds=round(time.time() - T0, 1), finished_utc=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())), open('run_metadata.json', 'w'), indent=1)
print('done', round(time.time() - T0, 1))
