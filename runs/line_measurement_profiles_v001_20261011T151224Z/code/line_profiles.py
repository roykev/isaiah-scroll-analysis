"""Line measurement profiles v001: descriptive three-panel charts of line-level width and full-data shape projections.

Run from this run folder (parent runs at ../):  python code/line_profiles.py
Thread environment deliberately left at defaults: the Wikimedia-matched re-execution must match the original run (unset).
"""
import sys; sys.dont_write_bytecode = True        # never write __pycache__ into frozen run folders
import base64, hashlib, io, json, os, platform, resource, time
T0w, T0c, START = time.perf_counter(), time.process_time(), time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())
R = '..'
FROZEN_CODE = f'{R}/wikimedia_matched_20261005T150210Z/code'
sys.path.insert(0, FROZEN_CODE)
import numpy as np, pandas as pd, matplotlib, sklearn, scipy
matplotlib.use('Agg'); import matplotlib.pyplot as plt
import scroll_lines as base                         # frozen pipeline functions (identical file in all three runs; asserted below)

sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
CHECKS, STAGES = {}, []
def check(name, ok, detail=''):
    CHECKS[name] = dict(passed=bool(ok), detail=str(detail)); print(f'[check] {"PASS" if ok else "FAIL"} {name} {detail}', flush=True)
    if not ok: raise SystemExit(f'check failed: {name}')
def stage(name, t):
    STAGES.append(dict(stage=name, wall_s=round(time.perf_counter() - t[0], 3), cpu_s=round(time.process_time() - t[1], 3))); print(f'[stage] {name}: {STAGES[-1]}', flush=True)
    return (time.perf_counter(), time.process_time())

RUNS = dict(A='wikimedia_matched_20261005T150210Z', B='zenodo_isaiah_20261005T142538Z', C='isaiah_run_20261005T112916Z')
INPUTS = {
 'A.cache_letters_c12': f'{RUNS["C"]}/results/cache/letters_c12.npz', 'A.component_features': f'{RUNS["A"]}/results/component_features.csv.gz',
 'A.line_features': f'{RUNS["A"]}/results/line_features.csv', 'A.cut_summary': f'{RUNS["A"]}/results/cut_summary.csv', 'A.config': f'{RUNS["A"]}/config.json',
 'A.run_metadata': f'{RUNS["A"]}/results/run_metadata.json', 'A.code.scroll_lines': f'{RUNS["A"]}/code/scroll_lines.py', 'A.code.scroll': f'{RUNS["A"]}/code/scroll.py',
 'A.code.matched_run': f'{RUNS["A"]}/code/matched_run.py', 'A.code.zenodo_isaiah': f'{RUNS["A"]}/code/zenodo_isaiah.py',
 'B.shape_vectors': f'{RUNS["B"]}/results/component_shape_vectors_binet_cleaned.npz', 'B.component_features': f'{RUNS["B"]}/results/component_features.csv.gz',
 'B.line_features': f'{RUNS["B"]}/results/line_features.csv', 'B.cut_summary': f'{RUNS["B"]}/results/cut_summary.csv', 'B.code.scroll_lines': f'{RUNS["B"]}/code/scroll_lines.py',
 'B.code.zenodo_isaiah': f'{RUNS["B"]}/code/zenodo_isaiah.py',
 'C.letter_vectors': f'{RUNS["C"]}/results/letter_vectors.npz', 'C.letter_features': f'{RUNS["C"]}/results/letter_features.csv.gz', 'C.line_features': f'{RUNS["C"]}/results/line_features.csv',
 'C.cut_by_window': f'{RUNS["C"]}/results/cut_by_window.csv', 'C.column_summary': f'{RUNS["C"]}/results/column_summary.csv', 'C.code.scroll_lines': f'{RUNS["C"]}/code/scroll_lines.py',
 'C.code.scroll_lines_v4': f'{RUNS["C"]}/code/scroll_lines_v4.py',
 'cmp.per_column_side_by_side': 'comparison_v2_20261005T150752Z/per_column_side_by_side.csv',
}
def manifest(tag):
    df = pd.DataFrame([dict(role=k, path=f'runs/{v}', bytes=os.path.getsize(f'{R}/{v}'), sha256=sha(f'{R}/{v}')) for k, v in INPUTS.items()]); df.to_csv(f'evidence/input_manifest_{tag}.csv', index=False); return df
t = (time.perf_counter(), time.process_time()); MB = manifest('before')
check('frozen_scroll_lines_identical_in_all_three_runs', len({sha(f'{R}/{INPUTS[k]}') for k in ('A.code.scroll_lines', 'B.code.scroll_lines', 'C.code.scroll_lines')}) == 1)
meta_A = json.load(open(f'{R}/{INPUTS["A.run_metadata"]}'))
check('A_cache_sha256_equals_hash_consumed_by_matched_run', meta_A['files_consumed_sha256']['isaiah_run_20261005T112916Z/results/cache/letters_c12.npz'] == MB.set_index('role').loc['A.cache_letters_c12', 'sha256'])
check('environment_matches_matched_run', all(str(v) == str(dict(numpy=np.__version__, pandas=pd.__version__, scipy=scipy.__version__, scikit_learn=sklearn.__version__).get(k, v)) for k, v in meta_A['environment']['versions'].items()),
      meta_A['environment']['versions'])
t = stage('hash inputs, environment checks', t)
SEED = json.load(open(f'{R}/{INPUTS["A.config"]}'))['seed']; FEAT = ('stroke_width', 'shape_raw', 'shape_stroke_normalized')

def profile(src, label, run_id, vectors, width, li, table, cuts):
    """vectors: dict family -> (n_components, d) full-data representation; width: stroke_rel per component; li: line index per component;
    table: DataFrame(column, line[0-based]) in reading order; cuts: frozen 1-line cut per feature (F, left (col, line1), right (col, line1))."""
    n = len(table); feats = dict(stroke_width=((width - width.mean()) / width.std())[:, None], **vectors)
    out = pd.DataFrame(dict(source=src, run_id=run_id, physical_column=table['column'].values.astype(int), line_in_column=table['line'].values.astype(int) + 1, global_line_index=np.arange(n)))
    ws, cnt = base.line_sums(width[:, None], li, n); out['n_components'] = cnt.astype(int)
    out['relative_width'] = np.where(cnt > 0, ws[:, 0] / np.maximum(cnt, 1), np.nan)
    axes = {}
    for f in FEAT:
        sums, counts = base.line_sums(feats[f], li, n); units = base.make_units(sums, counts, table, 1); margin = base.margin_for(units)
        c, F, _ = base.strongest_cut(units, margin)
        phys = lambda i: (int(table['column'].values[i]), int(table['line'].values[i]) + 1)
        left, right = phys(units['last_line'][c - 1]), phys(units['last_line'][c]); fr = cuts[f]
        check(f'{src}_{f}_scan_F_reproduces_frozen', np.isclose(F, fr['F'], rtol=1e-9, atol=0), f'{F!r} vs {fr["F"]!r}')
        check(f'{src}_{f}_cut_location_reproduces_frozen', (left, right) == (fr['left'], fr['right']), f'{left}|{right} vs {fr["left"]}|{fr["right"]}')
        if f == 'stroke_width': continue
        mA = units['sums'][:c].sum(0) / units['counts'][:c].sum(); mB = units['sums'][c:].sum(0) / units['counts'][c:].sum(); ax = mB - mA
        z = np.where(counts[:, None] > 0, sums / np.maximum(counts, 1)[:, None], np.nan)
        out[{'shape_raw': 'raw_shape_score', 'shape_stroke_normalized': 'normalized_shape_score'}[f]] = 2 * ((z - (mA + mB) / 2) @ ax) / (ax @ ax)
        axes[f] = dict(dimension=int(feats[f].shape[1]), cut_after=f'{left[0]}:{left[1]}', first_after=f'{right[0]}:{right[1]}', F_like_max=float(F), margin_lines=int(margin),
                       components_part_A=int(units['counts'][:c].sum()), components_part_B=int(units['counts'][c:].sum()), axis_norm=float(np.linalg.norm(ax)))
    return out, axes

def frozen_cuts_summary(path, variant):
    c = pd.read_csv(path); c = c[(c.variant == variant) & (c.unit_lines == 1)].set_index('feature')
    return {f: dict(F=float(c.loc[f, 'F_like_max']), left=(int(c.loc[f, 'left_column']), int(c.loc[f, 'left_line'])), right=(int(c.loc[f, 'right_column']), int(c.loc[f, 'right_line']))) for f in FEAT}

# ------------------------------------------------------------------ A. Wikimedia matched: deterministic re-execution + verification
cached = np.load(f'{R}/{INPUTS["A.cache_letters_c12"]}', allow_pickle=True)
letters = pd.DataFrame({k: cached[k] for k in cached['meta_columns']}); hog_raw, hog_thin = cached['hog_raw'], cached['hog_thin']
shared = [c for c in range(1, 55) if c not in (16, 46)]; keep = letters['column'].isin(shared).values      # as matched_run.py
L, HR, HN = letters[keep].reset_index(drop=True), hog_raw[keep], hog_thin[keep]
li_all, table_A = base.index_lines(L); used = li_all >= 0
types_raw, shape_raw, _ = base.apply_letter_model(HR[used], base.fit_letter_model(HR[used], seed=SEED))
types_nrm, shape_nrm, _ = base.apply_letter_model(HN[used], base.fit_letter_model(HN[used], seed=SEED))
CF = pd.read_csv(f'{R}/{INPUTS["A.component_features"]}')
check('A_component_ids_match_frozen_order', (CF['component_id'].values == np.array([f'wikimedia_matched:{i}' for i in np.where(used)[0]])).all(), f'{used.sum()} components')
check('A_refit_type_raw_identical_to_frozen', (CF['type_raw'].values == types_raw).all(), f'mismatches {(CF["type_raw"].values != types_raw).sum()}')
check('A_refit_type_stroke_normalized_identical_to_frozen', (CF['type_stroke_normalized'].values == types_nrm).all(), f'mismatches {(CF["type_stroke_normalized"].values != types_nrm).sum()}')
_d = np.abs(CF['stroke_rel'].values - L['stroke_rel'].values[used]).max()   # CSV text round-trip changes the last digit of some values
check('A_stroke_rel_equal_to_frozen_within_csv_roundtrip', _d <= 1e-12, f'max abs diff {_d:.2e}')
check('A_global_line_identical_to_frozen', np.array_equal(CF['global_line'].values, li_all[used]))
A, axes_A = profile('wikimedia_matched', 'Wikimedia matched', RUNS['A'], dict(shape_raw=shape_raw, shape_stroke_normalized=shape_nrm), L['stroke_rel'].values[used], li_all[used], table_A,
                    frozen_cuts_summary(f'{R}/{INPUTS["A.cut_summary"]}', 'wikimedia_matched'))
t = stage('A: Wikimedia matched re-execution (MiniBatchKMeans+PCA, seed 0) and verification', t)

# ------------------------------------------------------------------ B. Zenodo cleaned: frozen full-data vectors
npz = np.load(f'{R}/{INPUTS["B.shape_vectors"]}'); CB = pd.read_csv(f'{R}/{INPUTS["B.component_features"]}'); CB = CB[CB.variant == 'binet_cleaned'].reset_index(drop=True)
check('B_vectors_join_one_to_one_in_order', len(CB) == len(npz['component_id']) and (CB['component_id'].values.astype(str) == npz['component_id']).all(), f'{len(CB)} components')
LB = pd.read_csv(f'{R}/{INPUTS["B.line_features"]}'); LB = LB[LB.variant == 'binet_cleaned'].sort_values('global_line').reset_index(drop=True)
table_B = pd.DataFrame(dict(column=LB['physical_column'].values, line=LB['line'].values - 1))
B, axes_B = profile('zenodo_cleaned', 'Zenodo cleaned', RUNS['B'], dict(shape_raw=npz['shape_raw'].astype(np.float64), shape_stroke_normalized=npz['shape_stroke_normalized'].astype(np.float64)),
                    CB['stroke_rel'].values, CB['global_line'].values, table_B, frozen_cuts_summary(f'{R}/{INPUTS["B.cut_summary"]}', 'binet_cleaned'))
t = stage('B: Zenodo cleaned from frozen vectors', t)
# NB: shape vectors were stored as float32; the frozen scan used float64 originals. Reproduction tolerance stays rtol 1e-9 only if it holds; see check.

# ------------------------------------------------------------------ C. Wikimedia full 54 columns (optional): frozen full-data vectors
lv = np.load(f'{R}/{INPUTS["C.letter_vectors"]}'); LF = pd.read_csv(f'{R}/{INPUTS["C.letter_features"]}'); LC = pd.read_csv(f'{R}/{INPUTS["C.line_features"]}').sort_values('global_line').reset_index(drop=True)
check('C_vectors_rows_align_with_letter_features', len(LF) == len(lv['global_line']) and np.array_equal(LF['global_line'].values, lv['global_line']), f'{len(LF)} components')
cw = pd.read_csv(f'{R}/{INPUTS["C.cut_by_window"]}'); cw = cw[cw.window_lines == 1].set_index('feature'); tC = pd.DataFrame(dict(column=LC['column'].values, line=LC['line'].values))
def nxt(col, line1):  # first line after a cut after (col, line1) in the full table
    i = np.where((tC.column == col) & (tC.line == line1 - 1))[0][0]; return (int(tC.column[i + 1]), int(tC.line[i + 1]) + 1)
cuts_C = {f: dict(F=float(cw.loc[f, 'F']), left=(int(cw.loc[f, 'after_column']), int(cw.loc[f, 'after_line'])), right=nxt(int(cw.loc[f, 'after_column']), int(cw.loc[f, 'after_line']))) for f in FEAT}
C, axes_C = profile('wikimedia_full_54', 'Wikimedia full (54 columns)', RUNS['C'], dict(shape_raw=lv['shape_raw'].astype(np.float64), shape_stroke_normalized=lv['shape_stroke_normalized'].astype(np.float64)),
                    LF['stroke_rel'].values, lv['global_line'], tC, cuts_C)
t = stage('C: Wikimedia full 54 from frozen vectors', t)

# ------------------------------------------------------------------ moving means, structural checks, column-summary comparisons
EXP = dict(wikimedia_matched=(1548, 52), zenodo_cleaned=(1502, 52), wikimedia_full_54=(1608, 54))
FROZEN_LINES = dict(wikimedia_matched=pd.read_csv(f'{R}/{INPUTS["A.line_features"]}'), zenodo_cleaned=LB, wikimedia_full_54=LC.rename(columns={'column': 'physical_column', 'components': 'n_components'}).assign(line=LC['line'] + 1))
VALS = [('relative_width', 'relative_width_moving_mean_5'), ('raw_shape_score', 'raw_shape_moving_mean_5'), ('normalized_shape_score', 'normalized_shape_moving_mean_5')]
nonfinite, colcmp, heldcmp = [], [], []
side = pd.read_csv(f'{R}/{INPUTS["cmp.per_column_side_by_side"]}'); cs_C = pd.read_csv(f'{R}/{INPUTS["C.column_summary"]}')
for D in (A, B, C):
    s = D.source.iloc[0]; n_exp, c_exp = EXP[s]; fl = FROZEN_LINES[s].sort_values('global_line').reset_index(drop=True)
    check(f'{s}_line_count_and_columns', len(D) == n_exp and D.physical_column.nunique() == c_exp, f'{len(D)} lines, {D.physical_column.nunique()} columns')
    check(f'{s}_unique_line_ids_and_physical_order', D.global_line_index.is_unique and D[['physical_column', 'line_in_column']].drop_duplicates().shape[0] == len(D)
          and (np.diff(D.physical_column.values * 1000 + D.line_in_column.values) > 0).all())
    check(f'{s}_lines_join_frozen_line_table_one_to_one', np.array_equal(D.physical_column.values, fl.physical_column.values) and np.array_equal(D.line_in_column.values, fl.line.values)
          and np.array_equal(D.global_line_index.values, fl.global_line.values))
    check(f'{s}_component_counts_equal_frozen_n_components', np.array_equal(D.n_components.values, fl.n_components.values), f'total {D.n_components.sum()}')
    check(f'{s}_relative_width_equals_frozen_stroke_width_rel', np.allclose(D.relative_width.values, fl.stroke_width_rel.values, rtol=1e-12, atol=0, equal_nan=True))
    if s != 'wikimedia_full_54': check(f'{s}_missing_columns_16_46', set(range(1, 55)) - set(D.physical_column) == {16, 46})
    for v, mm in VALS:
        D[mm] = D.groupby('physical_column')[v].transform(lambda x: x.rolling(5, center=True, min_periods=5).mean())
        nonfinite.append(dict(source=s, field=v, n_nonfinite=int((~np.isfinite(D[v])).sum()), n_moving_mean_blank=int(D[mm].isna().sum())))
    # moving means never cross a column: every finite value has 2 neighbours on each side in the same column, and equals the in-column 5-line mean
    pos = D.groupby('physical_column').cumcount().values; size = D.groupby('physical_column')['line_in_column'].transform('size').values
    ok_edge = all(((pos[np.isfinite(D[mm].values)] >= 2) & (pos[np.isfinite(D[mm].values)] <= size[np.isfinite(D[mm].values)] - 3)).all() for _, mm in VALS)
    check(f'{s}_moving_means_within_column_only', ok_edge)
    # column summaries (width: component-weighted mean of line widths == component mean per column)
    cm = D.groupby('physical_column').apply(lambda g: np.average(g.relative_width, weights=g.n_components), include_groups=False)
    key = {'wikimedia_matched': 'wikimedia_matched', 'zenodo_cleaned': 'zenodo_cleaned', 'wikimedia_full_54': 'wikimedia_full'}[s]
    ref = side.set_index('physical_column')[f'{key}__stroke_width_rel'].reindex(cm.index)
    colcmp.append(dict(source=s, comparison='column width = component-weighted mean of line relative_width vs comparison_v2 per_column_side_by_side ' + f'{key}__stroke_width_rel',
                       n_columns=int(ref.notna().sum()), max_abs_difference=float((cm - ref).abs().max()), reproduced=bool((cm - ref).abs().max() < 1e-9)))
    if s == 'wikimedia_full_54':
        r2 = cs_C.set_index('column')['stroke_width_rel'].reindex(cm.index)
        colcmp.append(dict(source=s, comparison='column width vs isaiah_run column_summary.stroke_width_rel', n_columns=int(r2.notna().sum()), max_abs_difference=float((cm - r2).abs().max()), reproduced=bool((cm - r2).abs().max() < 1e-9)))
    # shape: existing column summaries are cross-fitted (leave-one-column-out axes) -> different definition; report association only
    for f, col in (('shape_raw', 'raw_shape_score'), ('shape_stroke_normalized', 'normalized_shape_score')):
        g = D.groupby('physical_column').apply(lambda x: np.average(x[col], weights=x.n_components), include_groups=False)
        ref = side.set_index('physical_column')[f'{key}__score_{f}'].reindex(g.index)
        colcmp.append(dict(source=s, comparison=f'column mean of full-data {col} vs {key}__score_{f} (column cross-fitted; DIFFERENT definition, not expected to match)', n_columns=int(ref.notna().sum()),
                           max_abs_difference=float((g - ref).abs().max()), reproduced=False, pearson=float(np.corrcoef(g[ref.notna()], ref.dropna())[0, 1])))
        if s != 'wikimedia_full_54':
            h = fl[f'column_held_out_score_{f}'].values; ok = np.isfinite(h) & np.isfinite(D[col].values)
            heldcmp.append(dict(source=s, family=f, n_lines=int(ok.sum()), pearson_fulldata_vs_column_held_out_line_score=float(np.corrcoef(D[col].values[ok], h[ok])[0, 1])))
for D in (A, B, C): check(f'{D.source.iloc[0]}_width_column_means_reproduce_existing_summary', all(r['reproduced'] for r in colcmp if r['source'] == D.source.iloc[0] and 'column width' in r['comparison']))
pd.DataFrame(nonfinite).to_csv('tables/nonfinite_and_blank_counts.csv', index=False); pd.DataFrame(colcmp).to_csv('tables/column_summary_comparison.csv', index=False)
pd.DataFrame(heldcmp).to_csv('tables/fulldata_vs_heldout_line_scores.csv', index=False)
COLS = ['source', 'run_id', 'physical_column', 'line_in_column', 'global_line_index', 'n_components', 'relative_width', 'raw_shape_score', 'normalized_shape_score',
        'relative_width_moving_mean_5', 'raw_shape_moving_mean_5', 'normalized_shape_moving_mean_5']
for D, name in ((A, 'wikimedia_matched'), (B, 'zenodo_cleaned'), (C, 'wikimedia_full_54_optional')): D[COLS].to_csv(f'tables/line_measurements_{name}.csv', index=False)
AXES = dict(wikimedia_matched=axes_A, zenodo_cleaned=axes_B, wikimedia_full_54=axes_C); json.dump(AXES, open('tables/projection_axes.json', 'w'), indent=1)
t = stage('moving means, structural checks, column summaries, exports', t)

# ------------------------------------------------------------------ figures (code/plotting.py)
sys.path.insert(0, 'code'); import plotting
YLIM, PLOTTED, YL = plotting.ylims((A, B, C)), {}, plotting.YL
FIGS = []
for D, name in ((A, 'wikimedia_matched'), (B, 'zenodo_cleaned'), (C, 'wikimedia_full_54_optional')):
    for zoom in (False, True):
        p = f'figures/{name}_{"zoom_columns_25_30" if zoom else "full_range"}'; plotting.draw(D, zoom, p, YLIM, PLOTTED); FIGS.append(p)
for D in (A, B, C):
    s = D.source.iloc[0]
    check(f'{s}_zoom_and_full_use_identical_values', all(np.array_equal(PLOTTED[(s, False, v)][1], PLOTTED[(s, True, v)][1], equal_nan=True) and np.array_equal(PLOTTED[(s, False, v)][2], PLOTTED[(s, True, v)][2], equal_nan=True) for v, _, _ in YL))
    check(f'{s}_all_points_inside_y_limits', all(((D[v].dropna() >= YLIM[(s, v)][0]) & (D[v].dropna() <= YLIM[(s, v)][1])).all() for v, _, _ in YL))
t = stage('figures (PNG 200 dpi + SVG), 6 figures', t)

# ------------------------------------------------------------------ integrity + metadata
MA = manifest('after'); check('frozen_inputs_unchanged', (MA.sha256.values == MB.sha256.values).all(), f'{len(MA)} files')
json.dump(CHECKS, open('evidence/validation_checks.json', 'w'), indent=1)
u = resource.getrusage(resource.RUSAGE_SELF)
json.dump(dict(run_id=os.path.basename(os.getcwd()), script_start_utc=START, script_end_utc=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), wall_s=round(time.perf_counter() - T0w, 2),
               cpu_process_s=round(time.process_time() - T0c, 2), cpu_user_s=u.ru_utime, cpu_system_s=u.ru_stime, peak_rss_kb=u.ru_maxrss, stages=STAGES, seed=SEED,
               seed_use='MiniBatchKMeans(random_state=0, n_init=3, batch_size=4096) and PCA(random_state=0) in the Wikimedia-matched re-execution only (frozen config seed)',
               threads={k: os.environ.get(k, 'unset') for k in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS')}, cpu_count=os.cpu_count(), python=sys.version, platform=platform.platform(),
               packages=dict(numpy=np.__version__, pandas=pd.__version__, scipy=scipy.__version__, scikit_learn=sklearn.__version__, matplotlib=matplotlib.__version__),
               code_sha256={f: sha(f'code/{f}') for f in os.listdir('code') if f.endswith('.py')}, plan_sha256=sha('analysis_plan.md'), n_checks=len(CHECKS),
               all_checks_passed=all(v['passed'] for v in CHECKS.values())), open('run_metadata.json', 'w'), indent=1)
print('done; checks', len(CHECKS), 'all passed', all(v['passed'] for v in CHECKS.values()))
