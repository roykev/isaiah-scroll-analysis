"""Post-fit descriptive diagnostics (positions and component counts joined after fitting): correlation of the line PCs with the retained component count, between-column share of the cluster-indicator variance, and a 54-column mixedness summary. Reads tables/line_assignments.csv only."""
import numpy as np, pandas as pd
A = pd.read_csv('tables/line_assignments.csv'); rows = []
for (s, f), g in A.groupby(['source', 'family']):
    n = g['n_components'].values
    r = dict(source=s, family=f, corr_pc1_n_components=np.corrcoef(g['pc1'], n)[0, 1], corr_pc2_n_components=np.corrcoef(g['pc2'], n)[0, 1], corr_pc1_global_line=np.corrcoef(g['pc1'], g['global_line'])[0, 1], corr_pc2_global_line=np.corrcoef(g['pc2'], g['global_line'])[0, 1])
    for rep in ('pc3', 'pc5', 'pc10', 'baseline'):
        lab = g[f'{rep}_k2_seed0'].values.astype(float); col = g['physical_column'].values
        means = pd.Series(lab).groupby(col).transform('mean').values; eta2 = ((means - lab.mean()) ** 2).sum() / ((lab - lab.mean()) ** 2).sum()
        share = pd.Series(1.0 - lab).groupby(col).mean(); mixed = ((share > 0.25) & (share < 0.75)).sum()
        lag1 = np.corrcoef(share.values[:-1], share.values[1:])[0, 1]
        half1 = share[share.index <= 27].mean(); half2 = share[share.index > 27].mean()
        r.update({f'{rep}_eta2_column': eta2, f'{rep}_columns_mixed_25_75': int(mixed), f'{rep}_column_share_lag1_corr': lag1, f'{rep}_cluster0_share_cols_1_27': half1, f'{rep}_cluster0_share_cols_28_54': half2, f'{rep}_cluster0_mean_n_components': float(n[lab == 0].mean()), f'{rep}_cluster1_mean_n_components': float(n[lab == 1].mean())})
    rows.append(r)
T = pd.DataFrame(rows); T.to_csv('tables/postfit_diagnostics.csv', index=False); pd.set_option('display.width', 250); print(T.round(3).T.to_string())
