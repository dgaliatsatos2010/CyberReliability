# CyberStableBN external stress-test package
Run from Python with requirements installed:
`python evaluate.py --source /path/to/CyberStableBN_v05 --output preflight_replay`
`python download_iot23.py` (requires internet access; metadata only)
`python evaluate.py --source /path/to/CyberStableBN_v05 --target IoT23_six_labeled_captures.zip --output external_results`
The five original compressed source samples are dependencies from v0.5, not included. Verify source hashes automatically. Preflight results included. All-source fit: 536793 training rows, 153207 threshold-calibration rows; zero hash group overlap. Actual target not available. Synthetic parser smoke: 6 mock captures, 60 metric rows, one missing-count row excluded per capture. Actual target schema remains to be verified.
Important: support and conflict gates produce large ties; in preflight their fixed thresholds accept 100% on average. No evidence of useful selective deferral with this two-feature representation. No superiority or full audit claimed.
