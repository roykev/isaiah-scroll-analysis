# GitHub preparation — Great Isaiah Scroll

Status: inventory and proposed structure, not a runnable release. No repository has been created or published. No image-to-results rerun has been performed.

## Source manuscript
Revealing spatial structure in the Great Isaiah Scroll through minimalist unsupervised analysis. Working scientific revision: 12 October 2026.

## Available evidence
Code snapshots exist in the uploaded validation_stage3 v001/v002/v003, position_free_units v002, position_free_clustering v001, trend, manuscript_evidence and line_measurement_profiles archives. code_inventory.csv records every Python member and its SHA-256 without choosing among historical versions.

The 12 October S2_numerical_tables.zip contains 16 entries. Its earlier README explicitly identifies the tables as a subset, not the complete image-to-results archive. Complete coverage of all manuscript claims remains unverified.

## Proposed repository structure
- README.md: scope, installation, source acquisition, commands and expected outputs.
- src/: selected, reconciled analysis code.
- configs/: manuscript-specific settings and seeds.
- data/README.md: source URLs, versions, hashes and access/reuse conditions.
- results/: permitted numerical outputs supporting the manuscript.
- figures/: rendering scripts and links to their exact input tables.
- environment/: verified dependency specification.
- provenance/: source-to-result mapping and checksums.

## Release blockers
1. Identify the authoritative original project/code version. Multiple snapshots cannot be treated as one coherent release without comparison.
2. Resolve parent-run dependencies. The manuscript_evidence README explicitly omits parent runs required to re-execute it. The clustering README likewise requires sibling frozen runs and local imagery.
3. Supply or regenerate required measurements/caches from documented source inputs; verify paths and commands from a clean checkout.
4. Resolve legacy Fig 3 numerical provenance, still flagged in the latest revision notes.
5. Audit each reported figure/table against numerical inputs; identify superseded calibration outputs explicitly.
6. Verify source-image redistribution and figure-reuse terms. The evidence README reports a restriction for Zenodo images; this is a source-package assertion, not an independently verified licensing determination. Do not bundle source images until resolved.
7. Agree a code license and pin a release matching the final submission. No license has been selected.

## Next input
An existing GitHub URL, or the authoritative local project archive including run configurations and required outputs. Preserve originals; do not include credentials or private_not_for_sharing folders. The review archives already present need not be uploaded again.
