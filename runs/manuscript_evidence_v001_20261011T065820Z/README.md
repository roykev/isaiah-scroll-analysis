# manuscript_evidence_v001_20261011T065820Z — evidence package for the next manuscript revision

**Post-review consolidation of existing outputs.** No new experiments, no retuning, no new features, clustering, simulations, permutations or bootstraps. The manuscript was not edited. No statistical value, boundary or preferred model was treated as a target.

Central objective preserved: accessible public imagery and classical unsupervised methods give useful spatial profiling, with an explicit assessment of reliability.

## Read in this order
1. `comparison_report.md`
   - §1 inputs and unavailable items
   - §2 step-coordinate correction
   - §3 Fig 6
   - §4 supplementary predictive tables
   - §5 unresolved validation
   - §6 discrepancies in existing runs
2. `manuscript_evidence.csv` — claim | supporting run/table/fields | numerical result | scope/limitation | placement (21 rows).
3. `proposed_text.md` — Results paragraph, Fig 6 caption, abstract/conclusion corrections.
4. `appearance_analysis_audit.md` — existing appearance analyses, the exact gap, and a minimal follow-up specification (not executed).
5. `analysis_plan.md` — written and hashed before execution, with deviations appended. The frozen text is `evidence/analysis_plan_as_frozen.md` (sha256 a947c496…, reproduced).

## Completed
- **Inputs frozen.** 91 input files were hashed before and after execution (identical). The whole `runs/` tree (1,551 files) was hashed at session start and after packaging (identical, `evidence/runs_tree_integrity.txt`). No frozen run was modified.
- **Step correction (exploratory v004 S4 only).**
  - Frozen v004 values reproduced exactly.
  - All four frozen step cuts split a physical column.
  - Corrected boundaries (`physical_column >= right_column`) are 19|20 (Wikimedia, both families) and 26|27 (Zenodo, both families). Next-best boundaries are within 1–4 % RSS.
  - Gaps at 16 and 46 are flagged.
  - Ramp and bootstrap results are reused and labelled as conditional ramp-only summaries.
  - The stage-3 predictive pipeline is not changed.
- **Fig 6.** Built from stage-3 v001 training-only fold losses (verified unchanged by v003): step, linear and natural cubic spline vs constant; three responses × two sources; six fold ratios plus pooled component-weighted R; side labels "x % · k/6". PNG (300 dpi), SVG and PDF in `figures/`. The loss convention was confirmed, and R reproduces `s3_summary.pooled_ratio` to 1e-15.
- **Supplementary predictive tables** (`tables/supp_predictive_all_targets.csv`): full vector, projected axis and PCA-1/3/5/10, all models, every fold.
- **Evidence table, proposed text, appearance audit, validation status.**

## Reused, not recomputed
- Stage-3 v001 predictive losses.
- v004 ramp fits and bootstrap intervals, and v004 permutation p-values.
- Clustering v001 metrics.
- v002–v006 PCA/trend tables.
- comparison_v2 and partition-agreement metrics.
- Follow-up sensitivity and appearance tables.
- Stage-3 v003 calibration statements.

## Unavailable or unresolved (reported, not substituted)
- **Supplied "corrected v004 step-coordinate results": not found anywhere on disk.** The correction was recomputed deterministically from frozen v002 scores (closed-form least squares, no randomness) after the frozen numbers were reproduced.
- **Existing Fig 6 assets or figure code: none exist.** The stage-3 fig1 has no archived script. Fig 6 code is new (`code/consolidate.py`) and plots existing numbers only.
- **v005 / v006** have no report, no manifest and empty console logs. Their tables are hashed here.
- **Sheet map:** read by eye from the Wikimedia photograph and unverified. No authoritative source is documented. Files and provenance are in `inputs_copied/sheet_maps/`.
- **Reference segmentation annotations: none.** Segmentation accuracy is unmeasured (`inputs_copied/segmentation_audit/`).
- **Photographic acquisition independence: not documented.** No external generalisation is claimed. Stage-3 v003's "two independent photographs" is unsupported.
- **Position beyond appearance:** not answered by existing work (see audit). The follow-up is specified, not run.
- The reference draft `/home/roy/Downloads/isaiah_research_paper_draft(1).md` (2026-10-05) predates the later runs. If a newer manuscript exists, the corrections in `proposed_text.md` should be mapped onto it.

## Contents
| Path | What |
|---|---|
| `tables/fig6_data.csv` | Fig 6 numbers: fold ratios, pooled R, % reduction, folds improved, n_components per fold |
| `tables/supp_predictive_all_targets.csv` | All targets and models (supplement) |
| `tables/v004_S4_step_corrected.csv` | Corrected step vs frozen v004, with ramp results reused |
| `tables/v004_S4_step_rss_profile_corrected.csv` | RSS for every corrected candidate boundary (left/right column, gap flag, v004 midpoint and whether it split a column) |
| `tables/appearance_audit_derived_ratios.csv` | Ratios derived arithmetically from existing p3 fold rows |
| `figures/fig6_predictive_ratios.{png,svg,pdf}` | Fig 6 |
| `code/consolidate.py` | Step correction, Fig 6, tables, consistency checks, timings |
| `code/check_evidence.py` | Re-reads source tables to verify quoted numbers |
| `code/build_evidence_csv.py` | Writes `manuscript_evidence.csv` |
| `config/config.json` | All settings. **Seeds: none — no random numbers are drawn.** |
| `evidence/` | Input manifests (before/after), whole-tree integrity, consistency checks (31) and number checks (19), console logs, GNU time output, environment, timings, frozen plan, output manifest |
| `inputs_copied/` | Sheet-map files and provenance; segmentation-audit template and provenance (small text files) |

## Reproduce
From this folder, with the parent runs at `../`:
```
OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 python code/consolidate.py
python code/check_evidence.py
python code/build_evidence_csv.py
```
Environment: Python 3.12.9 (Anaconda), numpy 2.4.6, pandas 2.3.3, scipy 1.15.2, matplotlib 3.11.2 (`evidence/environment.txt`).

## Omitted from the ZIP (dependencies, by reference)
- **Parent runs are required to re-execute**; paths and hashes are in `evidence/input_manifest_before.csv`.
- **Source imagery is not included:**
  - Wikimedia `Great_Isaiah_Scroll.jpg` (sha256 093dee0b…).
  - The Zenodo 1QIsaa BiNet images (DOI 10.5281/zenodo.4469996; the dataset terms forbid redistribution).
  - Column crops, overlays and `private_not_for_sharing/` folders.
- **Large caches and archives are not included:** `.npz` caches, permutation/replicate CSVs, and earlier run ZIPs.
- None of these is needed to read the package. Only the parent-run CSVs listed in the input manifest are needed to re-execute it.

Timing: see `evidence/timings.txt`.
