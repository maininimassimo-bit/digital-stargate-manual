# BKL-046 · ZTF M20 source recovery against Pan-STARRS1 DR2

> **Rettifica del campo osservato.** Il campione ZTF 2019 di questa analisi riguarda il campo 282, selezionato alle coordinate ICRS (269,86°, −24,78°). La posizione di M20 in SIMBAD è esterna ai ritagli verificati. Le misure si riferiscono al campo osservato. [Verifica WCS](../bkl046-ztf-field282-identity-audit-20261208/README.md)

The independent denominator comes from the public PS1 DR2 mean catalog. The cone query around (269.86, -24.78) with radius 0.185 deg returned 23,503 unique objects. A 0.17 deg central region, at least two r observations, positive r PSF magnitude error at most 0.05 mag, absolute r PSF minus Kron magnitude at most 0.15 mag and no other query result within 3 arcsec leave 6,510 reference objects between r=15 and r=21. The sample is restricted to comparatively isolated, stellar-like PS1 entries. Source association uses a unique positional counterpart and unique reverse assignment. The comparison checks radii 0.7, 1.0 and 1.3 arcsec and uses exploratory east/west 10-arcsec controls for chance matches.

The metadata plan contains five pairs. Six exact single-epoch PSF catalogs were recoverable with two complete pairs. The other three pairs remain unmeasured because one or both archive products were unavailable in this run. FITS camera identity and the photometric zero point were cross-checked against the pinned log results. In the 19.5–20 reference bin (542 objects) at 1 arcsec:

| Moon-above exposure | Moon-below exposure | Positional counterparts above / below | Flag-zero SNR at least 5 above / below |
| --- | --- | ---: | ---: |
| 2019-07-10 | 2019-07-01 | 373 / 404 | 298 / 364 |
| 2019-07-12 | 2019-07-24 | 334 / 425 | 167 / 385 |

The losses in positional recovery are 5.72 and 16.79 percentage points of the fixed reference. For clean SNR at least 5 the losses are 12.18 and 40.22 points. Both signs survive the two alternative radii. Shifted controls in this bin produce 15–23 positional matches per shift, compared with at least 334 at the unshifted positions. These are control counts and were not subtracted. The two pairs show a loss of faint-source recovery and usable photometry for this reference population. Remaining pairs, crowded-source completeness, source injection and attribution to the Moon alone remain open.

Reproduce with `python -I -S -B completezza.py ps1.csv PATH_TO_DEPTH_REPORT PATH_TO_PSF_CATALOGS`. The catalog URL is in richiesta.txt. All file bytes are pinned; the PS1 raw CSV and six raw FITS catalogs are archived separately from GitHub. No native executions or scientific closures.

