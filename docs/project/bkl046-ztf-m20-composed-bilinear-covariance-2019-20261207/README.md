# BKL-046 · One-step and composed bilinear photometry on M20

> **Rettifica del campo osservato.** Il campione ZTF 2019 di questa analisi riguarda il campo 282, selezionato alle coordinate ICRS (269,86°, −24,78°). La posizione di M20 in SIMBAD è esterna ai ritagli verificati. Le misure si riferiscono al campo osservato. [Verifica WCS](../bkl046-ztf-field282-identity-audit-20261208/README.md)

Five frozen M20 pairs contribute 287 common stamp locations on both images, or 574 blank-flux measurements for each route. All routes have identical effective displacement where translated: a half pixel along both axes, applied either directly or in two quarter-pixel steps. The unshifted route is retained as a control. All use the same starting pixels and matched transformed empirical PSF on an affine background. Stamps are non-overlapping and finite, and the required input masks permit all routes on both images.

Under equal independent input pixel variance from the archived ZTF sigma, compare three propagation rules. Full retains the interpolation covariance through the composed adjoint. Final diagonal computes the correct individual variance of each final pixel from the full composed interpolation kernel, then drops the covariance between final pixels. Step diagonal drops the covariance after each step. The direct flux and original-pixel adjoint evaluations must agree within 1e-8 DN.

| Route | Robust normalized blank scatter, full | Final diagonal | Step diagonal | Blank scores above five formal sigma, full / final / step |
| --- | ---: | ---: | ---: | ---: |
| Native | 0.957 | 0.957 | 0.957 | 0 / 0 / 0 |
| Direct half pixel | 1.043 | 1.809 | 1.809 | 0 / 6 / 6 |
| Two quarter-pixel steps | 1.066 | 1.900 | 2.242 | 0 / 6 / 9 |

The two-step route has a final single-pixel variance 1.3924 times the step-diagonal estimate, before considering covariance between final pixels. Median full formal photometric sigma relative to native is 1.0068 for the direct route and 1.0097 for two steps under this estimator. This is a controlled translation and blank-flux experiment. Distortion, weighted stacks, nonwhite input noise and native PixInsight transfer remain open.

Reproduce with `python -I -S -B ricampionamento-composto.py CUTOUT_DIRECTORY DEPTH_REPORT METADATA_CSV PS1_CSV ORIGINAL_BLIND_REPORT EMPIRICAL_PSF_DIRECTORY EXACT_POSITION_REPORT SINGLE_INTERPOLATION_REPORT`. Two invocations produced identical output. No native executions or scientific closures.

