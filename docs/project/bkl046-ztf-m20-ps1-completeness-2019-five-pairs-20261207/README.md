# BKL-046 · ZTF M20 source recovery across all five 2019 pairs

> **Rettifica del campo osservato.** Le cinque coppie ZTF del 2019 di questo rapporto riguardano il campo 282, CCD 8, quadrante 1, con centro di selezione ICRS (269,86°, −24,78°). La posizione di M20 è fuori dai ritagli verificati per questo campione. [Verifica WCS](../bkl046-ztf-field282-identity-audit-20261208/README.md)

This update adds the four missing public IRSA PSF catalog objects to the analysis at 08ca81ec9f576649a6761a84cd542247cd179247. The original matching code and reference population were retained. All magnitude-bin counts, controls and three match radii for the previously complete pairs replayed unchanged. Each of the four new FITS files passed structural validation and a camera identity and zero point comparison against its pinned science log. The complete result replayed byte-for-byte.

At r=19.5–20, for the 542 isolated PS1 reference sources and a one-arcsecond match radius:

| Moon above | Moon below | Matched above / below | Flag-zero SNR at least 5 above / below |
| --- | --- | ---: | ---: |
| 2019-07-10 | 2019-07-01 | 373 / 404 | 298 / 364 |
| 2019-08-08 | 2019-08-02 | 415 / 465 | 342 / 439 |
| 2019-07-12 | 2019-07-24 | 334 / 425 | 167 / 385 |
| 2019-06-20 | 2019-07-02 | 225 / 437 | 39 / 408 |
| 2019-07-21 | 2019-08-04 | 406 / 410 | 305 / 369 |

The median above-minus-below difference is -9.23 percentage points for positional recovery and -17.90 for flag-zero SNR at least 5. All five differences keep their sign at 0.7, 1.0 and 1.3 arcsec. The one-arcsecond shifted controls yield 15–23 positional matches per shift. The four-object positional difference in the smallest-effect pair is within the scale of these control counts. No chance-match subtraction or significance claim is made. The study covers the preselected quadrant and isolated PS1 objects. Independent source injection, completeness in crowded regions, and attribution to lunar illumination alone remain open.

Reproduce with `python -I -S -B completezza.py ps1.csv PATH_TO_DEPTH_REPORT PATH_TO_PSF_CATALOGS`, combining the six archived catalogs from the earlier analysis with the four FITS files archived here. No native executions or scientific closures.

