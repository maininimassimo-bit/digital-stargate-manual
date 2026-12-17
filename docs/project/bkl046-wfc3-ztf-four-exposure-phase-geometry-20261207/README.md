# BKL-046 · Four-exposure dither phase geometry in WFC3 and ZTF

This diagnostic extends the two-exposure NGC 5986 phase test to four observed exposures and two instruments. It uses four archived WFC3/UVIS F606W observations of 47 Tuc from GO 11444 and four independent-night ZTF r observations of Orion. Input FITS bytes were reread against the existing SHA-256 manifests. For each of the two UVIS chips and the ZTF quadrant, the reference grid has 99 prespecified locations over the central 20%–80% of each detector axis. All four frames must have finite WCS positions and an unflagged 3×3 detector neighborhood at their nearest pixels.

Each location uses the four nearest detector pixel centers, projected back onto the reference WCS. Their fractional offsets define a four-row phase matrix for four Fourier components that alias at integer sampling. Its smallest/largest singular-value ratio is one for an ideal four-phase half-pixel pattern and zero for repeated identical phases. The diagnostic threshold is 0.10. The optional fixed stress applies 64 corner combinations of relative phase errors to the three nonreference exposures. These are sampled perturbations, with no claim of a bound over the entire interval or of a measured astrometric error.

| Detector | Positions in all images | Unflagged in all | Nominal ratio ≥0.10 | All tested corner perturbations at ±0.05 px per axis pass |
| --- | ---: | ---: | ---: | ---: |
| WFC3/UVIS1 | 88 | 78 | 40 | 13 |
| WFC3/UVIS2 | 88 | 86 | 47 | 13 |
| ZTF Orion CCD8 quadrant 1 | 99 | 83 | 35 | 0 |

At ±0.10 px per axis the corresponding counts are four, two and zero. Having four exposures over a location therefore supplies only an upper limit on the locally useful phase diversity in this model. The test uses a nearest-pixel point-sampling matrix and ignores pixel response, PSF, exposure weights and color mosaics. The measured quantity is archived phase geometry. CFA/Drizzle application and a native comparison remain open.

Reproduce with `python -I -S -B fasi.py WFC3_47TUC_INPUT_DIRECTORY ORION_INPUT_DIRECTORY`. The WFC3 inputs are in the verified BKL046-WFC3-47Tuc-dither-Gaia-v1 archive; the ZTF images are in the verified BKL046-ZTF-Orion-Fit-Congiunto-Stack-20261207 archive. The manifests used are included in this package. Two invocations produced identical output. No native executions or scientific closures.

