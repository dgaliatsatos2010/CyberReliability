# CyberReliability — research reproducibility software

[![DOI](https://zenodo.org/badge/github/1491758882.svg)](https://doi.org/10.5281/zenodo.25069084)

**Status: GitHub release v1.0.0 published.** The Zenodo record (confirmed from the published record shown by the author) identifies [10.5281/zenodo.25069085](https://doi.org/10.5281/zenodo.25069085) as the DOI for version 1.0.0, published on 10 December 2026, and [10.5281/zenodo.25069084](https://doi.org/10.5281/zenodo.25069084) as the concept DOI for all versions. The archived release identifies commit `b69d606`. This package preserves analysis scripts and aggregate result artifacts for the JCP manuscript, *Beyond Predictive Accuracy in Intrusion Detection: A Bayesian Reliability Framework for Domain Conflict, Feature-Space Ambiguity and Cross-Network Generalization*.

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

## Manuscript review
TABLE9_CHECK.csv compares the 25 numerical cells in the final IoT-23 method table with the recomputed values at the printed precision. The bibliographic structure contains 52 in-text reference numbers and 52 entries, but metadata for all 52 must still be checked. The repository is https://github.com/dgaliatsatos2010/CyberReliability. The GitHub release is https://github.com/dgaliatsatos2010/CyberReliability/releases/tag/v1.0.0. For a citation of the exact archived release, use DOI 10.5281/zenodo.25069085. The official integration badge points to the concept DOI. These post-release documentation changes are on `main`; the archived v1.0.0 tag is unchanged. See CITATION.cff for citation metadata and PUBLICATION_GATES.md for unresolved reproducibility limitations.
