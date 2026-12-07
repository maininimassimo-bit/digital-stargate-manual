# BKL-046 · Propagating Bayer aperture uncertainty through debayer and reconstruction

The common WFC3 and ZTF geometry, four synthetic Bayer layouts, 0.5-pixel output grid, 0.8-pixel drop width and identical original-pixel masks are reused. The predeclared subsample is every sixth valid site in archive order, giving 13, 15 and 14 sites in UVIS1, UVIS2 and Orion. We compare direct deposition with strict bilinear demosaicing before the same WCS deposition, using only the common valid output support inside a 2.5-native-pixel aperture.

For each route an explicit linear operator maps original CFA samples to output pixels. The operator reproduces the noiseless channel images and coverage of the earlier report. Independent Poisson source noise and independent Gaussian read noise are added at the input, using a toy weak signal (20 electrons at unit signal and 8-electron read noise) and a brighter signal (800 electrons at unit signal and 3-electron read noise). The full aperture variance applies the sum of output weights back to those original samples. The diagonal aperture estimate uses the correct individual output variances and drops the covariance between them.

| Geometry | Red variance ratio full/diagonal, direct/strict, read dominated | Red variance ratio full/diagonal, direct/strict, source dominated |
| --- | ---: | ---: |
| WFC3/UVIS1 | 4.19 / 15.10 | 4.61 / 18.53 |
| WFC3/UVIS2 | 4.42 / 17.08 | 4.93 / 21.31 |
| ZTF/Orion | 4.00 / 14.83 | 4.42 / 18.09 |

These are medians over the sites and four Bayer layouts. In the red channel, the strict route's actual fully propagated variance was 0.72–0.79 times that of direct deposition, even though its covariance correction relative to its own diagonal estimate was much larger. Precision and bias remain different endpoints; the previous experiment shows that coverage and color-difference RMS can improve while aperture flux bias worsens. The red RGGB check at the first site of each geometry uses 8,192 fixed-seed input draws. Six checks agreed with the analytical variance within 2.2%.

The signals, Bayer masks and detector noise are synthetic. Session-specific readout correlations, sensor response, additional processing and actual native PixInsight transfer remain open. No native executions or scientific closures. Two full executions produced identical output.

Reproduce with `python -I -S -B covarianza-cfa.py WFC3_INPUT_DIRECTORY ORION_INPUT_DIRECTORY FOUR_EXPOSURE_PHASE_REPORT DIRECT_BAYER_REPORT DEBAYER_COMPARISON_REPORT`.

