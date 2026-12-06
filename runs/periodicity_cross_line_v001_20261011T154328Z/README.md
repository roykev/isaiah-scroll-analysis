# periodicity_cross_line_v001_20261011T154328Z

Does stroke width or ink darkness cycle across lines, as periodic re-dipping might produce? All periods from about 1.3 to 15 lines are scanned, at line and component level. Sources: the Wikimedia photograph (54 columns; width, darkness, ink grey) and the Zenodo cleaned images (52 columns; width). Exploratory; the manuscript was not modified.

**Result:** no cyclic pattern at any tested period in either source. There is only persistence between neighbouring lines and slow drift at half-column scale. A regular ±0.2 SD (about ±3 grey levels) darkness cycle would have been detected.

Start with `report.html` (self-contained) or `report.md`.
- `figures/A–E`: PNG + SVG.
- `tables/`: all statistics, with pair counts, null bands and power.
- `code/periodicity.py`, `code/build_html.py`, `config/config.json`.
- `analysis_plan.md`: frozen before execution; frozen text in `evidence/analysis_plan_as_frozen.md`; deviations appended, including N3 and the user's clarification that 100 was only an example.
- `run_metadata.json`, `evidence/`: hashes, checks, logs, timings, environment.

**Not in the ZIP:** the frozen column crops (derived from the Wikimedia image), `letter_features.csv.gz`, the Zenodo `component_features.csv.gz` and the feature cache. They are referenced with SHA-256 in `evidence/input_manifest_before.csv`.
