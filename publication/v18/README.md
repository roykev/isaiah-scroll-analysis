# S2 File | Numerical tables and reproducibility materials

The tables and evidence_consolidation_20261011 folders contain archived numerical outputs. See S1 File for model specifications. The appearance folder provides the exploratory test described in Appendix D, including Table D source values in results/summary.csv and the predictions behind them. The figures folder regenerates the six main figures. Each folder contains its own instructions. Extract the full archive before running scripts. Do not combine the separate dependency environments.

Primary photograph by Ardon Bar Hama, via https://commons.wikimedia.org/wiki/File:Great_Isaiah_Scroll.jpg
Download https://upload.wikimedia.org/wikipedia/commons/3/31/Great_Isaiah_Scroll.jpg
SHA-256 093dee0b11bfff857edd495d7ba702ea168b81cc6d5de409dee614d01041d0a2
Cleaned comparison images and associated data by Popović, Dhali and Schomaker, https://doi.org/10.5281/zenodo.4469996
Analysis repository https://github.com/roykev/isaiah-scroll-analysis/tree/0c5320d03f525216a6e3af4d1107c041bedd26e1

The original data sources are external. This archive contains no source photographs or archived binary caches. It covers saved numerical results and the follow-up workflow. See the repository for the wider pipeline. SHA256SUMS.txt lists file integrity checks.

## Parameter sensitivity

The sensitivity folder reproduces runs/followup_validation_20261008T062105Z/sensitivity/ at commit 0c5320d03f525216a6e3af4d1107c041bedd26e1. Join p2_configurations.csv (parameters and cuts) and p2_agreement.csv (correlations) by config_id, source, and feature. The 81 combinations include the baseline. Each has 52 physical columns in p2_column_profiles.csv. For Wikimedia-only threshold variants, cross_source_config identifies the Zenodo baseline comparison. These sensitivity profiles are separate from the primary column-level comparison.
