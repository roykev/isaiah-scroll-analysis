# Preprocessing freeze

Written 2026-10-05T14:34:38Z, after the preprocessing-only stage (`precheck/`) and before any cut scan, permutation, bootstrap or held-out evaluation was computed on these images.

## What was inspected
- `precheck/results/input_manifest.csv` and `segmentation_qc.csv`.
- Overlays of the fixed sample (columns 1, 7, 13, 20, 26, 32, 38, 44, 51) for binet_cleaned; columns 20, 26, 32 of the same sample for binet_direct; and all flagged columns (cleaned 54; direct 37 and 54).

## Observations
- 104 image files: 52 per variant. Physical columns 16 and 46 have no file in either variant. No file is named twice, no two files of a variant have equal decoded pixels, and the highest thumbnail correlation between two files of a variant is 0.65, so no duplicate was detected by the frozen rule. (The publication accompanying the data is reported to say that columns 15 and 47 stand in for 16 and 46; no such substitute files exist in the archive.)
- All files decode as P4 with ink as the minority value; the independent decoder agrees with OpenCV on every file.
- binet_cleaned: line segmentation follows the visible text lines in every inspected column. Short lines and paragraph breaks are handled. A few interlinear insertions are left outside lines, as intended.
- binet_cleaned column 54 is flagged: 18 lines and a line pitch of 107 px against a variant pitch of 80 px. The image is the end of the scroll and its writing appears larger in the image than in other columns. Under the single per-variant scale its components are measured at a larger relative size. Kept, by the frozen rule.
- binet_direct: images contain, besides the target column, parts of neighbouring columns, sheet edges, a ruler and plate numbers. Text of neighbouring columns is segmented into the same lines and is retained as components of the target column. Ruler and edge marks form a few spurious lines at the top or bottom of some columns. This is the stated nature of the direct variant and is the reason it is the sensitivity analysis and not the primary one.
- binet_direct column 37 is flagged for 21% of components outside text lines; column 54 for line count and pitch.

## Decisions
- No file excluded. No setting changed. `config.json` is unchanged since it was written.
- Eligible input: all 52 files of each variant.
- Any later change to preprocessing is a separate exploratory run.

## Identities at freeze
    1856be148216a7224c6f1051db2b77003de5283297546c462fded7fa2b454d6f  config.json
    4ceb1dfef87568662714b269eb48bb26ed98ed955fb1988a539d7812aaddb450  code/scroll_lines.py
    1be8b507b3c683ce5ba19a9120576d3cc8b878ac7bcb8f0b6e7b408f6ccbb731  code/scroll_lines_v4.py
    8f7f79b39fcb36a610f8c42d3277e200476901ce1df5e735f471c08034d4619e  code/scroll.py
    248f71b7124c0eaa9b4e696ea6c5d9c9e9b17cfc7a6f936591618210f1fabb76  code/test_zenodo_isaiah.py
    e8fbd767035dde460e1a416b9b6bf0bd99592cd915bc9fbd583bca84e09b1c31  code/zenodo_isaiah.py
