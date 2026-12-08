# BKL-046 · Empirical PSF sensitivity of blind M20 injections

> **Rettifica del campo osservato.** Il campione ZTF 2019 di questa analisi riguarda il campo 282, selezionato alle coordinate ICRS (269,86°, −24,78°). La posizione di M20 in SIMBAD è esterna ai ritagli verificati. Le misure si riferiscono al campo osservato. [Verifica WCS](../bkl046-ztf-field282-identity-audit-20261208/README.md)

Ten public ZTF DAOPhot center PSF stamps, one for each prespecified exposure, were recovered from IRSA. Each is a 23×23 grid with unit pixel sum, a centered maximum and a reported FWHM equal to the exact science log value. Stamps can contain small negative fitted values. The test clips those values before defining the nonnegative Poisson mean, bilinearly shifts to the same subpixel positions, then normalizes the central 9×9 support. The report retains the original negative mass, shape moments and retained support per exposure.

Images, masks, positions, apparent magnitudes, Poisson seed schedule, Gaussian detection filter, threshold and association rule are unchanged from 58c5708a5d10df65b25a8aa0174e45926f77129e. The original pixel-integrated Gaussian arm matches every earlier output count exactly. An additional Gaussian arm uses the same bilinear shift as the DAOPhot stamp so the comparison can distinguish interpolation sensitivity from the added change of source shape.

| Moon-above exposure | Integrated Gaussian | Bilinear Gaussian | Bilinear DAOPhot center PSF |
| --- | ---: | ---: | ---: |
| 2019-07-10 | -22.00 pp | -15.56 pp | -6.00 pp |
| 2019-08-08 | -52.42 pp | -53.94 pp | -24.94 pp |
| 2019-07-12 | -42.14 pp | -30.82 pp | -9.22 pp |
| 2019-06-20 | -76.32 pp | -67.59 pp | -27.82 pp |
| 2019-07-21 | -47.84 pp | -36.58 pp | -8.44 pp |

The table shows above-minus-below recovery in percentage points at r=20.50. The median contrast is -47.84 pp, -36.58 pp and -9.22 pp respectively. The sign persists in all five pairs, with a much smaller effect for the archived PSF shape under this Gaussian detector. This comparison uses each exposure's center PSF throughout a small region of the image. Spatial PSF variability, the effect of replacing the detection filter, and transfer to the native PixInsight workflow remain open.

Reproduce with `python -I -S -B modelli-psf.py CUTOUT_DIRECTORY DEPTH_REPORT METADATA_CSV PS1_CSV ORIGINAL_BLIND_REPORT`. Keep acquisizione-psf.json and the verified PSF files beside the script. No native executions or scientific closures.

