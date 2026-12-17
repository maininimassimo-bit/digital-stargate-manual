# BKL-046 · Matched injected-source recovery on M20 ZTF pixels

> **Rettifica del campo osservato.** Il campione ZTF 2019 di questa analisi riguarda il campo 282, selezionato alle coordinate ICRS (269,86°, −24,78°). La posizione di M20 in SIMBAD è esterna ai ritagli verificati. Le misure si riferiscono al campo osservato. [Verifica WCS](../bkl046-ztf-field282-identity-audit-20261208/README.md)

The 2019 paired roster is the frozen report used in 74f2d52908fa655d2a0f668c2115529e4b62a5e0. Public IRSA science and bit-mask cutouts of the same ten-arcminute sky square were retrieved for eight complete visits. Two visits lack a mask, leaving three complete pairs. Exposure timestamp, camera identity for the science image, zero point, size and image/mask WCS pixel alignment were checked.

The same sky lattice and source magnitude were used in each pair. The initial wider stamps provided only 11 and 16 common positions in the first two available pairs. Before calculating any injected-source score, the grid was refined to 12 arcsec and the stamps reduced to nine pixels on a side. Positions within 8 arcsec of a PS1 DR2 source brighter than r=19.5 were excluded. Stamps had to be finite and entirely unflagged in both images. Flux was injected with a pixel-integrated, unit-normalized Gaussian using the logged image FWHM and calibrated zero point. The forced estimator fits the matched Gaussian and a constant background. Threshold is five times the robust scale of the blank-position flux scores after centering. There were no blank scores above threshold in the three pairs.

| Moon above / below | Common positions | Recovery above / below at r=20.25 | Recovery above / below at r=20.50 |
| --- | ---: | ---: | ---: |
| 2019-08-08 / 2019-08-02 | 133 | 67 / 133 | 23 / 132 |
| 2019-06-20 / 2019-07-02 | 146 | 19 / 146 | 2 / 145 |
| 2019-07-21 / 2019-08-04 | 154 | 128 / 152 | 60 / 121 |

The background pixels are archival. The source PSF is synthetic, the position is known and the injection adds no source photon noise. The measurement tests forced recovery under the chosen background conditions and leaves blind extraction, realistic asymmetric PSFs, crowded fields and atmospheric attribution open. The two missing masks are listed in the result and the acquisition records preserve their failed fetches.

Reproduce with `python -I -S -B iniezioni.py CUTOUT_DIRECTORY DEPTH_REPORT METADATA_CSV PS1_CSV`. Cutout URLs and SHA-256 values are in the acquisition records. Two invocations produced identical output. No native executions or scientific closures.

