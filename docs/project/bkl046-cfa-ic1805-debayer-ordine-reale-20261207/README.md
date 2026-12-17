# BKL-046 · Matched-scale debayer order on IC 1805

This transfer test uses the independent Canon RGGB raw sequence for IC 1805, the frozen provisional calibrations A and B, and the 32 stellar positions excluded from fitting in the prior radius experiment. The comparison reuses the M8–M20 photometry and reconstruction functions. IC 1805 uses its archived local translations; M8–M20 used affine matrices. Both reconstructions use equal weights, 0.8-pixel square drops and a half-native-pixel output grid. The flux measurement uses radius 6, an affine background fitted at radii 9–12 and at least 95% shared support in both regions across both reconstructions and exposure halves. One star per red and blue channel lacked the required support. All measured fluxes were positive.

| Channel | Stars per calibration | P90 half-stack flux difference, direct CFA A/B | Debayer-first A/B |
| --- | ---: | ---: | ---: |
| R | 31 | 4.25% / 4.37% | 4.12% / 4.11% |
| G | 32 | 2.72% / 2.68% | 2.75% / 2.75% |
| B | 31 | 3.94% / 3.21% | 3.14% / 3.05% |

Blue repeatability improves on both sequences. Red improves here and worsened on M8–M20. For the broad synthetic profile (sigma 1.8 native pixels), median red and blue recovery moves from about 99.94% to 99.46% in IC 1805, closely matching the earlier transfer result. This injection measures conditional flux response for pixel-integrated profiles with fixed masks. The two measurements use different targets and measure different properties.

The raw calibration uses provisional offsets and lacks a matched dark-flat. IC 1805 registration was already outside the prior registration tolerance. Outcomes apply to these held-out positions and this offline pair of algorithms. Native PixInsight validation and an absolute photometric calibration remain open.

Reproduce with Python 3.12 using the archived input directories and the checked version pins in the driver. Arguments are a new output file, the archived inputs root, the Python packages directory and the directory of the existing Visual C++ DLLs. The driver validates the archived calibration engine and protocol, comparison implementation, raw archive and frozen input reports.

Two independent invocations produced byte-identical report SHA-256 92aa576b08abaedc83bd78f325078e2e40591cc6ec075b3add28c12f09558eb4. PixInsight remained closed and no admission was requested.
