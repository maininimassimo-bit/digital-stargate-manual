# Wing-based aperture transfer on an observed saturated ACS star

The experiment uses ACS17656 F606W, two 150 s FLT exposures with an observed 11-pixel saturation trail, and two 40 s FLT exposures. Inputs, aperture, background, subpixel registration and bad-pixel support are inherited from the pinned prior experiment. For each exchange of the short guide and the short reference, the scale is the ratio of the long and guide wing sums. The predicted flux is the short guide aperture sum times this scale. The reference image is aligned through the wings as before. Its aperture flux is used only for scoring.

In the primary exposure the common support is 316/317 pixels. The absolute error is at most 2.45% for the two guide exchanges at 5–8 px and 2.06% at 5–10 px. Both exchanges at 8–10 px fail the 5% threshold (5.63% and 8.68%). The second exposure's coverage of 303/317 is below the unchanged 97% threshold. Its numerical diagnostics are retained.

The two guide exchanges use the same object and images. This tests annulus sensitivity on real saturation without reconstructing individual core pixels or establishing transfer to arbitrary PSFs, repeatability across sources, or a PixInsight-native result. The frozen plan uses three annuli and reports all outcomes without selecting a winner.
