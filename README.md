# Great Isaiah Scroll (1QIsa-a): unsupervised line-level analysis

Code for *Revealing spatial structure in the Great Isaiah Scroll through minimalist unsupervised analysis* (originally assembled from the working revision of 12 October 2026; V18 submission materials added December 2026). It covers column- and line-level letter-shape extraction, held-out side assignment, validation and calibration, position-free unit analyses, and the scripts that build the manuscript's figures and tables.

**Status:** a research archive, not a packaged release. Each run folder keeps the code exactly as it was frozen when that run was made, so the same pipeline file can appear in several runs. Nothing was re-executed when this repository was assembled.

## PLOS ONE submission materials (V18)

The [original analysis snapshot](https://github.com/roykev/isaiah-scroll-analysis/tree/0c5320d03f525216a6e3af4d1107c041bedd26e1) is the revision cited in the manuscript. The [V18 supporting materials](publication/v18/README.md) reproduce the contents of S2 File and extend that snapshot.

- [Appearance analysis](publication/v18/appearance/README.md) includes the exploratory position and appearance comparisons in S1 File, Appendix D, Table D. [Summary results](publication/v18/appearance/results/summary.csv) include pooled and fold-level comparisons.
- [Main figure scripts](publication/v18/figures/README.md) generate Figs 1–6 from the public Wikimedia photograph and saved numerical inputs.
- [Sensitivity results](publication/v18/sensitivity/) contain configuration settings, column profiles and agreement statistics, including the 24-pixel patch analysis.
- [Numerical tables](publication/v18/tables/) provide archived outputs for the reported analyses.

Use separate Python 3.12 environments for the appearance and figure workflows. Run scripts in a working copy because they write outputs. To check the archived files, run `cd publication/v18 && sha256sum --check SHA256SUMS.txt` from the repository root.

The [Wikimedia photograph](https://commons.wikimedia.org/wiki/File:Great_Isaiah_Scroll.jpg) and [cleaned comparison dataset](https://doi.org/10.5281/zenodo.4469996) are obtained from their original providers. The Zenodo DOI identifies the comparison dataset.

## Layout

| Path | Contents |
|---|---|
| `pipeline/` | Core pipeline: `scroll.py` (column level), `scroll_lines.py` (line level, baseline), `scroll_lines_v4.py` (revision v4, 5 Oct 2026; see `CHANGELOG_v4.md`) and `test_scroll_lines_v4.py`. |
| `outputs/` | Small tables and JSON from the baseline and v4 pipeline runs. Images, caches and `.npz`/`.gz` files are left out. |
| `runs/<name>_<UTC timestamp>/` | One folder per analysis run: `code/` (frozen snapshot), `README.md`/`analysis_plan.md`, config, `evidence/` and the numerical `tables/`. Figures, review zips and private overlays are left out. |
| `manuscript_tools/` | Figure, table and manuscript-assembly scripts, plus the later analyses `reverse_location_v001/v002` and `step_coordinate_correction_v001`. Manuscript text is not included. |
| `publication/v18/` | S2 File of the V18 submission, byte for byte: appearance analysis, main figure scripts, sensitivity results and numerical tables (see above). |
| `data/README.md` | Where to get the source images and features. **No source data is included.** |
| `PROVENANCE.csv` | Every file considered: where it came from, where it went, and why it was included or left out. |

## Runs (chronological)

| Date | Run | Purpose |
|---|---|---|
| 5 Oct | `isaiah_run_20261005T112916Z` | v4 pipeline on the full-scroll photograph |
| 5 Oct | `zenodo_isaiah_20261005T142538Z` | Same analysis on the Zenodo BiNet images |
| 5 Oct | `comparison_*`, `wikimedia_matched_*` | Wikimedia vs Zenodo comparison, matched columns |
| 6 Oct | `partition_agreement_*` | Agreement between partitions |
| 6 Oct | `required_validation_*`, `required_validation_b4_*` | Permutation audit, calibration, model comparison (B1–B4) |
| 8 Oct | `followup_validation_*`, `layout_features_*` | Shape prediction, sensitivity, photography, layout features |
| 8 Oct | `validation_stage3_v001…v003` | Stage 3 validation; v003 holds the corrected calibration |
| 8–9 Oct | `position_free_clustering_v001`, `position_free_units_v002`, `position_free_trend_v003`, `…_local_trend_v004`, `…_single_line_v005`, `…_five_line_v006` | Position-free unit/PCA analyses and trends |
| 11 Oct | `manuscript_evidence_v001` | Consolidation of claims and evidence for the manuscript |
| 11 Oct | `line_measurement_profiles_v001`, `component_autocorrelation_v001`, `periodicity_cross_line_v001` | Line measurement profiles, autocorrelation, periodicity |

Start with each run's `README.md`. The manuscript evidence notes describe which earlier results were later corrected.

## Setup

```bash
python3.12 -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt
```

Get the data as described in `data/README.md`. Run the v4 tests with `python pipeline/test_scroll_lines_v4.py`.

## Known limitations

- Several scripts contain absolute paths from the author's machine (`/home/roy/...`). Pass paths on the command line where a script supports it, or edit them.
- Run scripts expect to be started from their own run folder, because they import siblings with `sys.path.insert(0, 'code')`. Several also need parent runs' outputs or the source imagery.
- Fig 3: the numerical provenance was unresolved when this archive was first assembled. It has since been traced to saved tables (see `AUDIT.md`), and `publication/v18/figures/` regenerates the figure from those tables. Its original run environment was not recorded; later same-code checks are separately documented.
- Tables larger than 5 MB are left out (bootstrap/permutation replicates). See `PROVENANCE.csv`.

## License

The code is under the MIT License (see `LICENSE`). Data is not covered; see `data/README.md`.

## Saved-output replay (7 December 2026)

The revised requirements install in a clean Python 3.12 environment. The OpenCV distribution pin is `5.0.0.93` (runtime version `5.0.0`). Plotting versions are pinned to the environment that reproduced S7–S11 exactly. This is a reconstructed environment, not an original run record.

```bash
python reproduce/render_supplement.py --output replay
python pipeline/test_scroll_lines_v4.py
```

The replay rebuilds S6 from two saved consensus matrices and S7–S11 from saved scores. S7–S11 are byte-identical to the manuscript-submission rasters; file hashes are in `reproduce/supplement_replay_comparisons.json`. No image extraction or PCA/model refitting is performed. The pipeline test script passes its four runnable checks. Its crop-dependent cache-signature check is skipped because the input crops are absent, although the runner still prints "passed" for it (see `reproduce/pipeline_test.log`). This does not establish full image-to-results reproducibility.

`reproduce/full_wikimedia_vector_metadata.json` records author-verified dimensions for an excluded local NPZ and its archived manifest hash; the binary was not independently inspected here.
