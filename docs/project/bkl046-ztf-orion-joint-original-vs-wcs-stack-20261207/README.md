# BKL-046 · Orion transfer of original-pixel joint photometry

The frozen Orion archive cohort spans four dates independent of the M20 exposures. The observations were paired first-to-second and third-to-fourth in chronological order before evaluating outcomes. The field is ZTF 408, CCD 8, quadrant 1, r band. All eight Orion science/mask FITS inputs were read from the pinned four-night archive, and exact central DAOPhot PSFs and pipeline logs supplied the PSF widths and white-noise scales. The independent PS1 query at (83.69, -3.23) supplies the bright-source veto. There are 295 and 286 common quiet positions in the two pairs.

The same estimators and common-pixel constraints from the M20 experiment were transferred to Orion. Stack and original-pixel fits share the same calibrated flux parameter, per-exposure source profiles and affine input backgrounds. Stack GLS carries full bilinear covariance. The experiments independently use each visit as the WCS reference. Each reference grid compares the same underlying pixels, although the two grids can admit different raw pixels for a given sky position.

| Reference grid | Stack weights | Median stack-to-original formal sigma | P90 |
| --- | --- | ---: | ---: |
| First visit | Equal | 1.259 | 1.475 |
| First visit | Inverse input variance | 1.158 | 1.440 |
| Second visit | Equal | 1.337 | 1.432 |
| Second visit | Inverse input variance | 1.168 | 1.436 |

The weighted stack's median formal uncertainty is 15.8–16.8% higher than the original-pixel fit, close to the 15.3–15.5% range in the earlier M20 test. The robust normalized blank scatter with inverse-variance weights is 0.916–0.918 in the Orion stacks and 0.897–0.916 in the Orion original-pixel fits. No positive blank exceeded five formal sigma. These dispersion ratios differ from M20 and describe the selected backgrounds. The result is a transfer to a separate field and nights, with the same instrument, filter and estimator; independent instrument, crowded-field and PixInsight transfer remain open.

Reproduce with `python -I -S -B orion.py DIRECTORY_WITH_ACQUISIZIONE_V3_AND_RITAGLI`, keeping the PS1 CSV and the new log and PSF manifests and bytes alongside the script. The archive has the exact inputs used. Two invocations produced identical output. No native executions or scientific closures.

