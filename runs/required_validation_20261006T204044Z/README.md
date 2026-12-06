# required_validation_20261006T204044Z

Follow-up validation of the frozen 1QIsa-a analyses per `CODING_AGENT_REQUIRED_VALIDATION.md`. Start with `validation_report.md`; the plan is `analysis_plan.yaml` (with one dated amendment).

## Execution order (from this folder; Python `/home/roy/FS/miniconda3/bin/python`)
    python code/segmentation_audit_tooling.py        # A: sample, views, template (writes private imagery under segmentation_audit/private_not_for_sharing)
    python code/b1_permutation_audit.py               # B1 (run with PYTHONPATH=code)
    python code/b2_calibration.py                      # B2: 6,300 simulated replicates, resumable; 3 min on 16 workers
    python code/b3_summarise.py                        # B3
    python code/b4_model_comparison.py                 # B4
Workstream C (`sheets/`) and D (`reporting/`) were produced by inline scripts recorded in the console history; their outputs are tables derived from frozen files only.

## Reuse and refits
- Reused: measurement cache of the full Wikimedia run (positions, lines, raw HOG), frozen line tables and component shape vectors of both runs.
- Refitted: the matched representation (checked equal to the frozen scan maxima), B2 nuisance parameters, every learned quantity inside B4 training folds (Wikimedia). Zenodo B4 uses the frozen representation (leakage caveat). This is not a new image-to-results run.

## Blocked
- A3/A4: no human reference annotations (author decision, 6 October 2026).
- Sheet-adjusted models: map unverified; split at sheet boundaries not identifiable.

## Environment, timings
B2: 2026-10-06T20:45:09Z to 20:48:09Z, 181 s wall, peak 403 MB (`evidence/b2_gnu_time.txt`). Other stages run in seconds. Seeds: 20261006 (sampling), 0 (B2, B4). Threads: not set; 16-process pool for B2. Python 3.12.9, numpy 2.4.6, scikit-learn 1.6.1, scipy 1.15.2. Warnings were suppressed on the console with -W ignore for the stage scripts (no computation changed).
