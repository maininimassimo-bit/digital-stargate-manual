# BKL-046 · Crossed source models and detection filters in M20

> **Rettifica del campo osservato.** Il campione ZTF 2019 di questa analisi riguarda il campo 282, selezionato alle coordinate ICRS (269,86°, −24,78°). La posizione di M20 in SIMBAD è esterna ai ritagli verificati. Le misure si riferiscono al campo osservato. [Verifica WCS](../bkl046-ztf-field282-identity-audit-20261208/README.md)

The five prespecified 2019 M20 pairs use the same cutouts, masks, list of sky positions, zero points and archived DAOPhot center PSFs. Each brightness and Poisson realization is rendered once and searched by both detectors, keeping the planted pixel values identical across detectors. Both injected profiles use bilinear subpixel translation. Both detection filters are zero-sum correlation kernels, evaluated at integer positions. Each detector uses its own robust blank-image scale and a five-sigma threshold. FFT correlations were checked against direct dot products with the correct orientation for the asymmetric filter.

A position is used only if its stamp is valid in both frames and neither detector finds a pre-existing peak within two pixels in either frame. The common support was 150, 130, 159, 145 and 154 positions in roster order, differing from the earlier Gaussian-only selection by one position in one pair. Association after detection uses the same 1.5-pixel tolerance.

| Injected profile | Gaussian detector, median difference at r=20.50 | DAOPhot detector, median difference at r=20.50 |
| --- | ---: | ---: |
| Bilinearly shifted Gaussian | -36.58 pp | -35.71 pp |
| Bilinearly shifted archive center PSF | -9.22 pp | -8.60 pp |

All 20 pair-by-model-by-detector contrasts at this magnitude are negative. For the DAOPhot injection and matched detection, the five differences range from -25.98 to -5.11 percentage points. The sensitivity of the contrast in this test largely follows how the source is injected, and changing the filter to the archived center shape does not restore the larger Gaussian-injection contrast. This is a result for the specified region, source population and estimator. It leaves spatial PSF modeling, crowded targets, PixInsight transfer and unique attribution to lunar illumination open.

Reproduce with `python -I -S -B filtri-incrociati.py CUTOUT_DIRECTORY DEPTH_REPORT METADATA_CSV PS1_CSV ORIGINAL_BLIND_REPORT EMPIRICAL_PSF_DIRECTORY EMPIRICAL_PSF_REPORT`. Prior inputs are linked by exact digest. Two invocations produced identical output. No native executions or scientific closures.

