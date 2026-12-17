# BKL-046 · Matched-scale debayer order on real M8–M20 RGGB data

The exact calibrated-mosaic v2 archive supplies 53 stellar stamps on 14 real RGGB exposures, both existing calibration branches and the archived interleaved split of seven exposures per half. FITS bytes and internal checksums, crop phase, pixel masks and the frozen registration matrices were checked. Each stamp is registered on a half-native-pixel output grid. The same 0.8-pixel square drops, affine geometry and equal exposure weights are used for direct CFA deposition and strict bilinear debayer before deposition. The measurement requires at least 95% common aperture and annulus support across both routes and both half stacks. Flux is summed within radius 6 after fitting an affine background in the 9–12-pixel annulus.

| Channel | Supported stars | P90 absolute half-stack flux difference, direct CFA (A/B) | Debayer-first (A/B) |
| --- | ---: | ---: | ---: |
| R | 44 | 4.80% / 4.73% | 5.03% / 5.01% |
| G | 53 | 1.57% / 1.57% | 1.72% / 1.69% |
| B | 44 | 2.39% / 2.35% | 2.06% / 2.05% |

A synthetic test signal can be propagated separately through this fixed, linear masked measurement. Native-pixel-integrated synthetic Gaussian profiles of width 0.95 and 1.80 pixels are passed through the same linear route as the calibrated mosaics, without changing masks or measured stellar support. For the broader profile, median red recovery is 99.92% for direct CFA and 99.46% for debayer-first. The corresponding blue values are 99.93% and 99.46%. This recovery test measures the synthetic response conditional on the real masks and geometry; the half-stack differences measure the actual stellar repeatability. They measure distinct endpoints. Absolute sensor calibration and native PixInsight transfer remain open.

Reproduce with `python -I -S -B debayer-reale.py BKL046-CFA-M8-M20-mosaici-calibrati-v2.zip`. Two invocations produced identical output. No native executions or scientific closures.

