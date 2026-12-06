# Review provenance (workstream A)

- Sampling: `sampling_table.csv`, seed 20261006, six random shared columns per stratum (1-18, 19-36, 37-54) excluding the targeted columns 25-30; targeted columns audited separately; columns 16 and 46 as a Wikimedia-only coverage check; image-quality extremes from frozen segmentation tables, listed separately.
- Materials prepared: blind full-resolution views (no line IDs), views with detected lines, contact sheets of all columns in both sources, `annotation_template.csv`.
- Reference annotations: **none**. The author decided on 6 October 2026 not to annotate. No automated proposal, equal line count or agent inspection is recorded as a reference annotation.
- Consequence: A3 (error measurement) and A4 (downstream sensitivity to verified errors) are **blocked_pending_annotations**. The earlier agent-side visual checks (columns 24-30 in comparison_v2 and partition_agreement) are informal and are not reused as ground truth here.
- Status of every template row: `unreviewed`.
