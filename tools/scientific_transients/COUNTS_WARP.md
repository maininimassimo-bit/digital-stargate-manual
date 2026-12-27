# Offline registration of integrated counts

Use `counts_warp.warp_counts` with calibrated counts per input pixel on a
locally affine grid. Tested with NumPy 2.3.5 and SciPy 1.16.3 on DSG-Shared.
Run `python -m unittest tools.scientific_transients.test_counts_warp -v`
with both installed. Skips do not establish qualification.

For an N by 2 table of output centers in zero-based (x,y) order and a
3 by 2 fitted matrix M mapping [x,y,1] to input coordinates:

```python
centers = output_xy @ M[:2] + M[2]
counts, invalid = warp_counts(image, bad, centers.T[::-1], M[:2])
```

Include saturation and detector defects in the explicit boolean mask.

For DECam calibrated counts use
`warp_decam_counts(image, dq, weights, centers_yx, linear_xy)`.
First verify exposure, CCD, processing version and pixel registration of all
three planes externally. Equal shapes alone cannot establish alignment.
Only zero DQ with a finite positive weight is eligible. A positive weight can
occur on a flagged pixel. The weight map is used for rejection only and does
not propagate variance. Keep the output invalid mask with the counts.
Nonfinite samples are automatically masked. A single contributing bad sample
or an out-of-bounds quadrature node invalidates the output. Zero is a
placeholder there. Dilate the mask through the full downstream convolution
support before measuring residuals. Use tiles to limit memory.

The absolute Jacobian converts the mean of 16 bilinear midpoint samples
to counts per output pixel. This is approximate. It smooths even at unity
scale, induces correlated noise and does not propagate variances. Singular
values outside [0.5, 2] are rejected. This range limits sampling, without
certifying photometric accuracy. Do not use for surface brightness or
infer significance directly from resampled pixels.

## Independent input noise

For a separately validated variance plane in squared counts, use
`counts, invalid, F = warp_counts_noise(image, bad, variance, centers_yx, linear_xy)`.
Combine DECam flags and weights with `decam_invalid` first. Do not infer the
variance from a weight map without checking its convention and noise terms.
Nonpositive or nonfinite variance rejects the affected support. Discard invalid
outputs even though their factor rows and counts are zero.

For fixed geometry and independent input noise, the covariance is `F @ F.T`.
Use `F.multiply(F).sum(axis=1)` for the diagonal. For a finite vector of aperture
coefficients `a` with invalid outputs excluded, use `np.sum((F.T @ a)**2)`
for the variance of the weighted sum. Do not form dense image covariance.
Use bounded tiles with full interpolation support. Combine coefficients for
shared input pixels across tiles before squaring. This model omits correlated
calibration errors, uncertain registration and input covariance.

NGC 3621 is a development field. The short exposure alternative was chosen
after observing saturation. Reproducing the two catalogues checks regression
only. Neither run counts toward independent confirmation or production.
