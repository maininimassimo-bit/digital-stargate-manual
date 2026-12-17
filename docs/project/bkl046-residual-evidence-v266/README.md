# NGC288 long ACS exposures calibrated separately from AstroDrizzle

All eight 130 s gain-2 F606W RAW observations were archived on H: with verified byte hashes. On scratch copies, only PCTECORR changed from PERFORM to OMIT. The 18 reference FITS match the RAW and archived FLT header metadata, and all hashes are checked before the locked offline CALACS 10.4.1 run. No AstroDrizzle stage is invoked. The standalone output is compared on the original detector grids and at all 64 frozen source/exposure positions with the original short references, masks and 97% coverage criterion.

Comparison on new FLT products returned 51 targets within the 5% tolerance against both short exposures and backgrounds. Of 14 apertures marked with DQ 4096 in the archived FLT and previously rejected, 10 are measurable in the standalone products and 10 meet the 5% tolerance. 14 of their complete measurement records agree with the v265 counterfactual. All 64 detector stamps match in SCI, ERR and the DQ bits other than 4096. The original decisions and FITS products are preserved.

The validation supplies separately calibrated products for the selected ACS/WFC cases. It does not establish the physical cause of every archived flag, an unconditional rule for ignoring bit 4096, or the behavior of PixInsight's native routines. Review of each exposure and output digest is available in the evidence package. Raw and calibrated FITS are retained on H: and O:.

[STScI ACS manual recalibration](https://hst-docs.stsci.edu/acsdhb/chapter-3-acs-calibration-pipeline/3-5-manual-recalibration-of-acs-data)
