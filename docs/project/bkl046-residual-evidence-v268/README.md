# Observed ADC clipping is outside the frozen Omega Centauri apertures

We scanned all eight DQ chip planes of the four pinned WFC3/UVIS F814W images before applying any photometric veto. The planes contain 309 ADC-flagged pixels, and all also carry the full-well bit. The ledger for the 892 selected source/exposure cases was reproduced and none of their apertures contains a DQ 2048 pixel, even at radius 18 px. Thus competing rejection statuses are not hiding ADC clipping in the selected sample.

A separate all-chip screen groups the ADC pixels into eight-connected components, transforms the centroids to sky using the validated FPR affine and archive WCS, and matches the two long integrations at 0.15 arcsec. Each long image has 21 components. There are 17 geometrically unambiguous pairs. Seven have an aperture footprint in ibla01eiq, six of which meet the DQ/finite-value support rule. The other short exposure idva07oqq has no full footprint at those pair locations. No pair has two clean short references. Positions are geometric candidates and do not assert a source identity or flux accuracy.

The short check requires a complete radius-12 detector footprint, finite science values, 97% accepted DQ and zero full-well or ADC flags within the aperture. Both checks are reproducible byte for byte. This identifies locations for follow-up with independent short exposures while preserving the original saturation veto and photometric exclusions.

[STScI UVIS calibration and bit definitions](https://hst-docs.stsci.edu/wfc3dhb/chapter-3-wfc3-data-calibration/3-2-uvis-data-calibration-steps)
