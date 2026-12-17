# BKL-046 — CAL-9560 same-visit calibration sequences

Program 9560 provides repeated ACS/WFC1 F555W exposures at gain 2 in a 1024 x 1024 subarray, amplifier A. Visit 02 contains 8 exposures of 1.2 s, 13 of 12 s and 4 of 120 s at the same commanded offset. Visit 01 also provides an HRC F606W gain-4 sequence, a separate detector domain.

Two 12 s and two 120 s full FITS files were acquired and verified against their pinned headers and hashes. All four WFC subarray products map the 100 x 100 detector sampling grid into each other. None of their DQ arrays contains the 256 or 2048 bit. Bit 4096 is present and is not classified as saturation by this check. CAL-9560 satisfies the timing and geometry screen in its subarray/filter domain. A source-level reference for saturation, reproducible aperture photometry and scientific qualification remain open. This comparison does not transfer the result to GO-9433 F606W full-frame data.
