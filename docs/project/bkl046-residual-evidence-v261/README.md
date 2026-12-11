# CFA interpolation with identical source exposures

The test reuses the frozen 15-exposure M8/M20 acquisition, masks, geometry and scoring bands. For every hidden target code, the comparison uses only the exposures where both the nearest and bilinear samples are valid. It requires at least three such exposures and takes the median separately for each method. The replay reproduces the complete report byte for byte. The archived verifier verifies all prior v260 results for the same experiment with independent per-method exposure selection.

| Hidden code range (DN) | Paired samples | Nearest median absolute relative error | Bilinear median absolute relative error |
| --- | ---: | ---: | ---: |
| 40000–49999 | 12982 | 20.23% | 28.19% |
| 50000–61999 | 7052 | 25.48% | 35.90% |

Bilinear increases the median absolute error in every held-out exposure in both bands. Matching removes differential selection of the source exposures for each sample, while the accepted subset still depends on both operators and their masks. The samples share one acquisition and have spatial dependence. The observations concern photosite-code prediction under artificial censoring. Integrated flux, an independent acquisition, real saturation and the native PixInsight operator still require validation.
