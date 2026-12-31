# CyberReliability — research reproducibility software

[![DOI](https://zenodo.org/badge/github/1491758882.svg)](https://doi.org/10.5281/zenodo.25069084)

**Version 1.2.0 — Reviewer 2 reproducibility update (31 December 2026).** This version adds post-hoc aggregate checks and sampling-provenance documentation; the previously archived versions remain unchanged. The version-specific archive is [Zenodo v1.2.0 (DOI 10.5281/zenodo.25829674)](https://doi.org/10.5281/zenodo.25829674), corresponding to the [GitHub v1.2.0 tag](https://github.com/dgaliatsatos2010/CyberReliability/releases/tag/v1.2.0) at commit `c4ae9cb0856fecf37e8e24069720464c522f8fad`. The DOI was recorded on `main` after archival; the tag and archived ZIP are unchanged. Previous versions: [v1.1.0](https://doi.org/10.5281/zenodo.25811668), [v1.0.0](https://doi.org/10.5281/zenodo.25069085); [concept DOI](https://doi.org/10.5281/zenodo.25069084). This package preserves analysis scripts and aggregate result artifacts for the JCP manuscript, *Beyond Predictive Accuracy in Intrusion Detection: A Bayesian Reliability Framework for Domain Conflict, Feature-Space Ambiguity and Cross-Network Generalization*.

## Scope
690,000 sampled NetFlow records and a separate, reduced-feature external stress test of 43,009 labeled IoT-23 records. The IoT-23 experiment does not validate the original 13-feature detector. No claim of superiority, deployment safety, or a full SciMLRigorBench audit is made.

## Inputs and permissions
No raw source or target logs, row-level predictions, malware executables or packet captures are distributed in this candidate. Retain the original research archives privately. The author confirmed MIT licensing of the original software code on 2026-12-10. See LICENSE. The MIT grant does not relicense third-party datasets, underlying records or third-party materials; their original terms apply. The included aggregate result artifacts are supplied for research transparency. Exact sampled inputs are not distributed, and an independent exact replay requires lawful access to those matching samples. Historical SHA256SUMS files refer to the full original archives, not this reduced code-only candidate. FILE_PROVENANCE.csv records the copied members and their digests.

Source: University of Queensland Cyber Research Centre, https://www.cyber.uq.edu.au/project/machine-learning-based-nids-datasets
External: IoT-23, https://doi.org/10.5281/zenodo.4743746
Original IoT-23 input: the six labeled logs, with capture assignments and hashes in the private validation archive. Local hashes do not authenticate the remote originals.

## Reproduce the main analyses
Python 3.13.5 was used with pinned versions in CyberStableBN_frozen_external/requirements.txt. Install the requirements in a virtual environment. For older exploratory stages, see their individual requirements and README files.

1. Extract the original v0.5 archive into this root, retaining its `CyberStableBN_v05/` directory. This supplies all five exact source sample files, plus historical prediction arrays. Do not commit the data files. Extract original v0.6/v0.7 archives as necessary for dependent exploratory scripts.
2. Extract `IoT23_six_labeled_captures.zip` from the private IoT-23 validation archive and place it in `CyberReliability_IoT23_validation/`. Do not commit that archive. The source digests and evaluator digest are verified by the frozen evaluator.
3. From this root, run:

```
python CyberStableBN_frozen_external/evaluate.py --source CyberStableBN_v05 --output replay_outputs/iot23 --target CyberReliability_IoT23_validation/IoT23_six_labeled_captures.zip
python CyberStableBN_ambiguity_decomposition/decompose.py --root . --output replay_outputs/decomposition
python CyberStableBN_prior_sensitivity/prior_sensitivity.py --root . --output replay_outputs/prior
python CyberReliability_concentration_and_manuscript_plan/concentration.py --root . --output replay_outputs/concentration
```

The four commands were executed during the 2026-12-09 audit using the original code and exact sampled source files. Eight CSVs matched byte-for-byte; the audit JSON differed only at a logistic threshold by approximately 2.21e-14 without changing any reported metric. See FINAL_AUDIT.json. Some historical exploratory scripts may require additional original archives and path setup; the entire historical pipeline has not been rerun as a single fresh raw-data-to-results workflow.

## Reviewer-requested analyses (v1.1.0)

The folder [reviewer_revision](reviewer_revision/README.md) contains the original retained December 30, 2026 post-hoc reanalysis scripts, aggregate CSVs, environment information and SHA-256 manifest. It includes a source-only HGB sensitivity analysis, metric-configuration replay, paired vector-cluster bootstrap, per-domain AURC, individual/pairwise concentration sensitivity, paired capture bootstrap and leave-one-capture-out analysis, and an integer-count nominal coverage audit. No independent new capture was acquired. The frozen v1.0.0 evaluator, original result artifacts and original tag are unchanged. The two corrected nominal vector-coverage macro values are 84.3640% (previously 84.5307%); the original metric archive remains available. The reviewer-analysis README's historical Table 9 is Table 13 in the revised manuscript. The other new numerical tables are Tables 3–4, 6–7, 9–10 and 14.

To verify the revision artifact digests (not scientific validity), run `cd reviewer_revision && sha256sum -c SHA256SUMS.txt`. The top-level RELEASE_SHA256SUMS.txt, FILE_PROVENANCE.csv and verify_release.py describe the historical original code-only archive; they are not a full manifest or verifier of the new GitHub-generated v1.1.0 source archive. The revision scripts require retained exact samples and selected private historical artifacts. No additional raw source data, logs, row-level predictions, or model-fitting data are redistributed. See the separate revision README for commands and caveats.

## Reviewer 2 reproducibility clarification (v1.2.0)

See [reviewer2_revision](reviewer2_revision/README.md). This addition reproduces the six-capture and composition-stratified IoT-23 contrasts, captures the exceptional cases, extracts the two different baseline configurations, checks the macro cost formula, and reconstructs the deterministic BoT-IoT sampling positions with a digest and provenance record. The original complete BoT raw archive was not matched to those positions. No raw inputs, row-level predictions or logs are redistributed; the frozen evaluator and historical results are unchanged. Run the provided replay and SHA-256 checks as described in the folder README. From the repository root, `sha256sum -c REVIEWER2_RELEASE_SHA256SUMS.txt` verifies the new files and release metadata for the checked-out revision. The manifest on the tag covers the frozen archive; the manifest on `main` includes the post-archival README and citation metadata updates.

## Historical manuscript review (v1.0.0)
TABLE9_CHECK.csv compares the 25 numerical cells in the final IoT-23 method table with the recomputed values at the printed precision. The initial reference ledger was for an earlier 52-reference manuscript; the revised manuscript contains 55 bibliography entries. The old ledger is historical, not a verification of the revised reference list. The repository is https://github.com/dgaliatsatos2010/CyberReliability. The GitHub release is https://github.com/dgaliatsatos2010/CyberReliability/releases/tag/v1.0.0. For a citation of the exact archived release, use DOI 10.5281/zenodo.25069085. The official integration badge points to the concept DOI. The v1.0.0 tag is unchanged. For v1.1.0, cite the version-specific Zenodo DOI 10.5281/zenodo.25811668. The concept DOI resolves across versions. These DOI documentation changes are on `main`; the published release tags and their archives are unchanged. See CITATION.cff for citation metadata and PUBLICATION_GATES.md for unresolved reproducibility limitations.
