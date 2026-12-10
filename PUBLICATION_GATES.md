# Publication gates — public repository, release preparation

The code and aggregate results are in a public GitHub repository; the versioned release and Zenodo archive have not yet been published. The five exact sampled source files and six original connection logs are excluded. The code-only package is not sufficient for an unaffiliated reader to reproduce all results exactly without access to the matching samples. Obtain the author's decision and any necessary data permissions; provide a documented, lawful mechanism for access to the exact samples (or explain the restriction). Original source links and required SHA-256 values are in the frozen protocol and README.

GitHub: https://github.com/dgaliatsatos2010/CyberReliability exists. The author confirmed rights and MIT licensing for original code on 2026-12-10. LICENSE, CITATION.cff and .zenodo.json accompany the prepared version 1.0.0. The license does not relicense third-party data or materials. Use tag v1.0.0 after the release is finalized.
Zenodo: enable integration before publishing the versioned GitHub release, then archive the final approved software release and use the actual version DOI in the manuscript. Do not archive third-party data or private files without permissions. No DOI has been minted.
Review all aggregate CSVs for privacy and dataset terms before publication.

## Verification
Run `python verify_release.py PATH_TO_RELEASE.zip` to check package digests, recorded provenance hashes and Python syntax. This is not a full pipeline replay, an independent replication, a vulnerability scan or a SciMLRigorBench audit.

## Official audit status
SciMLRigor 1.5.2 and SciMLRigorBench 4.0.0 are available on PyPI but are not installed in the current runtime. The previous installation attempt failed, and no official tool run is claimed. The benchmark suite with injected faults measures the tool on its benchmark scenarios; passing that suite alone does not establish that the CyberReliability manuscript is free of leakage or other methodological limitations. A study-specific audit should use actual input samples, source/calibration/test split identifiers, predictions and documented limitations. Consult the package's official usage documentation: https://pypi.org/project/scimlrigor/ and https://pypi.org/project/scimlrigorbench/.

## Reference correction
Reference 17: Discover Internet of Things 2026, 6, 298, DOI 10.1007/s43926-026-00582-6. See the separate reference ledger for the 52 externally located records.
