# Publication gates — historical v1.0.0 record and v1.1.0 update

## v1.1.0 reviewer-revision update

The `reviewer_revision/` folder contains post-hoc analysis scripts, aggregate results, environment and integrity manifests. All 23 digests listed in the revision manifest matched the retained files; the four scripts passed Python syntax parsing. This check is not an independent rerun of the full workflow. The exact original data and archived per-record predictions remain excluded, and the original frozen evaluator and historical results remain unchanged. The new coverage audit corrects two reported nominal vector-coverage macro figures from 84.5307% to 84.3640%; other metrics and original frozen results are preserved. The public v1.1.0 GitHub release (commit `6857c19`) and the Zenodo record, dated 30 December 2026, were verified: https://doi.org/10.5281/zenodo.25811668. The archive preview contains the new reviewer_revision folder. Cite this version-specific DOI in the revised manuscript. The exact archived ZIP has not been independently replayed or byte-compared in this publication check. For the revised archive, verify the revision-specific manifest separately; legacy archive verification below applies only to the original code-only ZIP.

## Historical v1.0.0 record

The code and aggregate results are in a public GitHub repository with published tag v1.0.0. The published Zenodo record shown by the author confirms version 1.0.0 DOI 10.5281/zenodo.25069085 and all-versions concept DOI 10.5281/zenodo.25069084, dated 10 December 2026. Direct API retrieval was unavailable. The five exact sampled source files and six original connection logs are excluded. The code-only package is not sufficient for an unaffiliated reader to reproduce all results exactly without access to the matching samples. Obtain the author's decision and any necessary data permissions; provide a documented, lawful mechanism for access to the exact samples (or explain the restriction). Original source links and required SHA-256 values are in the frozen protocol and README.

GitHub: https://github.com/dgaliatsatos2010/CyberReliability exists. The author confirmed rights and MIT licensing for original code on 2026-12-10. LICENSE, CITATION.cff and .zenodo.json accompany the prepared version 1.0.0. The license does not relicense third-party data or materials. GitHub release v1.0.0 has been published.
Zenodo: integration is enabled and displays https://doi.org/10.5281/zenodo.25069085; the official badge target is https://doi.org/10.5281/zenodo.25069084. The version and concept DOI roles are confirmed by the author-provided record screenshot. Use the version DOI for v1.0.0. The archive and tag remain unchanged; the citation update is on main. Do not archive third-party data or private files without permissions.
Review all aggregate CSVs for privacy and dataset terms before publication.

## Verification
Run `python verify_release.py PATH_TO_RELEASE.zip` to check package digests, recorded provenance hashes and Python syntax. This is not a full pipeline replay, an independent replication, a vulnerability scan or a SciMLRigorBench audit.

## Official audit status
SciMLRigor 1.5.2 and SciMLRigorBench 4.0.0 are available on PyPI but are not installed in the current runtime. The previous installation attempt failed, and no official tool run is claimed. The benchmark suite with injected faults measures the tool on its benchmark scenarios; passing that suite alone does not establish that the CyberReliability manuscript is free of leakage or other methodological limitations. A study-specific audit should use actual input samples, source/calibration/test split identifiers, predictions and documented limitations. Consult the package's official usage documentation: https://pypi.org/project/scimlrigor/ and https://pypi.org/project/scimlrigorbench/.

## Reference correction
Reference 17: Discover Internet of Things 2026, 6, 298, DOI 10.1007/s43926-026-00582-6. See the separate reference ledger for the 52 externally located records.
