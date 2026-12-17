# BKL-046 · Matched-scale comparison of direct CFA and debayer-first reconstruction

The four synthetic Bayer layouts, frozen WFC3 and ZTF geometry, native-pixel-integrated signal, equal weights and masks are reused from b0cd9af79cfc7dbd0ae401e3998b59b2b40d0308. Every direct-CFA coverage count and previous shared-support RMS is checked against that report.

At the same 0.5-native-pixel output scale and 0.8-pixel drop width, this test compares direct deposition of single-color samples to bilinear demosaicing before the same WCS deposition. Demosaicing retains valid sampled colors and estimates missing colors from the usual 3×3 weights. The strict arm requires all expected neighbors; the partial arm requires at least half the expected weight. Both respect the original target-detector mask. For each channel, errors and aperture flux ratios are computed over the intersection of all three valid output supports. Linear R-G and B-G differences use the shared support across all compared channels.

Median red and blue coverage improves to 144 of 144 pixels for the bilinear routes, compared with 126 on the UVIS chips and 117 on Orion for direct deposition. On the common support, strict demosaicing reduces median RMS of linear R-G and B-G differences by about 41–56% across the two instruments and four Bayer layouts. Individual-channel RMS does not improve consistently. For Orion RGGB, red median aperture bias moves from -0.54% to -3.22% with strict demosaicing. The choice of metric matters even when using identical output scale and support. The strict and partial variants behave similarly in these selected masks.

The experiment uses noiseless synthetic per-channel signals and an axis-aligned drops approximation on archival geometry. Real Bayer response, source and read noise, coupled channel errors and native PixInsight transfer remain open. No native executions or scientific closures. Two full executions produced identical output.

Reproduce with `python -I -S -B debayer-confronto.py WFC3_INPUT_DIRECTORY ORION_INPUT_DIRECTORY FOUR_EXPOSURE_PHASE_REPORT DIRECT_BAYER_REPORT`. The uncompressed complete report is included in the archive and also linked by SHA-256 from the published summary and gzip representation.

