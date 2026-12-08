# BKL-046 · ZTF M20 lunar-background comparison in 2019

> **Rettifica del campo osservato.** Le cinque coppie ZTF del 2019 di questo rapporto riguardano il campo 282, CCD 8, quadrante 1, con centro di selezione ICRS (269,86°, −24,78°). La posizione di M20 è fuori dai ritagli verificati per questo campione. [Verifica WCS](../bkl046-ztf-field282-identity-audit-20261208/README.md)

Independent calendar-year comparison for field 282, CCD 8, quadrant 1, ZTF r, 30 s. The public IRSA query returned 160 metadata records. The match plan was frozen before any of the selected science logs were opened. It used the exposure midpoint, topocentric Palomar geometry with Astropy 7.2.0 and NumPy 2.3.5, the archived absolute lunar illumination fraction, astronomical night and rejection of bit 25. One exposure per UTC date, across both sides of each pair. The five primary pairs passed maximum differences of 0.10 in airmass, 0.35 arcsec in seeing and 26 days. The reserved secondary pass added no pair. The five primary pairs cover all five eligible lunar-bright dates.

All ten pinned logs were recovered. Three initially returned HTTP 503 and were recovered by retrying the same archive objects. Both the plan and the output replayed byte-for-byte. The reported metric is the unique pipeline log median of corrected good pixels, in DN.

| Moon above horizon | Moon below horizon | Difference, DN |
| --- | --- | ---: |
| 2019-07-10 | 2019-07-01 | +164.29 |
| 2019-08-08 | 2019-08-02 | +424.04 |
| 2019-07-12 | 2019-07-24 | +747.08 |
| 2019-06-20 | 2019-07-02 | +1258.66 |
| 2019-07-21 | 2019-08-04 | +262.63 |

Median paired difference **+424.04 DN**. In the five higher-background exposures the topocentric Moon was 18.8–29.4 degrees above the horizon, and archive MOONESB was zero in each. The result extends the previous M20 geometry comparison to a separate year with matching on airmass and seeing. The fixed detector region, small number of nights, and uncontrolled atmospheric transparency and instrumental changes limit the inference to an association in this sample. The diffuse background and filter axes remain open. No native PixInsight execution or scientific closure.

Reproduce selection from the pinned CSV with `seleziona.py`. Use the URL and hashes in `acquisizione.json` and `recupero.json` to place the exact ten archive logs in `log/`, then run `misura.py replay` with the pinned plan. On another machine adjust the runtime path in `seleziona.py`.

