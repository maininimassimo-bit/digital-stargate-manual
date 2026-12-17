# BKL-046 · Blind injected-source recovery in five ZTF M20 pairs

> **Rettifica del campo osservato.** Il campione ZTF 2019 di questa analisi riguarda il campo 282, selezionato alle coordinate ICRS (269,86°, −24,78°). La posizione di M20 in SIMBAD è esterna ai ritagli verificati. Le misure si riferiscono al campo osservato. [Verifica WCS](../bkl046-ztf-field282-identity-audit-20261208/README.md)

The two final public IRSA masks were recovered, so every pair in the frozen 2019 roster now contributes. The acquisition records and exact bytes from the earlier targeted test are reused. The injected source is a pixel-integrated Gaussian at the measured image FWHM; Poisson source noise is generated from FITS GAIN with three fixed seeds per magnitude. Both images of each pair use the same positions and apparent magnitudes, with the appropriate individual zero point. Positions already having a detected peak within two pixels in either original image are excluded.

The detector receives only the image-derived score map and mask. It searches the whole cutout with a zero-sum Gaussian filter, accepts local maxima above five robust background scales, and has no access to the injected coordinates. After detection, a peak within 1.5 pixels of an injected source counts as recovered. The reported difference is the mean across the three Poisson realizations for each pair, in percentage points of common positions.

| Moon above / below | Common positions | Above-minus-below recovery difference at r=20.50 |
| --- | ---: | ---: |
| 2019-07-10 / 2019-07-01 | 150 | -22.00 pp |
| 2019-08-08 / 2019-08-02 | 131 | -52.42 pp |
| 2019-07-12 / 2019-07-24 | 159 | -42.14 pp |
| 2019-06-20 / 2019-07-02 | 145 | -76.32 pp |
| 2019-07-21 / 2019-08-04 | 154 | -47.84 pp |

The median pair difference is -47.84 pp at r=20.50. At that magnitude, four pairs produced no additional unexplained peak in either image, and the last pair produced one per realization on the Moon-below side. Sources on existing blank-image peaks and spatially crowded or flagged stamps are outside this scope. The score uses a synthetic circular PSF and a separate experimental detector. This comparison therefore supports differential recovery on archival backgrounds for these inputs; pipeline equivalence, validation on crowded targets and attribution to the Moon alone remain open.

Reproduce with `python -I -S -B rilevamento.py CUTOUT_DIRECTORY DEPTH_REPORT METADATA_CSV PS1_CSV`. Add the two archived masks and recupero-maschere.json to the earlier cutout package. Replayed twice with identical output. No native executions or scientific closures.

