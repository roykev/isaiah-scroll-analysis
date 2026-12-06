import hashlib, json, os, sys, time, numpy as np, pandas as pd, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
def lowess(y, x, frac=0.3, it=2, return_sorted=False):
    """Local linear smoother with tricube weights and bisquare robustifying iterations (Cleveland 1979), evaluated at the data points."""
    n = len(x); k = max(3, int(np.ceil(frac * n))); rw = np.ones(n); out = np.empty(n)
    for _ in range(it + 1):
        for i in range(n):
            d = np.abs(x - x[i]); h = np.sort(d)[k - 1] or 1e-9; w = np.clip(1 - (d / h) ** 3, 0, 1) ** 3 * rw
            W = np.sqrt(w); A = np.column_stack([np.ones(n), x - x[i]]) * W[:, None]; out[i] = np.linalg.lstsq(A, y * W, rcond=None)[0][0]
        r = y - out; s6 = 6 * np.median(np.abs(r)) or 1e-9; rw = np.clip(1 - (r / s6) ** 2, 0, 1) ** 2
    return out
P = '../position_free_units_v002_20261009T061328Z'; S = pd.read_csv(f'{P}/tables/unit_scores.csv'); C = pd.read_csv(f'{P}/tables/pc_column_context.csv')
cases = [(s, f) for s in ('wikimedia_matched', 'zenodo_cleaned') for f in ('shape_raw', 'shape_stroke_normalized')]; rows = []
fig, axes = plt.subplots(len(cases), 2, figsize=(18, 4.2 * len(cases)), sharex=True)
for i, (s, f) in enumerate(cases):
    for j, w in enumerate((10, 5)):
        t = S[(S.source == s) & (S.family == f) & (S.window == w)].copy(); c = C[(C.source == s) & (C.family == f) & (C.window == w)]
        pc = int(c.loc[c['spearman_with_column'].abs().idxmax(), 'pc']); y = t[f'pc{pc}'].values
        lic = t.groupby('physical_column')['last_line'].transform('max').values; x = t['physical_column'].values + (t['first_line'].values - 1) / lic
        o = np.argsort(x); x, y, col = x[o], y[o], t['physical_column'].values[o]
        lo = lowess(y, x, frac=0.3, it=2, return_sorted=False); lo2 = lowess(y, x, frac=0.15, it=2, return_sorted=False); lin = np.polyval(np.polyfit(x, y, 1), x)
        cm = pd.Series(y).groupby(col).mean(); ax = axes[i, j]
        ax.scatter(x, y, c=col, cmap='viridis', vmin=1, vmax=54, s=14, lw=0, alpha=0.7); ax.scatter(cm.index, cm.values, c=cm.index, cmap='viridis', vmin=1, vmax=54, s=60, edgecolor='k', lw=0.6, zorder=3, label='column mean')
        ax.plot(x, lo, 'k-', lw=2, label='LOWESS frac 0.3'); ax.plot(x, lo2, 'k-', lw=0.7, alpha=0.6, label='LOWESS frac 0.15'); ax.plot(x, lin, 'r--', lw=1, label='linear')
        for g in (16, 46): ax.axvspan(g - 0.5, g + 0.5, color='0.9', lw=0)
        ax.set_title(f'{s} | {f} | units of {w} lines | axis = PC{pc} (Spearman with column {c.loc[c.pc == pc, "spearman_with_column"].item():+.2f}, {100 * c.loc[c.pc == pc, "explained_variance_ratio"].item():.1f}% of variance)', fontsize=9); ax.set_ylabel(f'PC{pc} score')
        if i == 0 and j == 0: ax.legend(fontsize=7, loc='upper left')
        for xx, yy, cc, l1, l2, ll in zip(x, y, col, lo, lo2, lin): rows.append(dict(source=s, family=f, window=w, axis=f'pc{pc}', position=xx, physical_column=cc, score=yy, lowess_0_3=l1, lowess_0_15=l2, linear=ll))
for ax in axes[-1]: ax.set_xlabel('position (physical column; units placed by their first line)'); ax.set_xticks(range(1, 55, 3))
fig.suptitle('Trend of the position-correlated PC of the unit residual mean along the scroll (descriptive; all units fitted; axis chosen post hoc as the most position-correlated of PC1–PC3; no confidence bands because units are not independent)', fontsize=10)
fig.tight_layout(); fig.savefig('figures/trend_by_column.png', dpi=100); pd.DataFrame(rows).to_csv('tables/trend_curves.csv', index=False)
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); json.dump(dict(run_id=os.path.basename(os.getcwd()), parent='position_free_units_v002_20261009T061328Z', code_sha256={x: sha(f'code/{x}') for x in os.listdir('code') if x.endswith('.py')}, plan_sha256=sha('analysis_plan.md'), python=sys.version, finished_utc=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())), open('run_metadata.json', 'w'), indent=1)
RUN = os.path.basename(os.getcwd()); files = sorted(os.path.join(d, f)[2:] for d, _, fs in os.walk('.') for f in fs if '__pycache__' not in d and f not in ('manifest.sha256', f'{RUN}_review.zip', f'{RUN}_review.zip.sha256'))
open('manifest.sha256', 'w').write(''.join(f'{sha(p)}  {p}\n' for p in files)); import zipfile
with zipfile.ZipFile(f'{RUN}_review.zip', 'w', zipfile.ZIP_DEFLATED) as z:
    for p in files + ['manifest.sha256']: z.write(p, f'{RUN}/{p}')
open(f'{RUN}_review.zip.sha256', 'w').write(f'{sha(f"{RUN}_review.zip")}  {RUN}_review.zip\n'); print('done', sha(f'{RUN}_review.zip'))
