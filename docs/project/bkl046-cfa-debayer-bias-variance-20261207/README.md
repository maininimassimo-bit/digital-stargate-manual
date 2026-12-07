# BKL-046 · Bias–variance tradeoff for CFA aperture photometry

The 42 prespecified sites, four Bayer patterns, fixed geometric support, masks and two reconstruction routes from 3aa2563a6b05cd1137049b482d762807135b19f7 are retained. The earlier variance is reproduced on each channel for both previously tested noise settings. This test compares the expected mean squared aperture error for six input signal scales with five-electron read noise. Identical pixel supports are used for each paired method and an additional common support is imposed for linear R-G and B-G. The weights on distinct original color channels have disjoint support, so their covariance is zero under the stipulated independent-input model.

For signal scale S, the expected aperture error is squared flux bias proportional to S squared, source shot variance proportional to S, plus constant read variance. The same 2.5-pixel aperture and native-integrated truth define all the terms. The table gives the range across the two UVIS chips and Orion of the median ratio (strict bilinear debayer first divided by direct CFA deposition). Values below one favor debayer first for this metric.

| Unit-signal scale in electrons | Red aperture MSE ratio | Linear R-G aperture MSE ratio | Linear B-G aperture MSE ratio |
| --- | ---: | ---: | ---: |
| 20 | 0.94–0.97 | 0.75–0.77 | 0.75–0.76 |
| 80 | 2.54–2.95 | 0.82–0.87 | 0.78–0.83 |
| 200 | 5.98–7.30 | 0.99–1.08 | 0.80–0.97 |
| 800 | 15.12–17.35 | 1.63–2.03 | 0.87–1.63 |
| 12,800 | 24.53–28.61 | 6.53–9.77 | 1.33–5.26 |

The red crossover has a median of 21.2–23.4 electrons across the three regions in this exact simulation. The results are conditional on the synthetic source shape, aperture, weights, noise model and reconstruction settings. Real-sensor operating thresholds and color zero-point calibration remain open. No native executions or scientific closures. Two full executions produced identical output.

Reproduce with `python -I -S -B bias-varianza.py WFC3_INPUT_DIRECTORY ORION_INPUT_DIRECTORY FOUR_EXPOSURE_PHASE_REPORT DIRECT_BAYER_REPORT DEBAYER_COMPARISON_REPORT COVARIANCE_REPORT`.

