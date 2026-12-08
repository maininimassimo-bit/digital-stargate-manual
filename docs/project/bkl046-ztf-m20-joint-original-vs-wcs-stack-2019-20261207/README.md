# BKL-046 · Joint fit on original pixels versus WCS stack GLS

> **Rettifica del campo osservato.** Il campione ZTF 2019 di questa analisi riguarda il campo 282, selezionato alle coordinate ICRS (269,86°, −24,78°). La posizione di M20 in SIMBAD è esterna ai ritagli verificati. Le misure si riferiscono al campo osservato. [Verifica WCS](../bkl046-ztf-field282-identity-audit-20261208/README.md)

The same five ZTF M20 pairs and the same 332 sky positions per reference grid from dbe0e8d400064e80f5a6301dcfa0a3fcc6ff020f are retained. The earlier equal-weight stack recreates the exact stored control. Within a reference grid, each fit uses precisely the input pixels with nonzero interpolation taps. The common flux parameter, empirical per-exposure PSF and separate affine backgrounds are identical in the two routes. In the stack fit, the source and all background terms are projected through the same linear operator as the pixels.

The joint fit whitens the original inputs by their individual archive noise scales. The stacked fit uses generalized least squares with the full pixel covariance from the bilinear interpolation and the weights. The test checks that the projected stack cannot contain more formal flux information than the original-pixel joint fit with the same nuisance model.

| Reference grid | Stack weights | Median stack-to-original formal sigma | P90 stack-to-original sigma |
| --- | --- | ---: | ---: |
| Moon above | Equal | 1.324 | 1.681 |
| Moon above | Inverse input variance | 1.155 | 1.284 |
| Moon below | Equal | 1.249 | 1.549 |
| Moon below | Inverse input variance | 1.153 | 1.275 |

With inverse input-variance weights, the median formal flux uncertainty from the stack is 15.3–15.5% higher than the original-pixel joint fit. The blank-score robust scatter relative to predicted sigma is 1.12–1.15 for the original-pixel fit and 1.08–1.09 for the stack fit, with zero positive scores above five formal sigma in both. The formal gain is for the specified flat/affine nuisance model, mapped support and white-noise assumption. Empirical noise at higher source fluxes, high-order backgrounds, general coaddition methods and PixInsight remain open.

Reproduce with `python -I -S -B fit-congiunto-stack.py CUTOUT_DIRECTORY DEPTH_REPORT METADATA_CSV PS1_CSV ORIGINAL_BLIND_REPORT EMPIRICAL_PSF_DIRECTORY EXACT_POSITION_REPORT SINGLE_INTERPOLATION_REPORT COMPOSED_INTERPOLATION_REPORT WCS_STACK_REPORT`. Two invocations produced identical output. No native executions or scientific closures.

