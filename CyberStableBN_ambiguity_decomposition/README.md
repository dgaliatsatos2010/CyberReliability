# CyberStableBN — post-freeze ambiguity decomposition

Executed on 690,000 previously explored records, using the five exact source files specified in the frozen protocol. The frozen evaluator code and source hashes are verified before processing. No IoT-23 records used; this is exploratory descriptive work, not a model improvement, a prospective validation, or a full SciMLRigorBench audit.

The empirical minimum deterministic classification error is calculated with and without domain identity using the same fixed observation weights. The difference is nonnegative by superadditivity of min. Exact equality is grouped from feature columns, not hash keys. Weights: row=1; equal_vector=1/pooled vector multiplicity; equal_domain_class=1/count(domain,class), giving each of 8 domain-class cells equal total weight. These estimands differ and are not estimates of population Bayes error.

Source-majority lookup diagnostic: for each domain, use all records from the other three domains to assign the majority label to exact matching vectors. Exclude unseen and tied source vectors; conditional error is on the decisive subset only, not whole-target error. Target oracle error is descriptive and uses target labels retrospectively; not a deployable method. Majority reversal counts exclude target ties. No claim of causal effect or label error. All domains have previously been explored.

Run: python decompose.py --root /mnt/data --output ./results
Requires the CyberStableBN_v05 data directory, CyberStableBN_frozen_external evaluator and freeze.json; numpy, pandas, scipy, sklearn. No raw data duplicated here.
Three result/manifest files reproduced byte-for-byte in a separate execution.
