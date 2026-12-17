# BKL-046 · Spatial sensitivity of real RGGB photometry

The published half-stack fluxes for M8–M20 and IC 1805 are compared after omitting one occupied cell at a time from a 3×3 grid over the observed stellar extent in each sequence. Detector positions are from the pinned first-frame M8–M20 stamp manifest and IC 1805 registration reference. The grid uses all candidate positions, including stars lacking shared photometric support. Both reconstruction routes are evaluated on the same stars. A second check restricts each channel to stars measurable in all three channels and both calibrations. The original P90 values reproduce from the per-star fluxes to within 10⁻¹² percentage points.

Each interval below is the minimum and maximum change in P90 across cell omissions, in percentage points. Negative means smaller half-stack disagreement for strict bilinear debayer before deposition.

| Sequence and channel | Full sample change A/B | Range A | Range B |
| --- | ---: | ---: | ---: |
| M8–M20 R | +0.233 / +0.277 | +0.028 to +0.733 | +0.074 to +0.641 |
| M8–M20 B | −0.331 / −0.297 | −0.426 to −0.211 | −0.398 to −0.165 |
| IC 1805 R | −0.134 / −0.266 | −0.607 to +0.209 | −0.523 to +0.104 |
| IC 1805 B | −0.802 / −0.165 | −0.838 to −0.020 | −0.478 to −0.092 |

Blue retains the same direction under all tested removals and on the common RGB cohort. The apparent red improvement on IC 1805 reverses under some removals. For green on M8–M20, the full-channel change is positive in both calibrations and becomes negative on the common RGB cohort. These are sensitivities to location and support in fixed exposure splits. They estimate neither sampling confidence for new observations nor a native PixInsight effect.

Replay with Python 3.12 and NumPy 2.3.5 using `sensibilita.py INPUT_ROOT NEW_REPORT`. Two invocations produced the same SHA-256 3ae525420bbe265e9653c1813c47e6dc5b80fc430bfd0d8c49d5bf87dd7c0b95. Native runs and scientific closures remain at zero.
