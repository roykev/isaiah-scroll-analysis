# required_validation_b4_20261006T210729Z

Corrected rerun of workstream B4 only (see `b4_corrections_frozen.md`, written and hashed before the run). Earlier runs preserved; B2/B3 untouched.

    python code/b4_model_comparison.py      # from this folder; reads the frozen matched/Zenodo results and the Wikimedia measurement cache
Inputs: `../wikimedia_matched_20261005T150210Z/results/{line_features.csv,component_features.csv.gz}`, `../isaiah_run_20261005T112916Z/results/cache/letters_c12.npz`, `../zenodo_isaiah_20261005T142538Z/results/{line_features.csv,component_features.csv.gz,component_shape_vectors_binet_cleaned.npz}`.
Report: `b4_report.md`. Exit status 0; 30 s; seed 0; no threads set.
