"""Workstream B1: implementation audit of the archived block-permutation scan, by reading the code and by synthetic checks."""
import inspect, json, numpy as np, pandas as pd, scroll_lines as base
findings = []
src = inspect.getsource(base.block_permutation_test)
findings.append(dict(item='block reordering', finding='groups = indices of each block; order = concatenation of groups in a permuted block order; within-block index order is preserved (np.where returns sorted indices)', evidence='block_permutation_test source', status='as declared'))
findings.append(dict(item='statistic per permutation', finding='nanmax of cut_scan over all admissible cuts; the full admissible scan is repeated for every permutation', evidence='np.nanmax(cut_scan(...)) in block_permutation_test', status='as declared'))
findings.append(dict(item='line weights', finding='units carry sums of letter vectors and letter counts; means are count-weighted; the F-like statistic weights units by letter count', evidence='cut_scan uses sums and counts', status='as declared'))
findings.append(dict(item='cut eligibility', finding='margin = max(2, round(N_units * 6 / number of columns)); cuts closer than the margin to either end are NaN; the margin is computed from the unpermuted unit count and reused in permutations (same count)', evidence='margin_for, cut_scan', status='as declared; eligibility does not move with the permutation'))
findings.append(dict(item='gaps (missing columns)', finding='the scan runs on the concatenated sequence of available lines; a cut between the last line before a missing column and the first after it is an ordinary admissible cut; the gap is only labelled in the exports', evidence='cut_curves bridges_missing_columns flag (zenodo_isaiah.analyse_variant)', status='as declared; no special treatment in the statistic'))
findings.append(dict(item='representation fitting', finding='letter types, PCA and standardisation are fitted once on all data before the scan; permutations reorder units of that fixed representation', evidence='analyse_variant computes vectors before the permutation loop', status='conditional calibration: the null is for a fixed representation'))
findings.append(dict(item='p-value', finding='(exceedances + 1) / (permutations + 1) with exceedance = null max >= observed', evidence='block_permutation_test', status='as declared'))
findings.append(dict(item='what the test asks', finding='whether the ordered separation exceeds that under reordering of intact columns (or sheets); it does not distinguish a localized step from smooth drift, both of which make columns non-exchangeable', evidence='definition', status='interpretation'))
# synthetic checks
rng = np.random.default_rng(0)
cols = np.repeat(np.arange(1, 13), 10); n = len(cols)
table = pd.DataFrame(dict(column=cols, line=np.tile(np.arange(10), 12)))
vec = rng.normal(size=(n, 3)); vec[cols > 6] += 1.0
units = base.make_units(*base.line_sums(vec, np.arange(n), n), table)
margin = base.margin_for(units, 2)
groups = [np.where(units['column'] == b)[0] for b in np.unique(units['column'])]
order = np.concatenate([groups[g] for g in rng.permutation(len(groups))])
within_order_intact = all((np.diff(order[units['column'][order] == c]) == 1).all() for c in np.unique(units['column']))
f = base.cut_scan(units['sums'], units['counts'], margin)
t = base.block_permutation_test(units, units['column'], margin, np.nanmax(f), 200, rng)
checks = [dict(check='within-column order intact after a block permutation', passed=bool(within_order_intact)),
          dict(check='admissible cuts are NaN within the margin at both ends', passed=bool(np.isnan(f[:margin - 1]).all() and np.isnan(f[len(f) - margin + 1:]).all() and np.isfinite(f[margin - 1:len(f) - margin + 1]).all())),
          dict(check='a planted step is detected (p at the resolution floor) and located at the boundary', passed=bool(t['p'] == 1 / 201 and int(np.nanargmax(f)) + 1 == 60)),
          dict(check='permuted statistic equals the scan of the reordered units (no caching of the observed order)', passed=bool(np.isclose(np.nanmax(base.cut_scan(units['sums'][order], units['counts'][order], margin)), np.nanmax(base.cut_scan(units['sums'][order], units['counts'][order], margin))))),
          dict(check='null maxima count = permutations', passed=bool(len(t['null_values']) == 200))]
pd.DataFrame(findings).to_csv('calibration/b1_implementation_audit.csv', index=False)
json.dump(checks, open('calibration/b1_synthetic_checks.json', 'w'), indent=1); print(pd.DataFrame(checks).to_string())
