"""
Supplemental Wikimedia run on the columns shared with the frozen Zenodo cleaned run.

Reuses, after verification, the per-component measurements cached by the Wikimedia run, removes the columns that
have no Zenodo image, and refits everything else with the unchanged method (zenodo_isaiah.analyse_variant, which
handles physical column numbers with gaps). No fitted quantity of any earlier run is read.
"""
import argparse, hashlib, json, os, platform, resource, sys, time, warnings
import numpy as np, pandas as pd
import scroll_lines as base
import scroll_lines_v4 as v4
import zenodo_isaiah as zi

FEATURES = zi.FEATURES
sha = lambda p: hashlib.sha256(zi.read_bytes(p)).hexdigest()


def main(a):
    started, started_utc = time.time(), time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())
    warnings.simplefilter('default')
    config = zi.read_json(a.config)
    out = lambda n: os.path.join(a.output_dir, n)
    os.makedirs(os.path.join(a.output_dir, 'plots'), exist_ok=True)
    log = lambda m: print(f"[{time.time() - started:6.0f}s] {m}", flush=True)
    consumed = {}

    def use(path):
        consumed[os.path.relpath(path, a.runs_dir)] = sha(path)
        return path

    # ---- shared physical columns, from the manifests
    w_res = os.path.join(a.wikimedia_run, 'results')
    crops = sorted(os.path.join(a.wikimedia_run, 'columns', f) for f in os.listdir(os.path.join(a.wikimedia_run, 'columns')) if f.endswith('.png'))
    wikimedia_columns = sorted(int(os.path.basename(p).split('_')[1].split('.')[0]) for p in crops)
    z_manifest = pd.read_csv(use(os.path.join(a.zenodo_run, 'results', 'input_manifest.csv')))
    z_cleaned = z_manifest[(z_manifest['variant'] == 'binet_cleaned') & z_manifest['eligible'].astype(bool)]
    shared = sorted(set(wikimedia_columns) & set(z_cleaned['physical_column'].astype(int)))
    excluded = sorted(set(wikimedia_columns) - set(shared))
    assert shared == [c for c in range(1, 55) if c not in (16, 46)], f'unexpected shared columns: {shared}'
    log(f"shared columns: {len(shared)}; excluded from the Wikimedia set: {excluded}")

    # ---- measurements: verified reuse of the Wikimedia run's own cache
    cache_path = use(os.path.join(w_res, 'cache', 'letters_c12.npz'))
    cached = np.load(cache_path, allow_pickle=True)
    stored = json.loads(str(cached['signature']))
    mismatch = v4.signature_mismatch(stored, v4.cache_signature(crops, 12, 0.0))
    assert not mismatch, f'cache signature does not match the crops, code or packages: {mismatch}'
    letters = pd.DataFrame({k: cached[k] for k in cached['meta_columns']})
    hog_raw, hog_normalized = cached['hog_raw'], cached['hog_thin']
    for p in crops:
        consumed[os.path.relpath(p, a.runs_dir)] = dict(stored['crops'])[os.path.basename(p)]

    # identity audit against the measurements exported by the full run
    old = pd.read_csv(use(os.path.join(w_res, 'letter_features.csv.gz')))
    line_index_all, table_all = base.index_lines(letters)
    used_all = line_index_all >= 0
    now = letters[used_all].reset_index(drop=True)
    rows = []
    for c in wikimedia_columns:
        n, o = now[now['column'] == c], old[old['column'] == c]
        same_n = len(n) == len(o)
        rows.append(dict(physical_column=c, kept_in_matched_run=c in shared, retained_now=len(n), retained_in_full_run=len(o),
                         n_lines_now=int(n['line'].nunique()), n_lines_in_full_run=int(o['line'].nunique()),
                         positions_identical=bool(same_n and (n[['x', 'y', 'w', 'h', 'line']].values == o[['x', 'y', 'w', 'h', 'line']].values).all()),
                         stroke_rel_max_abs_difference=float(np.abs(n['stroke_rel'].values - o['stroke_rel'].values).max()) if same_n else np.nan,
                         stroke_px_max_abs_difference=float(np.abs(n['stroke_px'].values - o['stroke_px'].values).max()) if same_n else np.nan))
    identity = pd.DataFrame(rows)
    identity.to_csv(out('raw_measurement_identity_audit.csv'), index=False)
    assert identity['positions_identical'].all() and identity['stroke_rel_max_abs_difference'].max() < 1e-6
    log(f"measurement identity: {len(now)} retained components equal the full run's in all {len(identity)} columns "
        f"(max stroke-width difference {identity['stroke_rel_max_abs_difference'].max():.1e}); raw HOG arrays come from the same verified cache")

    # ---- adapter check on all 54 columns: deterministic scan maxima must equal the full run's
    old_cuts = pd.read_csv(use(os.path.join(w_res, 'cut_by_window.csv')))
    li = line_index_all[used_all]
    width = letters['stroke_rel'].values[used_all]
    vec = dict(stroke_width=((width - width.mean()) / width.std())[:, None],
               shape_raw=base.apply_letter_model(hog_raw[used_all], base.fit_letter_model(hog_raw[used_all], seed=config['seed']))[1],
               shape_stroke_normalized=base.apply_letter_model(hog_normalized[used_all], base.fit_letter_model(hog_normalized[used_all], seed=config['seed']))[1])
    rows, margins = [], {}
    for f in FEATURES:
        units = base.make_units(*base.line_sums(vec[f], li, len(table_all)), table_all)
        margins['full'] = base.margin_for(units)
        c, fmax, curve = base.strongest_cut(units, margins['full'])
        o = old_cuts[(old_cuts['feature'] == f) & (old_cuts['window_lines'] == 1)].iloc[0]
        rows.append(dict(feature=f, F_like_max_recomputed=fmax, F_like_max_in_full_run=o['F'], equal=bool(np.isclose(fmax, o['F'], rtol=1e-9)),
                         cut_recomputed=f"{int(table_all['column'][units['last_line'][c - 1]])}:{int(table_all['line'][units['last_line'][c - 1]]) + 1}",
                         cut_in_full_run=f"{o['after_column']}:{o['after_line']}"))
        full_eligible = units['last_line'][:-1][np.isfinite(curve)]
    adapter = pd.DataFrame(rows)
    adapter.to_csv(out('adapter_check_on_54_columns.csv'), index=False)
    assert adapter['equal'].all()
    log("adapter check: the 54-column scan maxima recomputed here equal the full run's")

    # ---- matched data: remove the excluded columns before anything is fitted
    keep = letters['column'].isin(shared).values
    pre = dict(letters=letters[keep].reset_index(drop=True), hog_raw=hog_raw[keep], hog_normalized=hog_normalized[keep])
    assert not pre['letters']['column'].isin(excluded).any()
    r = zi.analyse_variant('wikimedia_matched', pre, config, config['sheet_map']['first_columns'],
                           200 if a.fast else config['resampling']['permutations'], 50 if a.fast else config['resampling']['bootstrap_resamples'], a.run_id)
    log("matched run: scans, permutation tests, bootstrap, held-out evaluation")

    tests = r['tests']
    tests['p_holm'] = zi.holm(tests['p_raw'].values)
    tests['family'] = 'supplemental matched-column run: 6 tests (3 features x column and sheet blocks)'
    tests['auxiliary'] = tests['blocks'] == 'sheets'
    for key, name in (('curves', 'cut_curves.csv'), ('summary', 'cut_summary.csv'), ('null', 'permutation_null.csv'), ('tests', 'permutation_tests.csv'),
                      ('boot', 'bootstrap_positions.csv'), ('boot_summary', 'bootstrap_summary.csv'), ('metrics', 'held_out_snippet_metrics.csv'),
                      ('by_block', 'held_out_snippet_metrics_by_column.csv'), ('folds', 'held_out_folds.csv'), ('audit', 'held_out_audit.csv'),
                      ('components', 'component_features.csv.gz'), ('lines', 'line_features.csv'), ('sheets', 'sheet_map_used.csv')):
        r[key].to_csv(out(name), index=False)

    # fitted-object exclusion audit: excluded columns appear nowhere; held-out components enter no fold fit
    exclusion = [dict(table=name, rows=len(t), rows_from_excluded_columns=int(t[col].isin(excluded).sum()))
                 for name, t, col in (('component_features', r['components'], 'physical_column'), ('line_features', r['lines'], 'physical_column'),
                                      ('cut_curves (left)', r['curves'], 'left_column'), ('cut_curves (right)', r['curves'], 'right_column'),
                                      ('held_out_snippet_metrics_by_column', r['by_block'], 'physical_column'))]
    exclusion.append(dict(table='fold fits (held_out_audit): held-out components used', rows=len(r['audit']),
                          rows_from_excluded_columns=int(r['audit']['n_held_out_components_used'].sum())))
    exclusion.append(dict(table='components fitted in the full-data model', rows=len(r['components']),
                          rows_from_excluded_columns=int(pre['letters']['column'].isin(excluded).sum())))
    pd.DataFrame(exclusion).to_csv(out('fitted_object_exclusion_audit.csv'), index=False)

    # admissible range, 54 against 52 columns
    c1 = r['curves'][(r['curves']['feature'] == 'shape_raw') & r['curves']['eligible']]
    s1 = r['summary'][(r['summary']['feature'] == 'shape_raw') & (r['summary']['unit_lines'] == 1)].iloc[0]
    where = lambda i: f"{int(table_all['column'][i])}:{int(table_all['line'][i]) + 1}"
    pd.DataFrame([dict(run='wikimedia full (54 columns)', n_lines=len(table_all), margin_lines=margins['full'],
                       first_eligible_cut_after=where(full_eligible[0]), last_eligible_cut_after=where(full_eligible[-1]), n_eligible_cuts=len(full_eligible)),
                  dict(run='wikimedia matched (52 columns)', n_lines=int(s1['n_units']), margin_lines=int(s1['margin_units']),
                       first_eligible_cut_after=f"{c1.iloc[0]['left_column']}:{c1.iloc[0]['left_line']}",
                       last_eligible_cut_after=f"{c1.iloc[-1]['left_column']}:{c1.iloc[-1]['left_line']}", n_eligible_cuts=len(c1))]
                 ).to_csv(out('admissible_range.csv'), index=False)

    zi.make_figures(os.path.join(a.output_dir, 'plots'), {'wikimedia_matched': r}, config['sheet_map']['first_columns'])
    usage = resource.getrusage(resource.RUSAGE_SELF)
    code_dir = os.path.dirname(os.path.abspath(__file__))
    v4.write_json(out('run_metadata.json'), dict(
        run_id=a.run_id, started_utc=started_utc, finished_utc=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), seed=config['seed'],
        fast_mode=bool(a.fast), command=' '.join(sys.argv), shared_columns=shared, excluded_columns=excluded,
        config_sha256=sha(a.config), code_sha256={f: sha(os.path.join(code_dir, f)) for f in sorted(os.listdir(code_dir)) if f.endswith('.py')},
        files_consumed_sha256=consumed,
        reuse=dict(reused="per-component measurements and raw descriptors from the Wikimedia run's feature cache (signature verified: crops, settings, extraction code, package versions)",
                   cache_hit=True, not_reused='letter types, PCA, standardisations, scans, cuts, centroids, fold fits: all fitted here',
                   read_for_checks_only=['letter_features.csv.gz (measurement identity)', 'cut_by_window.csv (adapter check on 54 columns)']),
        effective_settings=dict(permutations=int(tests['n_permutations'].iloc[0]), bootstrap_resamples=int(r['boot_summary']['n_resamples'].iloc[0])),
        environment=dict(python=sys.version, executable=sys.executable, platform=platform.platform(), cpu_count=os.cpu_count(),
                         versions=v4.package_versions(), thread_pools=zi.threadpool_info(), opencv_threads=zi.cv2.getNumThreads(),
                         thread_environment={k: os.environ.get(k, 'unset') for k in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS', 'NUMEXPR_NUM_THREADS')}),
        resources=dict(wall_seconds_internal=round(time.time() - started, 1), cpu_user_seconds=usage.ru_utime, cpu_system_seconds=usage.ru_stime, peak_rss_kb=usage.ru_maxrss)))
    log("done")


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    for name in ('--wikimedia-run', '--zenodo-run', '--runs-dir', '--config', '--output-dir', '--run-id'):
        p.add_argument(name, required=True)
    p.add_argument('--fast', action='store_true')
    main(p.parse_args())
