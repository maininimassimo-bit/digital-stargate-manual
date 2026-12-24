# Offline persistence diagnostic for BKL-051

Use only with two distinct earlier references and two distinct later exposures
registered on the same grid. The caller verifies exposure provenance, order,
mask propagation and calibration. Sharing references and selecting positions
on the combined image induces dependence. No independent significance,
discovery, veto or production dispatch follows from these flags.

1. Supply a combined peak with integer sign ±1, positive score strictly
   above 3 and local [x, y] offsets within ±10 pixels. Preserve fractional
   positions. Never substitute the injected position for the measured peak.
2. For every earlier/later pair supply a later-minus-scaled-earlier
   difference image and its propagated invalid mask. Both are 101 × 101
   arrays in [row=y, column=x] order, origin at index (50, 50). Transpose
   both inputs if stored x-first. A bad pixel in either the radius-12 fit
   or central 29 × 29 scale region invalidates the measurement.
3. Fit the signed amplitude of a unit-integral circular Gaussian plus a
   plane with unweighted least squares. Supply the effective Gaussian sigma
   in grid pixels, including smoothing, between 1 and 8. The score is a
   bilinear sample after subtracting the local median and dividing by
   1.4826 times the median absolute deviation. It is not a calibrated SNR.
4. Keep all four rows. Support requires matching flux sign and a signed
   score strictly above the supplied nonnegative threshold. A disjoint
   assignment uses two different references and two different observations.
   There are two possible assignments, sharing all four exposures.

```python
from tools.scientific_transients.forced_persistence import measure, persistence

rows = []
for earlier in references:
    for later in observations:
        image, mask, sigma = patches[earlier, later]
        row = measure(image, mask, peak["xy"], sigma)
        rows.append(dict(earlier=earlier, later=later, **row))
diagnostic = persistence(references, observations, peak, rows, threshold)
```

With NumPy installed run
`python -m unittest tools.scientific_transients.test_forced_persistence -v`.
Check that the measurement tests actually ran. The evidence checks have no
NumPy dependency. A negative persistence result can also indicate a short
transient or a moving object. Keep those candidates for separate analysis.
