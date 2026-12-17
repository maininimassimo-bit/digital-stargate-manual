# BKL-046 · Zubercal source retention in the matched 2019 M20 sample

> **Rettifica del campo osservato.** Il campione ZTF 2019 di questa analisi riguarda il campo 282, selezionato alle coordinate ICRS (269,86°, −24,78°). La posizione di M20 in SIMBAD è esterna ai ritagli verificati. Le misure si riferiscono al campo osservato. [Verifica WCS](../bkl046-ztf-field282-identity-audit-20261208/README.md)

The test keeps the same five pairs as commit de2bc1f1da63150b9615d06b00e89a6a06eb0801. The reference consists of objects measured on at least five distinct dates in 2018 in the shared central region of field 282 and readout channel 28. The median of the per-date magnitudes defines each reference bin. The 2019 visits do not enter the reference selection. Three IDs with repeated rows were excluded globally when computing reference bins.

An archive row is associated to an exposure using the barycentrically shifted UTC midpoint and a nonoverlapping 10-second window. For this exact file the visit medians are within 0.004 s in that numerical convention. Interpreting the values as shifted TDB in an initial check gave offsets near -69 s, inconsistent with the visit time match. This empirical convention is specific to the pinned file.

In the 18.0–18.5 bin (1,085 reference objects), the median Moon-above minus Moon-below change in the fraction of usable rows is -33.73 percentage points (all five pairs lower) for flag=0 and 0 < magerr <= 500 mmag. Including finite rows regardless of these two cuts reduces the median difference to -0.28 percentage points. Keeping the error cut alone reproduces most of the strict loss; keeping just flag=0 does not. This is a loss of measurements at the stated precision threshold for the selected repeated, PS1-associated population. The sample leaves completeness of the full underlying source population at the detection limit open, with zero reference objects at magnitude 19 and fainter. Raw single-epoch PSF catalogs were available for only one complete pair at this checkpoint and do not enter the measurement.

Reproduce with `python -I -S -B ritenzione.py PATH_TO_2019_MATCHED_PACKAGE PATH_TO_ZUBERCAL_PACKAGE`. The latter contains the already archived original Parquet and the PyArrow runtime. Two invocations gave identical output. No native executions or scientific closures.

