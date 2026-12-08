# BKL-046 · Controlled two-source blends on the M20 2019 backgrounds

> **Rettifica del campo osservato.** Il campione ZTF 2019 di questa analisi riguarda il campo 282, selezionato alle coordinate ICRS (269,86°, −24,78°). La posizione di M20 in SIMBAD è esterna ai ritagli verificati. Le misure si riferiscono al campo osservato. [Verifica WCS](../bkl046-ztf-field282-identity-audit-20261208/README.md)

All five frozen M20 pairs were used with the same empirical center PSFs, zero points, masks and detector from the preceding crossed-filter test. The candidate positions must be valid in both exposures for the full isolated and blended series. The companion is one magnitude brighter than the target. Its separations are 2, 4 and 6 arcsec with cardinal directions assigned deterministically on the sky grid. The isolated and blended arms share the same simulated target photons within each exposure and realization. Companion photons are sampled separately. Candidate groups are separated by at least 25 arcsec on the tangent grid.

The detector searches the cutout before association. A peak within 1.5 pixels counts for the closer of the two sources. Recovery of both sources requires distinct peaks. A peak near either source is recorded separately as a detection of the blend. The five pairs contribute 200 positions, each with three Poisson realizations. Counts below are descriptive sums out of 600 realizations per illumination condition, with repeated realizations and positions within the same exposures.

| Target r magnitude | Companion separation | Target recovered Moon above / below | Both recovered Moon above / below | Any blend peak Moon above / below |
| --- | ---: | ---: | ---: | ---: |
| 19.75 | Isolated | 324 / 506 | — | — |
| 19.75 | 2 arcsec | 5 / 4 | 0 / 0 | 572 / 581 |
| 19.75 | 4 arcsec | 98 / 270 | 95 / 259 | 562 / 582 |
| 19.75 | 6 arcsec | 281 / 489 | 230 / 425 | 528 / 574 |
| 20.25 | Isolated | 70 / 282 | — | — |
| 20.25 | 2 arcsec | 24 / 6 | 0 / 0 | 568 / 560 |
| 20.25 | 4 arcsec | 26 / 94 | 22 / 89 | 522 / 555 |
| 20.25 | 6 arcsec | 57 / 223 | 44 / 186 | 438 / 499 |

At 2 arcsec the detector frequently finds a peak and never distinguishes both components. The numerical count of peaks assigned to the closer component can therefore give a misleading recovery comparison for unresolved blends. At 4 and 6 arcsec both components are resolved more often with the Moon below the horizon on these backgrounds. This experiment introduces exactly one neighbor of fixed contrast and does not model saturation, uncertain astrometry or a realistic crowded population. It does not qualify the PixInsight detector.

Reproduce with `python -I -S -B blend.py CUTOUT_DIRECTORY DEPTH_REPORT METADATA_CSV PS1_CSV ORIGINAL_BLIND_REPORT EMPIRICAL_PSF_DIRECTORY CROSSED_FILTER_REPORT`. Two invocations produced identical output. No native executions or scientific closures.

