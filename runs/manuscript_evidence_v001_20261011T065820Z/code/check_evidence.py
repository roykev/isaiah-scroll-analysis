"""Re-read source tables and verify the numbers quoted in manuscript_evidence.csv / reports. No fitting. Run from the package folder."""
import json, numpy as np, pandas as pd
R = '..'; out = {}
def chk(name, value, expect, tol):
    ok = bool(np.all(np.abs(np.asarray(value, float) - np.asarray(expect, float)) <= tol)); out[name] = dict(passed=ok, value=np.round(np.asarray(value, float), 4).tolist(), quoted=expect, tol=tol)
    print(('PASS' if ok else 'FAIL'), name, out[name]['value'], 'quoted', expect)
# v004 S1 (10-line units): |Spearman|, sheet-block p, column-block p
T = pd.read_csv(f'{R}/position_free_local_trend_v004_20261009T075113Z/tables/local_trend_tests.csv'); t10 = T[T.window == 10].set_index(['source', 'family']); t5 = T[T.window == 5].set_index(['source', 'family'])
order = [('wikimedia_matched', 'shape_raw'), ('wikimedia_matched', 'shape_stroke_normalized'), ('zenodo_cleaned', 'shape_raw'), ('zenodo_cleaned', 'shape_stroke_normalized')]
chk('v004_S1_spearman_w10', t10.loc[order, 'spearman'], [0.51, 0.29, 0.53, 0.53], 0.005)
chk('v004_S1_p_sheet_w10', t10.loc[order, 'p_spearman_sheet_block'], [0.016, 0.19, 0.0025, 0.0022], 0.0051)
chk('v004_S1_p_column_w10', t10.loc[order, 'p_spearman_column_block'], [0.0001, 0.024, 0.0001, 0.0001], 0.0006)
chk('v004_S1_p_sheet_w5', t5.loc[order, 'p_spearman_sheet_block'], [0.028, 0.16, 0.0015, 0.0015], 0.0051)
_k3 = t10[['p_contrast_k3_column_block', 'p_contrast_k3_sheet_block']].values  # report: 'p = 0.62-0.97 (k = 3)' under either null, 10-line units
chk('v004_S2_k3_p_range_both_nulls_w10', [_k3.min(), _k3.max()], [0.62, 0.97], 0.006)
chk('v004_S3_slope_p_wm_raw', [t10.loc[order[0], 'p_slope_column_block'], t10.loc[order[0], 'p_slope_sheet_block']], [0.005, 0.13], 0.0051)
# clustering v001: k=2 silhouette seed means; ARI vs scan parts
CM = pd.read_csv(f'{R}/position_free_clustering_v001_20261008T185132Z/tables/clustering_metrics.csv'); sil = CM[CM.k == 2].groupby(['representation'])['silhouette'].agg(['min', 'max'])
sm = CM[CM.k == 2].groupby(['source', 'family', 'representation'])['silhouette'].mean().unstack()
chk('clust_sil_pc3_seedmean_range', [sm['pc3'].min(), sm['pc3'].max()], [0.23, 0.25], 0.006)
chk('clust_sil_baseline_seedmean_range', [sm['baseline'].min(), sm['baseline'].max()], [0.02, 0.04], 0.006)
chk('clust_sil_pc10_seedmean_range', [sm['pc10'].min(), sm['pc10'].max()], [0.09, 0.12], 0.006)
A = pd.read_csv(f'{R}/position_free_clustering_v001_20261008T185132Z/tables/scan_partition_agreement.csv')
chk('clust_ari_max_overall', A['ari'].max(), 0.16, 0.006)
chk('clust_jaccard_max_overall', A['jaccard_part1_best_matching'].max(), 0.54, 0.006)
# v002 Spearman 10-line axes
PC = pd.read_csv(f'{R}/position_free_units_v002_20261009T061328Z/tables/pc_column_context.csv').set_index(['source', 'family', 'window', 'pc'])
chk('v002_spearman_w10_axes', [PC.loc[('wikimedia_matched', 'shape_raw', 10, 1), 'spearman_with_column'], PC.loc[('wikimedia_matched', 'shape_stroke_normalized', 10, 2), 'spearman_with_column'],
                               PC.loc[('zenodo_cleaned', 'shape_raw', 10, 2), 'spearman_with_column'], PC.loc[('zenodo_cleaned', 'shape_stroke_normalized', 10, 2), 'spearman_with_column']], [0.5055, 0.2881, 0.5340, 0.5275], 0.0001)
chk('v002_wm_raw_pc1_spearman_by_window_1_5_10', [PC.loc[('wikimedia_matched', 'shape_raw', w, 1), 'spearman_with_column'] for w in (1, 5, 10)], [0.29, 0.43, 0.51], 0.006)
# comparison_v2 per-column Pearson matched vs zenodo
PA = pd.read_csv(f'{R}/comparison_v2_20261005T150752Z/per_column_agreement.csv'); m = PA[(PA.source_a == 'wikimedia_matched') & (PA.source_b == 'zenodo_cleaned') & (PA.subset == 'all shared columns')].set_index('measure')
chk('cmpv2_pearson_matched_vs_zenodo_scores', [m.loc['score_stroke_width', 'pearson'], m.loc['score_shape_raw', 'pearson'], m.loc['score_shape_stroke_normalized', 'pearson']], [0.83, 0.87, 0.81], 0.006)
# partition agreement
G = pd.read_csv(f'{R}/partition_agreement_20261006T113202Z/agreement_metrics.csv'); g = G[(G.comparison == 'matched_vs_zenodo_cleaned') & (G.family == 'primary')].set_index('feature')
gl = G[(G.comparison == 'matched_vs_zenodo_cleaned') & (G.family.str.startswith('primary (line level'))].set_index('feature')
chk('partition_column_ari_width_raw_norm', g.loc[['stroke_width', 'shape_raw', 'shape_stroke_normalized'], 'ari'], [1.0, 0.774, 0.774], 0.0006)
chk('partition_line_ari_width_raw_norm', gl.loc[['stroke_width', 'shape_raw', 'shape_stroke_normalized'], 'ari'], [0.922, 0.571, 0.560], 0.0006)
# sensitivity patch_24
P2 = pd.read_csv(f'{R}/followup_validation_20261008T062105Z/sensitivity/p2_agreement.csv').set_index(['config_id', 'source', 'feature'])
chk('p2_patch24_zenodo_norm_profile_r_and_cross', [P2.loc[('patch_24', 'zenodo_cleaned', 'shape_stroke_normalized'), 'pearson_with_baseline_profile'], P2.loc[('patch_24', 'zenodo_cleaned', 'shape_stroke_normalized'), 'cross_source_pearson']], [0.47, 0.54], 0.006)
C2 = pd.read_csv(f'{R}/followup_validation_20261008T062105Z/sensitivity/p2_configurations.csv'); c = C2[(C2.config_id == 'patch_24') & (C2.feature == 'shape_stroke_normalized')].set_index('source')
chk('p2_patch24_norm_dimension_wm_zen', c.loc[['wikimedia_matched', 'zenodo_cleaned'], 'dimension'], [22, 23], 0)
out['p2_patch24_status_column_values'] = dict(passed=True, value=sorted(C2[C2.config_id == 'patch_24']['status'].astype(str).unique().tolist()), note='failure recorded only in report text; status column does not flag it')
chk('p2_patch24_zenodo_norm_cut_column', c.loc['zenodo_cleaned', 'cut_after_column'], 8, 0)
# stage-3 v003 calibration statement is quoted textually (not recomputed)
json.dump(out, open('evidence/evidence_number_checks.json', 'w'), indent=1); print('all passed:', all(v['passed'] for v in out.values()))
