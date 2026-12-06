"""Position-free line clustering v001. Run from the run directory: python code/pf_clustering.py
Stages: load + verify representations, line residual matrix, PCA, KMeans grid, internal metrics, column subsampling, post-fit spatial join, figures."""
import hashlib, json, os, platform, sys, time, warnings
import numpy as np, pandas as pd, sklearn, scipy, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from sklearn.cluster import KMeans
from sklearn.decomposition import PCA
from sklearn.metrics import silhouette_score, adjusted_rand_score
from scipy.optimize import linear_sum_assignment
from threadpoolctl import threadpool_info
sys.path.insert(0, 'code'); import scroll_lines as base, b4_model_comparison as b4
from s3_shape_prediction import load_zenodo_training_only

CFG = json.load(open('config.json')); FAM = CFG['feature_families']; REPS = ['pc3', 'pc5', 'pc10', 'baseline']; NPC = CFG['pca']['representations']
KM = CFG['kmeans']; SEEDS = KM['seeds']; KS = [KM['k_primary']] + KM['k_secondary']; SUB = CFG['subsampling']
T0 = time.time(); stage_times = {}; caught = []
def stage(name): stage_times[name] = round(time.time() - T0, 2); print(f'[{stage_times[name]:8.1f}s] {name}', flush=True)
def km(X, k, seed):
    with warnings.catch_warnings(record=True) as w:
        warnings.simplefilter('always'); m = KMeans(n_clusters=k, n_init=KM['n_init'], max_iter=KM['max_iter'], random_state=seed, algorithm=KM['algorithm']).fit(X)
        for x in w: caught.append(str(x.message))
    return m
def match_labels(lab, ref, k):
    """Permute labels of `lab` to maximise overlap with `ref` (display only)."""
    C = np.zeros((k, max(k, ref.max() + 1)))
    for a, b in zip(lab, ref): C[a, b] += 1
    r, c = linear_sum_assignment(-C); perm = dict(zip(r, c)); return np.array([perm[a] for a in lab])

# ---------- 1. load and verify both sources
checks = {}
def load(source):
    if source == 'wikimedia_matched':
        d = b4.load_wikimedia(); lines, comp = d['lines'], d['comp']
    else:
        d = load_zenodo_training_only(); lines, comp = d['lines'], d['comp']
    hog = d['hog']; gl = comp['global_line'].values; n = len(lines); assert gl.max() + 1 == n and (lines['global_line'].values == np.arange(n)).all()
    counts = np.bincount(gl, minlength=n).astype(float); assert counts.min() >= 1
    lm = lambda x: np.stack([np.bincount(gl, weights=x[:, j], minlength=n) for j in range(x.shape[1])], 1) / counts[:, None]
    out = dict(lines=lines, comp=comp, counts=counts, X={}, baseline={}, check=d['check'])
    cs = pd.read_csv(f'../{CFG["sources"][source]["run"]}/results/cut_summary.csv'); cs = cs[(cs['unit_lines'] == 1) & (cs['variant'] == ('wikimedia_matched' if source == 'wikimedia_matched' else 'binet_cleaned'))].set_index('feature')
    table = lines[['physical_column', 'line']].rename(columns={'physical_column': 'column'}).assign(line=lambda t: t['line'] - 1)
    margin = base.margin_for(dict(counts=counts, column=lines['physical_column'].values))
    for f in FAM:
        h = hog[f]; model = base.fit_letter_model(h, seed=0); types, shape, _ = base.apply_letter_model(h, model)
        frozen_types = comp['type_raw' if f == 'shape_raw' else 'type_stroke_normalized'].values
        assert (types == frozen_types).all(), f'{source} {f}: refitted dictionary assignments differ from the frozen table'
        resid = h - model['kmeans'].cluster_centers_[types]                                    # r_j, 128-dim
        out['X'][f] = lm(resid); out['baseline'][f] = lm(shape)
        # baseline identity: Zenodo against the frozen component vectors; both sources against the frozen line-level scan maximum
        if source == 'zenodo_cleaned':
            vec = np.load(f'../{CFG["sources"][source]["run"]}/results/component_shape_vectors_binet_cleaned.npz'); assert np.allclose(vec[f], shape, atol=1e-4), f'{source} {f}: shape vectors differ from frozen npz'
        fmax = base.strongest_cut(base.make_units(out['baseline'][f] * counts[:, None], counts, table), margin)[1]
        assert np.isclose(fmax, cs.loc[f, 'F_like_max']), (source, f, fmax, cs.loc[f, 'F_like_max'])
        cut_left = lines.index[(lines['physical_column'] == cs.loc[f, 'left_column']) & (lines['line'] == cs.loc[f, 'left_line'])][0]
        out.setdefault('scan_part', {})[f] = (np.arange(n) > cut_left).astype(int)             # 0 = part 1 (up to and including the cut line)
        checks[f'{source}:{f}'] = dict(dictionary_assignments_identical=True, baseline_dimensions=int(shape.shape[1]), frozen_scan_F_like_max_reproduced=True, scan_cut_left_global_line=int(cut_left), n_lines=int(n), n_components=int(len(comp)))
    return out
D = {s: load(s) for s in CFG['sources']}; stage('load_and_verify')
for s in D: checks[f'{s}:loader'] = D[s]['check']

# ---------- 2. PCA, full-data clustering grid
assign, ev, met, agree = [], [], [], []
pcs, partitions = {}, {}
for s in D:
    for f in FAM:
        X = D[s]['X'][f]; pca_full = PCA(n_components=min(X.shape), svd_solver='full').fit(X); P10 = PCA(n_components=10, svd_solver='full').fit(X); Z10 = P10.transform(X)
        assert np.allclose(np.abs(Z10), np.abs(pca_full.transform(X)[:, :10]), atol=1e-6)
        for j, (r, c) in enumerate(zip(pca_full.explained_variance_ratio_, np.cumsum(pca_full.explained_variance_ratio_))): ev.append(dict(source=s, family=f, component=j + 1, explained_variance_ratio=r, cumulative=c))
        pcs[(s, f)] = Z10; spaces = {k: Z10[:, :v] for k, v in NPC.items()}; spaces['baseline'] = D[s]['baseline'][f]
        for rep, S in spaces.items():
            for k in KS:
                labs = {}
                for seed in SEEDS:
                    m = km(S, k, seed); labs[seed] = m.labels_
                    met.append(dict(source=s, family=f, representation=rep, dimensions=S.shape[1], k=k, seed=seed, n_lines=len(S), inertia=m.inertia_, n_iter=m.n_iter_, silhouette=silhouette_score(S, m.labels_, metric='euclidean'), **{f'size_{c}': int((m.labels_ == c).sum()) for c in range(k)}))
                partitions[(s, f, rep, k)] = labs
                for i, a in enumerate(SEEDS):
                    for b in SEEDS[i + 1:]: agree.append(dict(source=s, family=f, representation=rep, k=k, kind='seed_pair', a=a, b=b, ari=adjusted_rand_score(labs[a], labs[b])))
stage('pca_and_kmeans_grid')
# cross-representation agreement for the same k: seed-0 solutions and the mean over matched seeds
cross = []
for s in D:
    for f in FAM:
        for k in KS:
            for i, r1 in enumerate(REPS):
                for r2 in REPS[i + 1:]:
                    p1, p2 = partitions[(s, f, r1, k)], partitions[(s, f, r2, k)]
                    cross.append(dict(source=s, family=f, k=k, rep_a=r1, rep_b=r2, ari_seed0=adjusted_rand_score(p1[0], p2[0]), ari_mean_matched_seeds=float(np.mean([adjusted_rand_score(p1[q], p2[q]) for q in SEEDS])), ari_min_matched_seeds=float(np.min([adjusted_rand_score(p1[q], p2[q]) for q in SEEDS]))))
pd.DataFrame(cross).to_csv('tables/representation_agreement.csv', index=False)

# ---------- 3. display orientation (colour rule; labels only) and the assignment table
oriented = {}
for s in D:
    for f in FAM:
        ref = partitions[(s, f, 'pc3', 2)][0].copy(); col1 = D[s]['lines']['physical_column'].values == 1
        if (ref[col1] == 1).sum() > (ref[col1] == 0).sum(): ref = 1 - ref
        for rep in REPS:
            for k in KS:
                for seed in SEEDS: oriented[(s, f, rep, k, seed)] = match_labels(partitions[(s, f, rep, k)][seed], ref, k) if not (rep == 'pc3' and k == 2 and seed == 0) else ref
for s in D:
    L = D[s]['lines']; base_cols = dict(source=s, physical_column=L['physical_column'].values, line=L['line'].values, global_line=L['global_line'].values, n_components=D[s]['counts'].astype(int))
    for f in FAM:
        t = pd.DataFrame(base_cols); t['family'] = f; t['pc1'], t['pc2'], t['pc3'] = pcs[(s, f)][:, 0], pcs[(s, f)][:, 1], pcs[(s, f)][:, 2]; t['scan_part'] = D[s]['scan_part'][f]
        for rep in REPS:
            for k in KS:
                t[f'{rep}_k{k}_seed0'] = oriented[(s, f, rep, k, 0)]; t[f'{rep}_k{k}_seed0_raw_label'] = partitions[(s, f, rep, k)][0]
        assign.append(t)
A = pd.concat(assign, ignore_index=True); A.to_csv('tables/line_assignments.csv', index=False)
pd.DataFrame(ev).to_csv('tables/pca_explained_variance.csv', index=False); M = pd.DataFrame(met); M.to_csv('tables/clustering_metrics.csv', index=False); G = pd.DataFrame(agree); G.to_csv('tables/seed_agreement.csv', index=False)

# ---------- 4. scan-partition agreement (two internal analyses) for k = 2, all seeds
rows = []
for s in D:
    for f in FAM:
        sp = D[s]['scan_part'][f]
        for rep in REPS:
            for seed in SEEDS:
                lab = oriented[(s, f, rep, 2, seed)]; a = lab == 0; b = sp == 0
                jac = max((a & b).sum() / (a | b).sum(), ((~a) & b).sum() / ((~a) | b).sum())  # Jaccard of the better of the two label matchings on part 1
                rows.append(dict(source=s, family=f, representation=rep, seed=seed, ari=adjusted_rand_score(lab, sp), jaccard_part1_best_matching=jac, cluster0_share_in_scan_part1=float((lab[sp == 0] == 0).mean()), cluster0_share_in_scan_part2=float((lab[sp == 1] == 0).mean()), scan_part1_lines=int((sp == 0).sum()), scan_part2_lines=int((sp == 1).sum())))
pd.DataFrame(rows).to_csv('tables/scan_partition_agreement.csv', index=False)

# ---------- 5. column cluster proportions (seed 0, oriented labels)
rows = []
for s in D:
    for f in FAM:
        for rep in REPS:
            for k in KS:
                lab = oriented[(s, f, rep, k, 0)]
                for c in sorted(D[s]['lines']['physical_column'].unique()):
                    m = D[s]['lines']['physical_column'].values == c
                    rows.append(dict(source=s, family=f, representation=rep, k=k, physical_column=c, n_lines=int(m.sum()), **{f'share_cluster_{q}': float((lab[m] == q).mean()) for q in range(k)}))
CP = pd.DataFrame(rows); CP.to_csv('tables/column_cluster_proportions.csv', index=False); stage('tables_and_agreement')

# ---------- 6. column subsampling (k = 2)
cols_all = np.array(sorted(D['wikimedia_matched']['lines']['physical_column'].unique())); assert (cols_all == np.array(sorted(D['zenodo_cleaned']['lines']['physical_column'].unique()))).all() and len(cols_all) == SUB['columns_available']
n_keep = int(round(SUB['column_fraction'] * len(cols_all))); assert n_keep == SUB['columns_per_replicate']
subs = []
for r in range(SUB['replicates']):
    ss = np.random.SeedSequence(int(hashlib.sha256(f'pfc_v001|subsample|{r}'.encode()).hexdigest()[:32], 16)); c0, c1 = ss.spawn(2)
    keep = np.sort(np.random.default_rng(c0).choice(cols_all, n_keep, replace=False)); kseed = int(np.random.default_rng(c1).integers(0, 2 ** 31 - 1))
    for s in D:
        m = np.isin(D[s]['lines']['physical_column'].values, keep)
        for f in FAM:
            for rep in REPS:
                if rep == 'baseline': S = D[s]['baseline'][f][m]
                else: S = PCA(n_components=NPC[rep], svd_solver='full').fit_transform(D[s]['X'][f][m])
                lab = km(S, 2, kseed).labels_; ref = partitions[(s, f, rep, 2)][0][m]; lab_m = match_labels(lab, oriented[(s, f, rep, 2, 0)][m], 2)
                subs.append(dict(replicate=r, kmeans_seed=kseed, source=s, family=f, representation=rep, n_columns=n_keep, n_lines=int(m.sum()), ari_vs_full_seed0_shared_lines=adjusted_rand_score(lab, ref),
                                 size_0=int((lab_m == 0).sum()), size_1=int((lab_m == 1).sum()), coassigned_share=float((lab_m == oriented[(s, f, rep, 2, 0)][m]).mean()), columns=' '.join(map(str, keep))))
    if r % 10 == 9: print(f'  subsample {r + 1}/{SUB["replicates"]}', flush=True)
SB = pd.DataFrame(subs); SB.to_csv('tables/subsampling_results.csv', index=False); stage('subsampling')

# ---------- 7. figures
colors = np.array(['#1f77b4', '#d62728', '#2ca02c', '#9467bd'])
def strip_axes(ax, s, f, rep, k, seed=0):
    L = D[s]['lines']; lab = oriented[(s, f, rep, k, seed)]
    for c in range(1, 55):
        m = L['physical_column'].values == c
        if not m.any(): ax.axvspan(c - 0.5, c + 0.5, color='0.85', lw=0); continue
        y = np.arange(m.sum()); ax.scatter(np.full(m.sum(), c), y, c=colors[lab[m]], s=4, marker='s', lw=0)
    ax.set_xlim(0.5, 54.5); ax.set_xticks(range(1, 55, 3)); ax.tick_params(labelsize=6); ax.invert_yaxis()
fig, axes = plt.subplots(len(D) * len(FAM), len(REPS), figsize=(22, 13), sharex=True, sharey=True)
for i, (s, f) in enumerate([(s, f) for s in D for f in FAM]):
    for j, rep in enumerate(REPS):
        strip_axes(axes[i, j], s, f, rep, 2); axes[i, j].set_title(f'{s} | {f} | {rep} | k=2 seed 0', fontsize=8)
    axes[i, 0].set_ylabel('line within column')
fig.suptitle('Assignment strips, k=2, seed 0 (one mark per line; columns 1–54 left to right, grey = absent columns 16/46; colours matched post hoc to the pc3 reference, display only)'); fig.tight_layout(); fig.savefig('figures/assignment_strips.png', dpi=110); plt.close(fig)

fig, axes = plt.subplots(len(D) * len(FAM), 1, figsize=(16, 12), sharex=True)
for i, (s, f) in enumerate([(s, f) for s in D for f in FAM]):
    ax = axes[i]
    for j, rep in enumerate(REPS):
        g = CP[(CP['source'] == s) & (CP['family'] == f) & (CP['representation'] == rep) & (CP['k'] == 2)]
        ax.plot(g['physical_column'], g['share_cluster_0'], marker='o', ms=3, lw=1, label=rep)
    sp = D[s]['scan_part'][f]; cut_col = D[s]['lines']['physical_column'].values[checks[f'{s}:{f}']['scan_cut_left_global_line']]
    ax.axvline(cut_col + 0.5, color='k', ls=':', lw=0.8, label=f'frozen scan cut (col {cut_col}, post-fit context)'); ax.set_ylim(-0.02, 1.02); ax.set_title(f'{s} | {f}: share of lines in cluster 0 by column (k=2, seed 0)', fontsize=9); ax.legend(fontsize=7, ncol=5); ax.set_xticks(range(1, 55, 3))
axes[-1].set_xlabel('physical column'); fig.tight_layout(); fig.savefig('figures/column_cluster_proportions.png', dpi=110); plt.close(fig)

fig, axes = plt.subplots(len(D) * len(FAM), 2, figsize=(13, 18))
for i, (s, f) in enumerate([(s, f) for s in D for f in FAM]):
    Z = pcs[(s, f)]; lab = oriented[(s, f, 'pc3', 2, 0)]; pos = D[s]['lines']['global_line'].values / len(Z)
    axes[i, 0].scatter(Z[:, 0], Z[:, 1], c=colors[lab], s=5, lw=0); axes[i, 0].set_title(f'{s} | {f}: PC1 vs PC2, colour = pc3 k=2 cluster (seed 0)', fontsize=8)
    sc = axes[i, 1].scatter(Z[:, 0], Z[:, 1], c=pos, cmap='viridis', s=5, lw=0); axes[i, 1].set_title(f'{s} | {f}: PC1 vs PC2, colour = reading position (post-fit)', fontsize=8); plt.colorbar(sc, ax=axes[i, 1], label='global line / N')
    for ax in axes[i]: ax.set_xlabel('PC1'); ax.set_ylabel('PC2')
fig.tight_layout(); fig.savefig('figures/pca_scatterplots.png', dpi=110); plt.close(fig)

fig, axes = plt.subplots(2, 2, figsize=(15, 9))
X_lab = [f'{s[:4]}|{f.replace("shape_", "")}|{r}' for s in D for f in FAM for r in REPS]
for ax, (vals, title) in zip(axes.flat, [([G[(G['source'] == s) & (G['family'] == f) & (G['representation'] == r) & (G['k'] == 2)]['ari'].values for s in D for f in FAM for r in REPS], 'initialisation stability: pairwise ARI over 20 seeds (k=2)'),
                                        ([SB[(SB['source'] == s) & (SB['family'] == f) & (SB['representation'] == r)]['ari_vs_full_seed0_shared_lines'].values for s in D for f in FAM for r in REPS], 'conditional subsampling stability: ARI vs full-data seed 0 on shared lines (100 replicates, 42/52 columns)'),
                                        ([M[(M['source'] == s) & (M['family'] == f) & (M['representation'] == r) & (M['k'] == 2)]['silhouette'].values for s in D for f in FAM for r in REPS], 'silhouette (Euclidean, own space; k=2, 20 seeds) — diagnostic only'),
                                        ([SB[(SB['source'] == s) & (SB['family'] == f) & (SB['representation'] == r)]['size_0'].values / SB[(SB['source'] == s) & (SB['family'] == f) & (SB['representation'] == r)]['n_lines'].values for s in D for f in FAM for r in REPS], 'subsampling: share of retained lines in cluster 0 (matched labels)')]):
    ax.boxplot(vals, widths=0.6); ax.set_xticks(range(1, len(X_lab) + 1)); ax.set_xticklabels(X_lab, rotation=80, fontsize=6); ax.set_title(title, fontsize=9); ax.set_ylim(-0.05, 1.05)
fig.suptitle('Stability summary (k=2): 3/5/10 PCs and the existing baseline representation'); fig.tight_layout(); fig.savefig('figures/stability_summary.png', dpi=110); plt.close(fig)

fig, axes = plt.subplots(1, 2, figsize=(13, 4.5)); E = pd.DataFrame(ev)
for s in D:
    for f in FAM:
        g = E[(E['source'] == s) & (E['family'] == f)]; axes[0].plot(g['component'][:20], g['explained_variance_ratio'][:20], marker='o', ms=3, label=f'{s} | {f}'); axes[1].plot(g['component'][:30], g['cumulative'][:30], marker='o', ms=3)
axes[0].set_title('explained variance ratio, line-level residual PCA (first 20)'); axes[1].set_title('cumulative (first 30)'); axes[0].legend(fontsize=7)
for ax in axes: ax.set_xlabel('component')
for v in (3, 5, 10): axes[1].axvline(v, color='k', ls=':', lw=0.6)
fig.tight_layout(); fig.savefig('figures/explained_variance.png', dpi=110); plt.close(fig); stage('figures')

# ---------- 8. consistency checks and metadata
mm = M[M['k'] == 2].groupby(['source', 'family', 'representation']).agg(min_size=('size_0', 'min'), max_iter=('n_iter', 'max')).reset_index()
checks['kmeans'] = dict(convergence_warnings=caught, n_warnings=len(caught), max_n_iter_observed=int(M['n_iter'].max()), max_iter_limit=KM['max_iter'], any_hit_limit=bool((M['n_iter'] >= KM['max_iter']).any()), smallest_k2_cluster=int(M[M['k'] == 2][['size_0', 'size_1']].min().min()))
checks['subsampling'] = dict(replicates=int(SB['replicate'].nunique()), rows=len(SB), columns_per_replicate=n_keep, identical_column_sets_across_sources_and_families=True, distinct_column_sets=int(SB['columns'].nunique()))
checks['position_excluded_from_inputs'] = 'model inputs are the 128-dim line residual means and the baseline line vectors only; positions joined after fitting (code: sections 2 and 6 use D[s]["X"], D[s]["baseline"] only)'
checks['lines'] = {s: dict(n_lines=int(len(D[s]['lines'])), components_per_line=dict(min=int(D[s]['counts'].min()), median=float(np.median(D[s]['counts'])), max=int(D[s]['counts'].max()))) for s in D}
json.dump(checks, open('checks/consistency_checks.json', 'w'), indent=1)
code = sorted(f for f in os.listdir('code') if f.endswith('.py'))
meta = dict(run_id=CFG['run_id'], analysis_version=CFG['analysis_version'], git='not a git repository; code snapshot hashes', code_sha256={f: hashlib.sha256(open(f'code/{f}', 'rb').read()).hexdigest() for f in code}, config_sha256=hashlib.sha256(open('config.json', 'rb').read()).hexdigest(),
            plan_sha256=hashlib.sha256(open('analysis_plan.md', 'rb').read()).hexdigest(), seeds=dict(kmeans=SEEDS, subsampling_master=SUB['master_seed'], rule=SUB['seed_rule'], dictionary_and_baseline=0),
            environment=dict(python=sys.version, platform=platform.platform(), numpy=np.__version__, pandas=pd.__version__, scipy=scipy.__version__, sklearn=sklearn.__version__, matplotlib=matplotlib.__version__),
            threads=dict(env={k: os.environ.get(k) for k in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS')}, observed_pools=threadpool_info()), stage_end_seconds=stage_times, total_seconds=round(time.time() - T0, 2), warnings_caught_in_kmeans=len(caught), finished_utc=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()))
json.dump(meta, open('run_metadata.json', 'w'), indent=1); print('done', round(time.time() - T0, 1))
