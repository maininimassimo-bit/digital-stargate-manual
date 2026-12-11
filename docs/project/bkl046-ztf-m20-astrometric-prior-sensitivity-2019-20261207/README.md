# BKL-046 · Position-error sensitivity of two-source M20 fits

> **Rettifica del campo osservato.** Il campione ZTF 2019 di questa analisi riguarda il campo 282, selezionato alle coordinate ICRS (269,86°, −24,78°). La posizione di M20 in SIMBAD è esterna ai ritagli verificati. Le misure si riferiscono al campo osservato. [Verifica WCS](../bkl046-ztf-field282-identity-audit-20261208/README.md)

The five pairs, the 200 previously accepted sky locations and three Poisson realizations are held fixed. This analysis rerenders the exact same target/companion photons as the known-position comparison, then freezes the image pixels and changes only the coordinates passed to its two-source fit. The exact-position control reproduces every prior aggregate exactly. Deterministic angle draws give each sky position a fixed direction, shared between both images and between hypotheses. The test applies common shifts of 0.25 and 0.50 pixels, and companion-only shifts of 0.25, 0.50 and 1.00 pixels. The fit keeps the original unflagged pixel support even when the PSF shifts.

At 2 arcsec, the r=20.25 target gives the following descriptive results. Above and below refer to the lunar horizon. Counts are out of 600 realizations per side. The bias is the median across the 15 per-exposure-realization medians of fractional target flux error, calculated before imposing the five-formal-sigma cutoff.

| Positional error | Both fluxes above threshold, above / below | Median target flux bias, above / below |
| --- | ---: | ---: |
| Exact positions | 53 / 254 | -4.69% / -5.17% |
| Common 0.50 px | 122 / 297 | +2.57% / +3.81% |
| Companion only 0.50 px | 147 / 322 | +8.77% / +6.72% |
| Companion only 1.00 px | 227 / 367 | +34.86% / +31.71% |

For the companion-only one-pixel error, the increase in threshold crossings accompanies substantial positive target-flux bias. At 4 and 6 arcsec the corresponding median bias is negative in this sample. The single-source control with the target present and companion absent produced zero above-threshold companions in every tested cell. This control is asymmetric and does not test leakage from a companion-only scene into a nonexistent target. The test leaves PSF mismatch, correlated noise and PixInsight transfer open.

Reproduce with `python -I -S -B errori-astrometrici.py CUTOUT_DIRECTORY DEPTH_REPORT METADATA_CSV PS1_CSV ORIGINAL_BLIND_REPORT EMPIRICAL_PSF_DIRECTORY BLIND_BLEND_REPORT EXACT_POSITION_REPORT`. Two invocations produced identical output. No native executions or scientific closures.

