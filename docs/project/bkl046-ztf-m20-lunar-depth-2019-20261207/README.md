# BKL-046 · ZTF M20 limiting depth in the 2019 matched sample

> **Rettifica del campo osservato.** Le cinque coppie ZTF del 2019 di questo rapporto riguardano il campo 282, CCD 8, quadrante 1, con centro di selezione ICRS (269,86°, −24,78°). La posizione di M20 è fuori dai ritagli verificati per questo campione. [Verifica WCS](../bkl046-ztf-field282-identity-audit-20261208/README.md)

Secondary analysis of the five frozen lunar-background pairs from commit de2bc1f1da63150b9615d06b00e89a6a06eb0801. It reuses the ten exact pipeline logs and the metadata CSV. All ten exposures have INFOBITS=0. The archive maglimit is lower in all five Moon-above exposures, with a median change of -0.4447 mag (above minus below).

For this set, the absolute calibration zero point plus the instrumental semi-empirical limit in each log reconstructs archive maglimit within 0.000051 mag. The absolute median error of the pairwise reconstruction with zero point, measured pixel sigma and PSF FWHM is 0.0000284 mag. Pairwise median terms are -0.0105 mag for zero point, -0.3625 mag for measured pixel sigma and -0.0339 mag for width. These are separate medians.

Holding the width and zero-point terms fixed, modeling the noise ratio with only the square root of the sky median ratio raises median absolute residual to 0.0449 mag. The measured-sigma model reconstructs the pipeline estimate because it uses the pipeline inputs. This secondary endpoint concerns calibrated point-source depth in the chosen quadrant. It leaves absolute diffuse flux, spatial background bias, atmospheric attribution and independent detection completeness open.

Replay with `python -I -S -B profondita.py PATH_TO_EXTRACTED_PREVIOUS_PACKAGE`. Input hashes are enforced, including the ten exact public logs. Two independent invocations returned identical JSON. No native executions or scientific closures.

