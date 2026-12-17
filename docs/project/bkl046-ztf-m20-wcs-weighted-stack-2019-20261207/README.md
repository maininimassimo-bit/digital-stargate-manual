# BKL-046 · WCS-registered two-exposure stacks on M20

> **Rettifica del campo osservato.** Il campione ZTF 2019 di questa analisi riguarda il campo 282, selezionato alle coordinate ICRS (269,86°, −24,78°). La posizione di M20 in SIMBAD è esterna ai ritagli verificati. Le misure si riferiscono al campo osservato. [Verifica WCS](../bkl046-ztf-field282-identity-audit-20261208/README.md)

Five prespecified M20 pairs contribute 332 common quiet positions. For each pair, the two real FITS WCS transformations are used to align the images on each of the two reference grids. The nonreference image is bilinearly interpolated from its calibrated pixels. The two grids and all weight rules use the same positions and finite unflagged interpolation support. Each exposure is put on the same photometric zero-point scale. Its matched empirical PSF is transformed with the identical WCS mapping before weighting, and flux is estimated with an affine background.

Three stack weights were compared: equal weights, inverse calibrated input-pixel variance, and inverse individual output-pixel variance after interpolation. Formal flux noise was calculated both with the full adjoint and with diagonals only. Applying the full adjoint to the original input pixels reproduces the stack flux within 1e-8 DN. The model uses a single archived white-noise scale per exposure and assumes noise independence between exposures.

| Reference grid | Stack weights | Median full formal sigma / equal weights | Robust normalized blank scatter, full / diagonal | Positive blanks above 5 sigma, full / diagonal |
| --- | --- | ---: | ---: | ---: |
| Moon above | Equal | 1.000 | 1.098 / 1.179 | 0 / 0 |
| Moon above | Inverse input variance | 0.912 | 1.136 / 1.366 | 0 / 1 |
| Moon above | Inverse output-pixel variance | 0.969 | 1.110 / 1.471 | 0 / 2 |
| Moon below | Equal | 1.000 | 1.124 / 1.353 | 0 / 1 |
| Moon below | Inverse input variance | 0.953 | 1.155 / 1.233 | 0 / 1 |
| Moon below | Inverse output-pixel variance | 1.042 | 1.115 / 1.338 | 0 / 1 |

Under the formal noise model, inverse input-variance weights improve on the equal stack for both grids. Weighting by output pixel variance alone gives grid-dependent performance when measured with the full flux variance. Empirical blank scatter remains 1.10–1.16 times the fully propagated sigma; no choice is established as universally optimal. The test is limited to these two-exposure stacks, this PSF estimator, and the archive backgrounds. Native coaddition and correlated input noise remain open.

Reproduce with `python -I -S -B stack-wcs.py CUTOUT_DIRECTORY DEPTH_REPORT METADATA_CSV PS1_CSV ORIGINAL_BLIND_REPORT EMPIRICAL_PSF_DIRECTORY EXACT_POSITION_REPORT SINGLE_INTERPOLATION_REPORT COMPOSED_INTERPOLATION_REPORT`. Two invocations produced identical output. No native executions or scientific closures.

