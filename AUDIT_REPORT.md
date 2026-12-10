# CyberReliability — final-stage scientific audit (2026-12-09)

## Executed
- Original frozen evaluator, manifest, and protocol: three exact matches.
- Five sampled source files: five exact SHA-256 matches.
- Ten external archive manifest entries: ten verified.
- Six input logs: exact matches to user-provided files and packaged digests. Capture identity remains based on the earlier assignment, not publisher-authenticated checksums.
- Frozen external evaluation: 60 detailed metric rows and 10 macro rows reproduced byte-for-byte; audit JSON differed only in the balanced logistic threshold (absolute difference 2.21e-14).
- Ambiguity decomposition, directed source-majority transfer, prior sensitivity, pairwise ambiguity, directed transfer and concentration: six CSV files reproduced byte-for-byte.
- Table 9: 25/25 numerical entries agree at printed precision.
- Manuscript structural audit: 52 reference entries, all reference numbers cited; nine tables, four inline figures, 17 display OMML equations.

## Bibliographic checks
The following relevant records were located in this audit:
- Ref. 13: https://doi.org/10.1371/journal.pone.0346801
- Ref. 14: https://doi.org/10.3390/fi18040194
- Ref. 15: https://doi.org/10.3390/electronics15173761
- Ref. 16: https://doi.org/10.3390/math14193549
- Ref. 18: https://doi.org/10.3389/fdata.2026.1934235
- Ref. 19: https://www.mdpi.com/1999-5903/18/12/678
- Ref. 48: https://doi.org/10.5281/zenodo.4743746

Reference 17 DOI was found in search listings but not confirmed against a primary article page in this pass. This is a targeted record-existence check, not a complete metadata, author-list or citation-entailment audit.

## Limitations and gates
- SciMLRigor 1.5.2 and SciMLRigorBench 4.0.0 are not installed; pip download failed. No official R01–R10 audit was executed.
- Source sample digests establish identity, not independent full raw-data resampling or source-label validity.
- The six external captures are a convenience subset and the two-feature cross-exporter stress test is not a full-feature detector validation. Negative primary endpoint retained: support-minus-confidence vector-weighted AURC +0.05255.
- Not a registered preregistration. The original freeze is retained.
- Existing uncertainty, sampling, label harmonization, and generalization limitations remain.
- The manuscript is unchanged in this audit. Before submission confirm authorship/contributions, funding, conflicts, AI disclosure accuracy, the dataset terms, code license, actual repository URL/DOI, all reference metadata, and full APC waiver in writing.
- No repository has been created or published by this audit.
