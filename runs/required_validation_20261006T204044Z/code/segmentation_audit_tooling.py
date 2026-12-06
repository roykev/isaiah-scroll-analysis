"""Workstream A tooling: seeded review sample, contact sheets, overlays and an annotation template. No feature scores or cut results are read."""
import os, numpy as np, pandas as pd, cv2
R = '..'; OUT = 'segmentation_audit'; PRIV = os.path.join(OUT, 'private_not_for_sharing')
rng = np.random.default_rng(20261006)
shared = [c for c in range(1, 55) if c not in (16, 46)]
targeted = [25, 26, 27, 28, 29, 30]
rows = []
for lo, hi in ((1, 18), (19, 36), (37, 54)):
    pool = [c for c in shared if lo <= c <= hi and c not in targeted]
    for c in sorted(rng.choice(pool, 6, replace=False)):
        rows.append(dict(physical_column=int(c), stratum=f'{lo}-{hi}', selection='random', pool_size=len(pool)))
for c in targeted: rows.append(dict(physical_column=c, stratum='25-30', selection='targeted_localization_audit', pool_size=6))
for c in (16, 46): rows.append(dict(physical_column=c, stratum='coverage_check', selection='wikimedia_only_coverage_check', pool_size=2))
sample = pd.DataFrame(rows)
# image-quality extremes from frozen segmentation tables only
zq = pd.read_csv(f'{R}/zenodo_isaiah_20261005T142538Z/results/segmentation_qc.csv'); zq = zq[zq['variant'] == 'binet_cleaned']
zm = pd.read_csv(f'{R}/zenodo_isaiah_20261005T142538Z/results/input_manifest.csv'); zm = zm[zm['variant'] == 'binet_cleaned']
wq = pd.read_csv(f'{R}/isaiah_run_20261005T112916Z/results/component_accounting.csv'); wq = wq[wq['column'] != 'all'].astype({'column': int})
wl = pd.read_csv(f'{R}/isaiah_run_20261005T112916Z/results/line_features.csv'); wpl = wl.groupby('column')['components'].mean()
extremes = {('zenodo_cleaned', 'lowest ink share'): int(zm.loc[zm['ink_share'].idxmin(), 'physical_column']), ('zenodo_cleaned', 'highest ink share'): int(zm.loc[zm['ink_share'].idxmax(), 'physical_column']),
            ('zenodo_cleaned', 'fewest retained components per line'): int(zq.loc[zq['mean_retained_per_line'].idxmin(), 'physical_column']),
            ('wikimedia', 'fewest retained components per line'): int(wpl.idxmin()), ('wikimedia', 'most components outside text lines'): int(wq.loc[wq['outside_text_lines_only'].idxmax(), 'column'])}
for (src, crit), c in extremes.items():
    rows.append(dict(physical_column=c, stratum='image_quality_extreme', selection=f'targeted_extreme: {src}, {crit}', pool_size=52))
sample = pd.DataFrame(rows); sample['already_in_random_or_targeted'] = sample.duplicated('physical_column', keep='first')
sample.to_csv(f'{OUT}/sampling_table.csv', index=False)
# annotation template: one row per source and column to review; reviewer fills reference lines
tmpl = [dict(source=s, physical_column=c, reference_line_id='', path_or_region='', status='unreviewed', ambiguity_reason='', reviewer_id='', reviewed_at='')
        for c in sorted(set(sample['physical_column'])) for s in ('wikimedia', 'zenodo_cleaned') if not (s == 'zenodo_cleaned' and c in (16, 46))]
pd.DataFrame(tmpl).to_csv(f'{OUT}/annotation_template.csv', index=False)
# full-resolution views with detected-line overlays (private: Zenodo imagery), plus a plain view without line IDs for blind annotation
wc = pd.read_csv(f'{R}/isaiah_run_20261005T112916Z/results/letter_features.csv.gz')
os.makedirs(f'{PRIV}/views_blind', exist_ok=True); os.makedirs(f'{PRIV}/views_with_detected_lines', exist_ok=True)
for c in sorted(set(sample['physical_column'])):
    a = cv2.imread(f'{R}/isaiah_run_20261005T112916Z/columns/col_{c:02d}.png'); cv2.imwrite(f'{PRIV}/views_blind/wikimedia_col{c:02d}.png', a)
    g = wc[wc['column'] == c]; a2 = a.copy()
    for ln, d in g.groupby('line'):
        y = int((d['y'] + d['h'] / 2).median()); cv2.line(a2, (0, y), (a2.shape[1], y), (0, 140, 255), 1); cv2.putText(a2, str(ln + 1), (2, y + 5), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 255), 2)
    cv2.imwrite(f'{PRIV}/views_with_detected_lines/wikimedia_col{c:02d}.png', a2)
    if c not in (16, 46):
        p = f'{R}/zenodo_isaiah_20261005T142538Z/acquisition/extracted/images/1QIsaa_col{c:02d}_cleaned.pbm'
        b = cv2.imread(p, 0); cv2.imwrite(f'{PRIV}/views_blind/zenodo_cleaned_col{c:02d}.png', b)
        o = f'{R}/zenodo_isaiah_20261005T142538Z/overlays_private/binet_cleaned_col{c:02d}.png'
        cv2.imwrite(f'{PRIV}/views_with_detected_lines/zenodo_cleaned_col{c:02d}.png', cv2.imread(o))
# contact sheets of all columns, both sources (private)
def sheet(paths, name, h=700):
    tiles = []
    for p, label in paths:
        im = cv2.imread(p); im = cv2.resize(im, (max(1, im.shape[1] * h // im.shape[0]), h), interpolation=cv2.INTER_AREA)
        cv2.putText(im, label, (6, 28), cv2.FONT_HERSHEY_SIMPLEX, 0.9, (200, 0, 200), 2); tiles.append(cv2.copyMakeBorder(im, 0, 0, 0, 8, cv2.BORDER_CONSTANT, value=(0, 0, 0)))
    cv2.imwrite(f'{PRIV}/{name}', np.hstack(tiles))
for k in range(0, 54, 9):
    cols = [c for c in range(k + 1, k + 10) if c <= 54]
    sheet([(f'{R}/isaiah_run_20261005T112916Z/columns/col_{c:02d}.png', str(c)) for c in cols], f'contact_wikimedia_{cols[0]:02d}_{cols[-1]:02d}.png')
    zc = [c for c in cols if c in shared]
    if zc: sheet([(f'{R}/zenodo_isaiah_20261005T142538Z/overlays_private/binet_cleaned_col{c:02d}.png', str(c)) for c in zc], f'contact_zenodo_{zc[0]:02d}_{zc[-1]:02d}.png')
open(f'{OUT}/review_provenance.md', 'w').write("""# Review provenance (workstream A)

- Sampling: `sampling_table.csv`, seed 20261006, six random shared columns per stratum (1-18, 19-36, 37-54) excluding the targeted columns 25-30; targeted columns audited separately; columns 16 and 46 as a Wikimedia-only coverage check; image-quality extremes from frozen segmentation tables, listed separately.
- Materials prepared: blind full-resolution views (no line IDs), views with detected lines, contact sheets of all columns in both sources, `annotation_template.csv`.
- Reference annotations: **none**. The author decided on 6 October 2026 not to annotate. No automated proposal, equal line count or agent inspection is recorded as a reference annotation.
- Consequence: A3 (error measurement) and A4 (downstream sensitivity to verified errors) are **blocked_pending_annotations**. The earlier agent-side visual checks (columns 24-30 in comparison_v2 and partition_agreement) are informal and are not reused as ground truth here.
- Status of every template row: `unreviewed`.
""")
print(sample.to_string())
