# Changelog

## [1.2.0] — 2026-12-31

- Added reviewer2_revision with public aggregate replay, capture composition and exceptional capture results, baseline configuration comparison, cost formula replay, BoT-IoT deterministic position reconstruction and SHA-256 manifest.
- Documented width-penalty selection, raw packet-count log1p thresholds and limitations of source-file reproduction.
- No refitting, raw-input redistribution, frozen evaluator changes, or changes to historical results/tags.

## [1.1.0] — 2026-12-30

Reviewer-requested reproducibility update for the revised CyberReliability manuscript.

- Added `reviewer_revision/` with four Python scripts, full-precision aggregate CSVs, environment and SHA-256 checksums.
- Added source-only histogram gradient boosting tuning and metric-configuration replay.
- Added paired exact-vector cluster bootstrap, per-domain AURC and vector-concentration sensitivity (individual and pair removals).
- Added six-capture descriptive bootstrap, leave-one-capture-out results and exact integer-count nominal coverage check. Corrected the reported vector-weighted nominal coverage for NB random and balanced logistic from 84.5307% to 84.3640%.
- Preserved the original frozen evaluator, original target evaluation artifact files and the v1.0.0 tag. This is post-hoc conditional evaluation, not independent replication or operational safety validation. No raw data, logs or row-level scores are distributed.

## [1.0.0] — 2026-12-10

Original research software release; archival DOI: https://doi.org/10.5281/zenodo.25069085.
