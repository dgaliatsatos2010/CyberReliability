# Reviewer 2 reproducibility clarification (v1.2.0)

Post-hoc descriptive and methodological checks for the CyberReliability manuscript. This addition preserves the published v1.0.0 and v1.1.0 snapshots and the frozen evaluator, predictions, rankings and primary six-capture contrast. No model is retrained. No raw source inputs, target logs, or row-level predictions are included.

## Reproduce

From the repository root, using Python and NumPy 2.3.5 / pandas 2.2.3 (see requirements.txt):

```sh
python -m pip install -r reviewer2_revision/requirements.txt
python reviewer2_revision/replay_reviewer2.py --output /tmp/cyberreliability-r2
cd reviewer2_revision
sha256sum -c SHA256SUMS.txt
```

Compare the five generated outputs (four CSVs and the BoT sampling manifest) to the archived outputs. The optional `--pilot-archive PATH` verifies the original private pilot ZIP's metadata and retained sample digest and label counts. The verification accompanying this release used that option. Without the private ZIP, only the deterministic position reconstruction and public aggregate replay are executable. The raw BoT source ZIP was unavailable for a matched feature/label replay; the manifest is not proof of full raw-to-sample reproducibility.

## Evidence and interpretation

- `iot_subgroup_contrasts.csv` derives equal-capture means from the 60 archived capture-method-weighting rows in `reviewer_revision/iot_replayed_metrics.csv`, byte-identical to the frozen target metrics. Support minus confidence vector-weighted AURC is +0.2642 (two benign-only captures), −0.0533 (four mixed-label captures), +0.0526 (all six; prespecified). The subgroup comparison is post-hoc, not a population test.
- `iot_capture_details.csv` specifies the evaluation units and records the limited feature diversity of Malware 8-1 and AUROC 0.0000 / 100% false clears at nominal 80% vector coverage for both confidence and support in Malware 42-1. The row-based NB support false-clear value at that nominal coverage differs (0% due to deferral); do not generalize the vector-weighted result to all coverage/weighting choices.
- `baseline_configurations.csv` extracts the feature-novel macro values from v0.5 and v0.6. The v0.5 NB uses the empirical class prior; v0.6 pooled NB uses equal class priors. v0.5 equal-prior Stable BN averages structures from seeds 17, 43 and 91; downstream v0.6/0.7/0.8 reuse seed 17. The cost stage further applies source-based probability calibration; these are distinct configurations, not inconsistent target weights.
- `cost_formula_replay.csv` recomputes eight macro costs from the archived v0.8 class-specific error and deferral fractions at k=10 and nominal 80% batch coverage. For every domain, C_bal = (k*FC + FA + 0.25*(D0+D1))/2. FC, FA, D0 and D1 use full class-specific denominators. Equal-target averaging commutes with the linear cost formula. The maximum replay difference is floating-point roundoff.
- In the existing `CyberStableBN_v08/cost_audit.py`, q_min and q_max are the range of pooled and individual-source calibration mappings. The robust action is alert if 1-q_min <= k*q_max, otherwise clear. The unpenalized selection score is min(1-q_min,k*q_max); the width-penalty score (historical policy name `conflict_penalty`) adds 0.5*(q_max-q_min). Lower scores are prioritized. This changes ranking, not the action rule. In the feature-novel population the Stable cost is 0.45862 (penalized) vs 0.50095 (unpenalized); in the full population it is 0.49241 vs 0.48128. This is not a uniform improvement or a safety guarantee.
- The frozen two-feature evaluator applies log1p to raw packet total cut points 1, 2, 4, 8, 16, 32, 64, 256, not those integers directly on the log scale.
- `bot_sampling_manifest.json` records the original sampling metadata and the SHA-256 digest of the 30,000 source-row positions reconstructed using seed 19, chunk size 200,000 and smallest global uniform priorities across 37,763,497 positions. The original retained pilot counts (102 benign, 29,898 malicious) were verified from its private CSV. Source-level counts are recorded from the original manifest, not independently re-counted. The original raw archive was unreadable at the expansion stage. Exact raw feature/label regeneration has not been verified.

The root historical RELEASE_SHA256SUMS and original manifests remain historical. The new reviewer2 manifest records only this addition; the top-level REVIEWER2_RELEASE_SHA256SUMS covers the new files and updated release metadata. SHA-256 checks establish byte integrity, not scientific replication or validated deployment safety.
