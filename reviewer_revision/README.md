# CyberReliability — reviewer-requested analyses (2026-12-30)

Post-hoc analyses using the original retained research artifacts. The original software
archive and frozen IoT-23 evaluator are not modified; this package contains supplementary
scripts and aggregate results only. The author should validate these results and
the scientific interpretation before submitting. No new capture environment was acquired.

## Required input archives (previously retained by the author)

- CyberStableBN_v0_5_expanded_real_2026-12-09.zip (extract; use CyberStableBN_v05)
- CyberStableBN_v0_6_conflict_aware_exploratory_2026-12-09.zip (extract; use CyberStableBN_v06)
- CyberStableBN_v0_7_selective_exploratory_2026-12-09.zip (extract; use CyberStableBN_v07)
- CyberReliability_IoT23_External_Validation.zip (extract at IOT path)
- CyberReliability_Release_Candidate_Reviewed.zip (extract at RELEASE path)

These contain the actual retained source input, target score, stored prediction and
frozen evaluation artifacts. The inputs are not included here; obtain them lawfully
from the author's retained project files. Five source files and three archived
ranking-score files were matched to recorded digests; six target log digests were
checked by the frozen evaluator against the supplied local manifest. This is not
authentication against publisher-provided checksums or a full raw-data replication.

## Reproduce

Run with Python, NumPy 2.3.5, pandas 2.2.3, scikit-learn 1.8.0, SciPy (see
environment.txt), and threadpoolctl. Use the extracted directories in place of
the tokens below, with a writable result directory OUT.

    python hgb_source_tuning.py --v5 V05 --out OUT
    python metric_discrepancy_replay.py --v5 V05 --v6 V06 --out OUT
    python revision_checks.py --v5 V05 --v7 V07 --iot IOT --release RELEASE --out OUT
    python iot_exact_coverage.py --v5 V05 --iot IOT --out OUT

## Key results

- Source-only HGB: original all-flow AUROC 0.4759367 reproduced exactly; tuned 0.4802167.
  Feature-novel AUROC decreased from 0.4475114 to 0.4160539. Twelve fixed candidates;
  selection by equal-source-domain validation AUROC, hash-disjoint fit/validation,
  no target-label selection. The target environments had already been investigated.
- Discrepancy: the recorded v05/v06 metrics were recomputed from per-row saved
  predictions and matched the archived macros. Differences arise from prior,
  structure seed and weighting/configuration distinctions, not a transcription correction.
- AURC: within-fixed-target exact-vector cluster bootstrap, 1,000 replicates with
  seed 20261230, paired across selectors. Stored rankings and tie order fixed;
  group-draw multiplicities multiply row or equal-vector weights. Weighted ranked
  prefix integration retained. Intervals describe conditional resampling uncertainty,
  not independent environments, model-fitting or a formal population inference.
- Concentration: all 5 single and 10 pair removals among weighting-specific top five,
  with original weights on retained vectors renormalized by remaining mass.
- IoT-23: reproduced 60 metric rows (key metrics within 1e-10). Six-capture exact
  ordered bootstrap (46,656 samples), conditional descriptive interval and
  leave-one-capture-out subset means.
- Coverage: original frozen nominal-80% vector coverage for NB random and balanced
  logistic was 84.5307% in both. The integer threshold audit identifies the 80/100
  floating-point boundary at Honeypot 5-1, and yields 84.3640% for both. The original
  archive is preserved; only the nominal batch coverage statistic is corrected in
  the revised Table 9; AURC, source-fixed coverage and false-clear metrics are unchanged.
  Accepted sets differ in five captures under the original implementation.

CSV files provide full numerical precision and per-domain/capture details. No
inferential claims of deployment safety, causal explanation or universal model
superiority are justified by these post-hoc experiments.
