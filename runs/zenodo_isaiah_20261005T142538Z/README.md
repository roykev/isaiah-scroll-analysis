# zenodo_isaiah_20261005T142538Z

Standalone analysis of the 1QIsaa column images in Zenodo record 4469996 with the corrected line-level method. Status: complete and frozen. Findings are in `report.md`.

## Scope and exclusions
- Same physical manuscript as earlier work with this method; another image representation. Not independent-manuscript validation and not writer identification.
- Every learned quantity was fitted on these images only. The process opened no project file outside this folder (traced; `evidence/file_access_summary.json`).
- Not read: any image, crop, cache, model, result or boundary from earlier runs; the archive's Hinge and Adjoined feature files; transcriptions; pretrained models.
- The inputs themselves were produced upstream by a neural binarisation (BiNet).

## Retrieval (source images are not redistributed here)
The dataset's terms ask users not to pass the data on and to refer others to the record. Obtain your own copy:

    curl -L -o 1QIsaa-data.tar.gz https://zenodo.org/api/records/4469996/files/1QIsaa-data.tar.gz/content
    md5sum 1QIsaa-data.tar.gz      # 5e92e30b5c4668c726b60378fde896a3
    sha256sum 1QIsaa-data.tar.gz   # 892be600e2f7de2350b165acb97327670145dbfa6dc2aa559afa7dbc4051e98c
    tar -xzf 1QIsaa-data.tar.gz -C <folder>

Record: https://zenodo.org/records/4469996 (DOI 10.5281/zenodo.4469996). Retrieved for this run at 2026-10-05T14:25:38Z. Cite Popović, Dhali and Schomaker as the dataset README asks.

`acquisition/` (archive and extracted files) and `overlays_private/` and `precheck/overlays_private/` (segmentation overlays, which show the source images) stay local and must be left out of anything shared.

## Commands actually run
Python: `/home/roy/FS/miniconda3/bin/python` (3.12.9). Working directory: this folder.

    # 1. preprocessing only, to inspect segmentation before any scan
    python code/zenodo_isaiah.py --images-dir <data>/images --config config.json --output-dir precheck/results --overlay-dir precheck/overlays_private --run-id precheck --stage preprocess
    # 2. the clean run (launched once through evidence/launch.py, which adds strace and GNU time)
    python -u code/zenodo_isaiah.py --images-dir acquisition/extracted/images --config config.json --output-dir results --overlay-dir overlays_private --run-id zenodo_isaiah_20261005T142538Z
    # 3. checks and tests
    python evidence/consistency_checks.py
    python code/test_zenodo_isaiah.py

The exact command line is in `evidence/command.txt`. No baseline path exists in the command or the code path used.

## Run facts
| | |
|---|---|
| Exit status | 0 |
| UTC start / end | 2026-10-05T14:34:38Z / 2026-10-05T14:40:00Z |
| Wall clock, launch to exit | 321.7 s (includes the tracing wrapper; download and extraction excluded) |
| CPU time | 1,952 s user, 47 s system |
| Peak resident memory | 887,992 kB |
| Machine | Intel Core i7-12700F, 12 cores / 20 logical CPUs, 32 GB RAM, Ubuntu 24.04, native |
| Threads | No thread variable set; OpenBLAS and OpenCV pools as recorded in `results/run_metadata.json` |
| Computation | CPU only: the code path uses NumPy, OpenCV, SciPy, scikit-image, scikit-learn and pandas |
| Seed | 0 |
| Resampling | 10,000 permutations per test (12 tests); 1,000 bootstrap resamples per variant, representation and scheme |
| Feature caches | Disabled; everything computed from the images |
| Warnings | 0 captured (warnings were not suppressed) |

## Deviations and notes
- The preprocessing stage was run once on `data/1QIsaa-data/images` (the user's copy) and the clean run on `acquisition/extracted/images` (downloaded for this run). The two folders are file-for-file identical by SHA-256.
- The scale reference (36 px line pitch) is the default constant in the inherited segmentation code.
- The sheet map is unverified and used only for auxiliary sheet-based tests.
- `scroll_lines_v4.held_out_analysis` is reused as is; its baseline-comparison export and its `run()` entry point are not called.
- The synthetic-page tests write temporary files outside this folder (system temp) and read no real image.
- Tracing covered file opens of the analysis process tree only.
- The analyst knew earlier findings on this manuscript; operational isolation does not make the run blind.

## Contents
| Path | Contents |
|---|---|
| `report.md` | Standalone findings |
| `config.json` | Frozen settings |
| `code/` | Three inherited scripts (unchanged), `zenodo_isaiah.py`, `test_zenodo_isaiah.py` |
| `results/` | Tables, figures, `run_metadata.json`, `consistency_checks.json` |
| `evidence/` | Command, console log, timing, GNU time, file-access trace and summary, environment, hashes, preprocessing freeze note |
| `SHA256SUMS.txt`, `freeze_manifest.json` | Integrity and run identity |

Not started, by design: comparison with the earlier run or the literature, and cross-source transfer.
