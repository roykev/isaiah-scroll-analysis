# wikimedia_matched_20261005T150210Z

Supplemental Wikimedia run on the 52 physical columns shared with the frozen Zenodo cleaned run (1–54 without 16 and 46). Post-freeze sensitivity analysis, designed after a disagreement between runs was seen; exploratory.

- **Reused, after verification:** per-component measurements and raw descriptors from the Wikimedia run's own feature cache (signature matches crops, extraction code and package versions; all 47,405 retained components equal the full run's exported measurements). This is a cache reuse, recorded in `results/run_metadata.json`.
- **Refitted here:** letter types, PCA, standardisations, scans, cuts, part centroids, and all of these again inside every column-held-out and sheet-held-out fold. Columns 16 and 46 were removed before any fit.
- **Code:** four unchanged copies plus one new file, `code/matched_run.py` (`evidence/code_diff.txt`).
- **Command** (from this folder): see `evidence/command.txt`. Paths to the two earlier runs are arguments.
- **Run:** exit status 0; 113 s wall clock; 743 s user CPU; peak memory 599 MB; no thread variables set; no warnings; seed 0; 10,000 permutations per test (six tests), 1,000 bootstrap resamples per feature and scheme.
- **Checks:** 12 of 12 passed (`results/consistency_checks.json`).
- **Admissible cuts:** margin 179 lines in both runs; first and last admissible cut unchanged (7:4 and 48:13); 1,191 admissible cuts against 1,251.
- **Gaps:** cuts between 15 and 17, and between 45 and 47, are labelled as bridging a missing column.
- **Sheet map:** the unverified hand-made map; sheets 5 and 14 are incomplete here.
- No comparison with other runs is made in this folder.
