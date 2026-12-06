# Recall against false alerts (WP13, descriptive)

Same Monitor core replayed in batch over the cached E2 runs. For each ARL0 the limits are recomputed with the procedure of `tune_detectors.py` on the residuals of the baseline days 1000–1019; `config/` is not touched. Recall: the 40 runs of the K5 population (Wilson 95% CI). False alerts: alerts of any level on the 20 clean E2 days (3010–3029), 95% bootstrap CI over days. The operating point, ARL0 = 2000, was fixed before validation and is not changed by this analysis.

| ARL0 (bands) | Rule | Detected (segment 1, 2; 20 each) | Recall [95% CI] | Median delay (min) | False alerts / day [95% CI] | False alerts / line·week | L (c_vh, OTP) | h (c_vh, OTP) | z_max (c_vh, OTP) |
|---:|---|---:|---|---:|---|---:|---|---|---|
| 200 | EWMA + CUSUM | 34/40 (20, 14) | 0.850 [0.709, 0.929] | 30 | 2.45 [1.95, 3.00] | 4.08 | 2.72, 3.46 | 4.45, 5.97 | — |
| 200 | Shewhart | 28/40 (20, 8) | 0.700 [0.546, 0.819] | 30 | 1.55 [1.05, 2.15] | 2.58 | — | — | 3.53, 5.34 |
| 500 | EWMA + CUSUM | 29/40 (20, 9) | 0.725 [0.572, 0.839] | 45 | 0.90 [0.55, 1.30] | 1.50 | 3.26, 4.25 | 5.61, 7.83 | — |
| 500 | Shewhart | 22/40 (17, 5) | 0.550 [0.398, 0.693] | 30 | 0.85 [0.45, 1.25] | 1.42 | — | — | 3.94, 6.37 |
| 1000 | EWMA + CUSUM | 29/40 (20, 9) | 0.725 [0.572, 0.839] | 45 | 0.45 [0.20, 0.70] | 0.75 | 3.62, 4.78 | 6.55, 9.00 | — |
| 1000 | Shewhart | 18/40 (14, 4) | 0.450 [0.307, 0.602] | 37.5 | 0.20 [0.05, 0.40] | 0.33 | — | — | 4.55, 7.22 |
| 2000 | EWMA + CUSUM | 26/40 (19, 7) | 0.650 [0.495, 0.779] | 45 | 0.10 [0.00, 0.25] | 0.17 | 3.95, 5.28 | 7.47, 10.36 | — |
| 2000 | Shewhart | 15/40 (12, 3) | 0.375 [0.242, 0.530] | 45 | 0.10 [0.00, 0.25] | 0.17 | — | — | 5.08, 7.25 |
| 5000 | EWMA + CUSUM | 20/40 (17, 3) | 0.500 [0.352, 0.648] | 45 | 0.05 [0.00, 0.15] | 0.08 | 4.37, 5.93 | 8.70, 12.22 | — |
| 5000 | Shewhart | 13/40 (12, 1) | 0.325 [0.201, 0.480] | 45 | 0.05 [0.00, 0.15] | 0.08 | — | — | 5.90, 8.33 |

Wall-clock time of the analysis: 1.7 min.
