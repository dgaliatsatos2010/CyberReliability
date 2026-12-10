# CyberStableBN v0.8 — cost-sensitive exploratory audit

## Reproduction
Place the extracted v05, v06 and v07 directories under the same base directory. The previous archives supply the inputs listed in INPUT_SHA256SUMS.txt. Run:
`python cost_audit.py /path/to/base`
This archive contains code and derived tables, not copies of the large input datasets or action vectors.
Python dependencies: numpy, pandas, scipy, scikit-learn 1.8.0, threadpoolctl. 

## Design
Reuses 540,000 previously evaluated target rows across CSE, UNSW, ToN; 86,996 feature-vector-novel rows are a sensitivity subset, not independent data. Source pilot is split by hash into 70% fit / 30% calibration (nominal); Stable parents were previously learned using a larger source pilot, so calibration is not fully independent of structure selection. Domain/class-balanced logistic calibration maps scores to probabilities under a reference weighting, not guaranteed target posterior probabilities. The envelope includes pooled and individual-source calibration maps. The code label `conflict_penalty` means a fixed 0.5 penalty on calibration-envelope width, NOT the local conflict gate of v0.6. Four misclassification cost ratios k=1,5,10,20, false alarm cost 1, deferral cost 0.25, class-balanced evaluation. Batch policies rank unlabeled target scores at fixed coverage; source-threshold policies use source 80th-percentile risk and realized coverage may differ. AllAlert random-defer comparator uses fixed target batch coverage. No target labels used to calculate action rules; target results have been examined repeatedly during development.

## Findings
At k=10 and nominal coverage 80% on novel vectors, NB width penalty has macro balanced total cost 0.43046 vs 0.44990 for AllAlert/random defer; both clear zero rows (all accepted rows are alerts). On all target rows the comparator is better (0.45012 vs 0.45520). At k=5 the comparator is best across both subsets; at k=1 balanced logistic with width penalty is best among tested policies at this coverage. These are exploratory conditional rankings, not established algorithmic superiority. Neither the cost ratios nor deferral cost are measured operational costs. No independent new cohort, no time/host split, no XGBoost in this specific v0.8 run, no full SciMLRigorBench audit, no action-vector replay. Do not claim deployment readiness.
## Decision
Stop iterative architecture changes on these reused target sets. Prioritize a transparent transportability/failure-mode study, with genuinely untouched capture environments, frozen protocols, class-specific risks, simple baselines, overlap sensitivity, and literature gap validation before submission. 
