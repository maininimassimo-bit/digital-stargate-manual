# NGC288 validation of wing-based aperture transfer

Eight saturated sources in eight ACS/WFC F606W 130 s exposures were paired with two short 10 s references. Of 64 candidate source/exposure pairs, the 23 previously excluded by the charge-recovery protocol remain excluded. All 41 previously measured pairs retain the 97% common support and satisfy the same comparison with direct charge summation. Each wing estimate uses the ratio of long to short flux in a clean annulus, then scales the short guide aperture. The two short references exchange roles. A passing pair must stay within 5% for both guide exchanges and both background annuli.

| Wing annulus | Passing wing transfer | Passing direct charge sum on identical support |
| --- | ---: | ---: |
| 5-8 px | 4/41 | 41/41 |
| 8-10 px | 5/41 | 41/41 |
| 5-10 px | 11/41 | 41/41 |

The test uses the archived integer centers for the long and short images. The ACS17656 diagnostic used subpixel alignment; its result does not predict the performance of this integer-centered implementation. All pairs share eight sources and the same two short exposures. The comparison tests real acquired saturation, but the design does not qualify native PixInsight, saturated-pixel reconstruction or unconditional transfer across instruments.

Both runs were byte-identical. The protocol pins the original FLT photometry and charge-recovery manifests, positions, engine, raw products and PAM chain. Execute the Python script on DSG-Shared with the existing pinned input folders to repeat.
