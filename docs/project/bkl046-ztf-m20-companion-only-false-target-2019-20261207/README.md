# BKL-046 · False faint-source flux from a companion-only scene

> **Rettifica del campo osservato.** Il campione ZTF 2019 di questa analisi riguarda il campo 282, selezionato alle coordinate ICRS (269,86°, −24,78°). La posizione di M20 in SIMBAD è esterna ai ritagli verificati. Le misure si riferiscono al campo osservato. [Verifica WCS](../bkl046-ztf-field282-identity-audit-20261208/README.md)

The five M20 pairs, 200 positions, three Poisson repeats, masks, support and fit from 22175091faddbf1dc699ca77a493ddd912c997c2 are retained. The faint target is removed and the exact companion photons from the two-source scene are retained. Both previous scenes, including the opposite single-source control with the companion absent, replay exactly. Subtracting the target-only fit from the double-source fit agrees with subtracting the blank fit from the companion-only fit within 1.1e-11 DN, confirming the flux transfer directly for this linear estimator.

At 2 arcsec, the table counts false faint-target detections above five formal sigma, out of 600 realizations per side. The two magnitude rows identify the companion brightness through the absent target that would have been one magnitude fainter.

| Absent target r magnitude | Offset case | False target detections, Moon above / below |
| --- | --- | ---: |
| 19.75 | Exact positions | 0 / 0 |
| 19.75 | Common 0.50 px | 8 / 78 |
| 19.75 | Companion only 0.50 px | 3 / 26 |
| 19.75 | Companion only 1.00 px | 55 / 221 |
| 20.25 | Exact positions | 0 / 0 |
| 20.25 | Common 0.50 px | 0 / 3 |
| 20.25 | Companion only 0.50 px | 0 / 0 |
| 20.25 | Companion only 1.00 px | 4 / 50 |

No false faint target exceeded the cutoff at 4 or 6 arcsec for these settings. At 2 arcsec, for a single-pixel companion offset, the median fitted flux at the absent r=20.25 target was 35.27% and 32.57% of that target's nominal flux. More false threshold crossings occur on the lower-noise backgrounds in this sample. The observations are conditional on fixed population, support, identical PSF form, brightness contrast, position errors and a formal independent-pixel noise scale. A general catalog false discovery rate remains unmeasured.

Reproduce with `python -I -S -B controllo-compagna.py CUTOUT_DIRECTORY DEPTH_REPORT METADATA_CSV PS1_CSV ORIGINAL_BLIND_REPORT EMPIRICAL_PSF_DIRECTORY BLIND_BLEND_REPORT EXACT_POSITION_REPORT PRIOR_ERROR_REPORT`. Two invocations produced identical output. No native executions or scientific closures.

