# S5 Fig: render and verify

Recovered S5 rendering code ("Statistical support and cut-location stability") and its checks, from the 6 Dec 2026 S5 verification. `render_s5.py` isolates the relevant sections of `../visual_sources/recovered/refine_axes_evidence.py` (statistics) and `add_results_visuals.py` (PDF-to-PNG export). `render_s5_corrected.py` draws the proposed full-range version, Columns 1–54, with unchanged data.

The scripts read `./data/`. Copy the five inputs from the frozen run first:

```bash
mkdir -p data
cp ../../runs/isaiah_run_20261005T112916Z/results/{permutation_null,permutation_tests,bootstrap_cuts,line_features,cut_scan_curves}.csv data/
pip install -r requirements.txt
python render_s5.py && python verify_s5.py && python verify_corrected.py
```

`verify_s5.py` passes 27 of 28 checks. The single failure is expected and asserted: the original bootstrap panels show only Columns 20–34. That omits 3 of the 1,000 normalized-shape resamples (Columns 8–9) and clips Column 20. `verify_corrected.py` confirms that all 54 bins in each corrected panel sum to 100%. Nothing is resampled or refitted. See `AUDIT.md`.
