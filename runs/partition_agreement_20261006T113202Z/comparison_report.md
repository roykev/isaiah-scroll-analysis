# Partition agreement between the Wikimedia and Zenodo analyses

Run `partition_agreement_20261006T113202Z`, 6 October 2026. Exploratory. All numbers are pair-counting Jaccard (J) and adjusted Rand index (ARI) between **scan-derived positional partitions**: each frozen run's strongest single cut at one-line units. No clustering-derived partition exists for both sources, so that comparison is `not_available`. Score signs are reported separately and are not a clustering solution.

## 1. Column level (primary)

Universe: 52 physical columns (1–54 without 16 and 46). Homogeneous rule: a column intersected by either cut is `mixed` and excluded from both sides.

| Feature | Wikimedia matched cut | Zenodo cleaned cut | Retained | n11 / n10 / n01 / n00 | J | ARI | Columns assigned differently |
|---|---|---|---|---|---|---|---|
| Stroke width | 29:1 \| 29:2 | 29:18 \| 29:19 | 51 of 52 (29 mixed in both) | 627 / 0 / 0 / 648 | 1.000 | 1.000 | none |
| Raw shape | 25:32 \| 26:1 | 29:14 \| 29:15 | 51 of 52 (29 mixed in Zenodo) | 555 / 72 / 72 / 576 | 0.794 | 0.774 | 26, 27, 28 |
| Stroke-normalized shape | 25:32 \| 26:1 | 29:17 \| 29:18 | 51 of 52 (29 mixed in Zenodo) | 555 / 72 / 72 / 576 | 0.794 | 0.774 | 26, 27, 28 |

- The common universe is the same 51 columns for all three features, so the common-universe sensitivity equals the table.
- Majority rule (mixed columns assigned by the majority of their lines): stroke width J 0.925 / ARI 0.923 (column 29 falls on different sides: 1 of 30 lines in part 1 for Wikimedia against 18 of 30 for Zenodo); raw shape 0.798 / 0.778; stroke-normalized 0.744 / 0.710 (column 29 also differs).
- Full Wikimedia (54 fitted) against matched Wikimedia (52 fitted), scored on shared columns: J = ARI = 1 for all features under the homogeneous rule (raw shape excludes column 26, mixed in the full run; majority rule puts it on different sides, J 0.925).

These values restate the cut positions: for a single cut, the pair counts depend only on how many retained columns lie between the two cuts. Columns far from both cuts (here 48 of 51) are coassigned identically whatever the cuts, which is why J stays near 0.8 with three columns in disagreement.

## 2. Line level (852 accepted one-to-one pairs, 55% of Wikimedia lines)

| Feature | Lines in different parts | n11 / n10 / n01 / n00 | J | ARI |
|---|---|---|---|---|
| Stroke width | 17 | 174,037 / 7,038 / 7,157 / 174,294 | 0.925 | 0.922 |
| Raw shape | 104 | 146,794 / 43,472 / 34,320 / 137,940 | 0.654 | 0.571 |
| Stroke-normalized shape | 107 | 145,861 / 44,405 / 35,310 / 136,950 | 0.647 | 0.560 |

Coverage: 29 columns contribute lines (the 24 equal-count columns and the three reviewed ones, 24–26, plus 28–31 which have equal counts); 23 unequal-count columns contribute none. Columns 24–31 around the cuts are fully covered. Lines with more accepted pairs weigh more.

## 3. Where the disagreement is: column-specific J_c

J_c counts the pairs with at least one line in column c and the other anywhere among the accepted lines. For a single cut, a column whose lines all sit on the same side in both sources still has J_c below 1 whenever some other column disagrees; J_c therefore has one level for the "far" columns and drops where the sources assign lines differently.

| Feature | J_c of columns far from both cuts | Columns with J_c below 0.5 (value; lines in different parts) |
|---|---|---|
| Stroke width | 0.95 | 29 (0.28; 17 of 30) |
| Raw shape | 0.75 (before the cuts) / 0.79 (after) | 26 (0.11; 30 of 30), 27 (0.11; 29 of 29), 28 (0.10; 31 of 31), 29 (0.40; 14 of 30) |
| Stroke-normalized | 0.75 / 0.79 | 26 (0.11), 27 (0.11), 28 (0.11), 29 (0.34; 17 of 30) |

So the two sources differ on exactly the lines of columns 26–28 (all of them, for the shape features) and on about half of column 29 (the upper half, which the Zenodo cut leaves in part 0). Nothing else differs. A Jaccard computed only inside each column cannot show this: within-column J is 1 for columns 26–28 because both sources keep each of them in one piece, and 0.48–0.49 only for column 29.

## 4. Held-out score signs (descriptive extra, not a partition)

On the accepted pairs, the share of lines whose raw-shape held-out score has the same sign in both sources is below 0.7 in 13 of 29 covered columns, including 24–29. Line-by-line correlation of the scores within a column is weak (median Pearson 0.28). Scores covary across the scroll but not line by line; whatever the two sources share is mostly the between-part difference.

## 5. Interpretation, restrained

- The partitions agree on 48 of 51 retained columns and disagree on columns 26–28 (shape features) and part of column 29. That was already visible in the cut tables; the indices give it standardised denominators.
- High agreement far from the cuts is a property of single-split partitions, not evidence for the split's cause or for writer identity.
- Line-level numbers depend on 55% coverage concentrated in equal-count columns; the uncovered columns are all far from the cuts, so adding them would raise J for the shape features without changing where the disagreement is.
- Two automatic line alignments failed inspection; the accepted correspondence rests on equal line counts (a weak but verified rule) and on three columns aligned by eye.

Figures: `figures/assignment_strips.png|svg` (aligned assignment strips, cuts marked, no imagery), `figures/line_agreement_three_panel.png|svg` (global metrics with coverage; J_c along the scroll; line-by-line coassignment disagreement matrix with an inset for columns 25–30).
