# Offline ACS time comparison

Use `acs_clock.compare_exposure` after matching a single ACS/WFC exposure by
identity, verifying source bytes, checking unique cards, and establishing
that the times are comparable. Supply stripped ASCII decimal strings for
FITS EXPSTART, EXPEND and EXPTIME and the ESA start_time_mjd and end_time_mjd
as catalogue_start and catalogue_end. Do not pass floating point values.
The accepted subset has up to five integer and twelve fractional digits
with optional uppercase E+04. The interval is MJD [56000, 60000), spans
under 86400 seconds, matching calendar days at each endpoint. Reject
ambiguous labels and leap-second instants upstream.

The diagnostic assumes a fixed 86400-second fraction for FITS and a UTC
day fraction for ESA. Both elapsed coordinates include prior leap seconds.
The three long days in range come from IERS Bulletins
[C43](https://datacenter.iers.org/data/16/bulletinc-043.txt),
[C49](https://datacenter.iers.org/data/16/bulletinc-049.txt) and
[C52](https://datacenter.iers.org/data/16/bulletinc-052.txt).
The nominal start offset assumes fixed fractions for both. Positive offsets
mean FITS is later. Picoseconds preserve decimal arithmetic, not instrument
accuracy. The two span residuals subtract EXPTIME separately. Never silently
remove a residual at midnight or use scheduled SPT windows as actual times.

For the private comparison archive recorded under hstLeap20261226, all
217 exposure start offsets (nominal and modeled), modeled end offsets and
catalogue span residuals matched the archived decimal calculations exactly.
Only jbfn16lfq crossed a leap boundary. Its catalogue span residual remains
+999999698010 ps. The model was selected after examining the 201 exposures.
The 16 other exposures test transfer within the same catalogue only.

This function does not verify time provenance, rewrite timestamps, issue
TIME_PROOF, modify the registry or launch software. Even a zero residual
returns UNKNOWN and null acquiredUTC.
