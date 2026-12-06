# validation_stage3_v001_20261008T071144Z

Stage-3 validation (v001): training-only shape prediction in both sources, spacing as target and predictor, dependence-aware calibration. Read `comparison_report.md` first; plan in `analysis_plan.md`; prior-analysis reconciliation in `reconciliation.md`.

## Reproduce (from this folder; Python `/home/roy/FS/miniconda3/bin/python`, packages in `evidence/pip_freeze.txt`)
    python code/s3_shape_prediction.py      # needs the frozen runs listed in evidence/input_manifest.csv at ../<run>/
    python code/s4_spacing.py
    python code/s5_calibration.py --pilot && python code/s5_calibration.py && python code/s5_summarise.py
Inputs are frozen run outputs (hashes in `evidence/input_manifest.csv`); the Zenodo images are retrieved as described in `../zenodo_isaiah_20261005T142538Z/README.md`. Seeds 0. Warnings not suppressed (none emitted).

## Versions
Analysis stage3 v001; code snapshot in `code/` (no git; SHA-256 in `evidence/run_metadata.json`); configuration `config.json`; output schema 1; parent runs listed in `run_metadata.json`.

## Status
Complete. One interruption of the simulation (resumed from saved replicates) and one code-error failure of s4 (rerun), both recorded in `evidence/timings.txt` and `comparison_report.md` section 6. Section 6 of the plan (combined representation) and representation-learning calibration were not run (stated omissions).
