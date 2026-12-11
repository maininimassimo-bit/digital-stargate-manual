# NGC288 detector charge and AstroDrizzle bit 4096

The current calculation reproduces the original 64 source/exposure measurements, their astrometric registrations and all exclusion decisions. Fourteen of the 23 excluded cases have bit 4096 inside the aperture. The diagnostic clears only that bit in transient arrays, then applies the same 97% support, full-well-trail containment, DQ, crowding and flux thresholds. No archived input is edited and every original exclusion is retained.

Of those 14 cases, 10 become measurable in the counterfactual. 10 meet the 5% flux threshold against both short references with both background annuli. 0 fail it. The largest absolute counterfactual error among measurable cases is 2.21%. The nine excluded cases with no 4096 pixel in the aperture remain outside this diagnostic.

This is a sensitivity test for the use of an archived rejection mask. It leaves open the physical identity of the flagged pixels and the comparability of standalone calibration for the long exposures. Repeat the experiment from the pinned original FITS, PAM maps, Gaia anchors, short-reference measurements and code. The two results are byte-identical.
