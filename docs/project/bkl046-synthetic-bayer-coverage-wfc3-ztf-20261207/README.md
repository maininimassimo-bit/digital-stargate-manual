# BKL-046 · Synthetic Bayer coverage on archived dither geometry

The positional support is frozen by the preceding WFC3 and ZTF geometry report. The test reuses all 78 UVIS1, 86 UVIS2 and 83 Orion sites with valid central support in four archived exposures. For each of RGGB, BGGR, GRBG and GBRG, a synthetic Bayer label is assigned by the integer index parity of each detector pixel. These instruments supply geometry and masks; their recorded intensity pixels are not represented as CFA measurements.

A band-dependent synthetic source is integrated over a unit native pixel and sampled at archived WCS-projected centers. A simplified square-drop accumulation uses a fixed drop width of 0.8 native pixels, an output scale of 0.5 native pixels and a 12×12 output grid. Input frames have equal weight, and flagged pixels are excluded per exposure. In the repeated-phase control the local offsets are made integer, retaining the original detector parity and each exposure's valid-pixel mask. Both arms are compared to the same native-pixel-integrated source on the common output support. The local drops are axis-aligned in the reference plane.

Across all four Bayer layouts, median red and blue coverage rose from **108 of 144** output pixels to **126** on each UVIS chip and **117** on Orion. Green coverage stayed at 144. Green median RMS error fell by 27–28% on UVIS and 13% on Orion. Red and blue errors could improve or worsen on UVIS2, and rose by 6–14% on Orion despite larger coverage. The observed dither geometry can extend support without reducing reconstruction error at the already shared output pixels.

Source noise, real spectral response, crowding, exact drop shapes under distortion, other scales and weights, actual CFA camera exposures and PixInsight remain open. No native executions or scientific closures. Two full executions produced identical output.

Reproduce with `python -I -S -B copertura-cfa.py WFC3_47TUC_INPUT_DIRECTORY ORION_INPUT_DIRECTORY FOUR_EXPOSURE_PHASE_REPORT`. This package includes the frozen phase report; exact FITS inputs remain in the previous verified WFC3 and Orion archives.

