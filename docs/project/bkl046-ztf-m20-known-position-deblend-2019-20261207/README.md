# BKL-046 · Position-informed two-source fit on M20

> **Rettifica del campo osservato.** Il campione ZTF 2019 di questa analisi riguarda il campo 282, selezionato alle coordinate ICRS (269,86°, −24,78°). La posizione di M20 in SIMBAD è esterna ai ritagli verificati. Le misure si riferiscono al campo osservato. [Verifica WCS](../bkl046-ztf-field282-identity-audit-20261208/README.md)

The exact five paired exposures, 200 positions, three source-Poisson realizations, separations (2, 4 and 6 arcsec), two target magnitudes and one-magnitude companion contrast from commit 84db450fca9c22d548d35f9a34f862ac3c002b9e are retained. The position and direction support were verified against that report. A fit at the known locations solves for two archived DAOPhot center PSFs plus an affine background, on the union of the two unflagged stamp supports. Source flux estimates are unconstrained. A source is counted when its fitted flux is at least five formal standard deviations, derived from the exact per-exposure pixel sigma in the ZTF log. This formal significance assumes independent pixel noise.

| Target r magnitude | Separation | Both fitted above threshold, Moon above / below |
| --- | ---: | ---: |
| 19.75 | 2 arcsec | 329 / 595 |
| 19.75 | 4 arcsec | 388 / 599 |
| 19.75 | 6 arcsec | 388 / 598 |
| 20.25 | 2 arcsec | 53 / 254 |
| 20.25 | 4 arcsec | 81 / 322 |
| 20.25 | 6 arcsec | 79 / 313 |

The denominator is 600 realizations per side, magnitude and separation. The single-source control fits the exact same target photons and sky at both locations, with the companion absent. Across each controlled cell it produced zero above-threshold false companions in 600 runs per side. Uninjected backgrounds likewise produced zero above-threshold companion estimates across the sampled positions. These are descriptive controls under the selected quiet-position mask. Relative to fitting only the target on the same pixel support, adding the companion increased the maximum formal target uncertainty by about 18% at 2 arcsec and under 1% at 4 and 6 arcsec.

The earlier local-maximum detector did not find two distinct peaks at 2 arcsec. The position-informed fit recovers many pairs under matched PSF and exact position priors, demonstrating the importance of distinguishing blind discovery from a constrained flux measurement. These results leave prior coordinate errors, PSF mismatch, correlated noise and PixInsight transfer open.

Reproduce with `python -I -S -B fit-congiunto.py CUTOUT_DIRECTORY DEPTH_REPORT METADATA_CSV PS1_CSV ORIGINAL_BLIND_REPORT EMPIRICAL_PSF_DIRECTORY BLIND_BLEND_REPORT`. Two invocations produced identical output. No native executions or scientific closures.

