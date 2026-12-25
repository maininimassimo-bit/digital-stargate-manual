# Offline clock comparison for LCO triplets

Call `campaign_clock.audit_triplet` with a list of three tuples in acquisition
order. Each tuple contains a raw and a reduced dictionary. Extract exactly
DATE-OBS, MJD-OBS, UTSTART, UTSTOP, EXPTIME and TIMESYS as stripped ASCII
values from unambiguous FITS cards. Reject duplicate cards upstream. Verify
source identities, exposure matching and file integrity separately.

The supported subset is UTC, ordinary 86400-second days only, no leap
seconds or midnight crossings. Supply an ISO calendar date with T and
HH:MM:SS, clock values with the same time format, unsigned fixed-point
MJD and seconds, and at most nine fractional digits. Exclude leap-second
dates upstream. No time zone conversion, rounding or clock correction.
The raw and reduced values must agree numerically for each field.

Each output frame reports signed differences in nanoseconds. The gap
subtracts the previous latest end from the next earliest start. The
starts considered are DATE-OBS, MJD-OBS and the UTSTART clock on the
DATE-OBS calendar date. The latest end includes UTSTOP and the latest
start plus EXPTIME. This range covers only these reported alternatives.
It excludes RWSTART, clock drift and unreported systematic uncertainty.
Positive gaps indicate separation under these assumptions only.

See the [LCO FITS dictionary](https://lco.global/documentation/data/fits-headers/)
for the pre-2019 exposure-duration caveat. Keep the report private alongside
the source evidence. It cannot serve as TIME_PROOF or establish exposure
independence. The result always carries unknown time status and null UTC.
There is no dispatch, reservation or campaign state change.
