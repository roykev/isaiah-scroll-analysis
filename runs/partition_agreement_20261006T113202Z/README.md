# partition_agreement_20261006T113202Z

Pair-counting Jaccard and adjusted Rand index between frozen analyses of 1QIsa-a, following `jaccard_ari_coding_spec.md`. Exploratory; motivated by observed cross-source results. No threshold is a success requirement.

## Inputs (read only; hashes before and after in `input_manifest.csv`, all unchanged)
- `wikimedia_matched_20261005T150210Z` (52 fitted columns), `zenodo_isaiah_20261005T142538Z` (variant `binet_cleaned` only), `isaiah_run_20261005T112916Z` (full Wikimedia, sensitivity only), `comparison_v2_20261005T150752Z` (column-correspondence evidence).
- Scan-derived partitions only: each source's own frozen strongest cut at one-line units. No model was refit, no cut changed.
- Clustering-derived partitions: `not_available` (no independently fitted clustering exists for the Zenodo images).

## Commands (from this folder)
    python compare_partitions.py --wikimedia-run ../wikimedia_matched_20261005T150210Z --wikimedia-full ../isaiah_run_20261005T112916Z \
        --zenodo-run ../zenodo_isaiah_20261005T142538Z --comparison-v2 ../comparison_v2_20261005T150752Z \
        --config partition_agreement_config.json --output . --runs-dir .. --line-review line_review.csv
    python column_incident_jaccard.py
    python test_compare_partitions.py
Without `--line-review` the line stage uses only the equal-count rule. The analysis repeats identically (tested).

## Line correspondence (the gate for the line analysis)
- Equal line counts in both sources (24 columns): the monotone one-to-one diagonal, accepted by rule R1; verified by eye in columns 27, 28, 29, 30.
- Unequal counts: an automatic geometric alignment was tried (vertical position, length, right margin; three variants) and misplaced the skips in every inspected column (24, 26), so it is exported as a proposal only and **not accepted**. Columns 24, 25 and 26 were aligned by eye (`line_review.csv`, frozen and hashed before metrics). The other 23 unequal columns are unreviewed and contribute no line pairs.
- Result: 852 accepted pairs = 55% of Wikimedia lines; coverage per column in `line_correspondence_coverage.csv`. Columns 24–31 are fully covered.
- The review sheets (`private_not_for_sharing/`) show source imagery and stay local.

## Outputs
`agreement_metrics.csv` (all comparisons, with N, coverage, group sizes, T, n11/n10/n01/n00, status), `unit_assignments.csv`, `contingency.csv`, `excluded_units.csv`, `column_correspondence.csv`, `line_correspondence.csv`, `line_correspondence_coverage.csv`, `column_incident_jaccard.csv` (J_c), `per_column_line_disagreement.csv`, `per_column_score_sign_agreement.csv` (separately labelled extra: score signs are not a clustering solution), `checks.json`, `run_metadata.json`, `comparison_report.md`, `figures/`.

## Limits
- Single-cut partitions: the metrics are a function of the distance between the two cuts and of how many units lie near them; they measure reproducibility of a grouping, not correctness, writer identity or number of writers.
- Pairs share units and are dependent: no confidence intervals or tests. ARI's chance correction does not account for spatial dependence.
- Lines with more accepted pairs weigh more; coverage is uneven (55% overall, 0% in 23 columns).
- Column numbering: the available checks support consistent numbering; not all 52 columns were visually verified.
