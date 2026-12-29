# S1 crossed calibration sensitivity

This offline calculation explores a hypothetical zero-alarm outcome. It has
no dispatch or acceptance authority. It does not estimate dependence.

Supply two independently audited mappings keyed by the same 59 CCD numbers.
Use one entry per triplet. Verify exposure membership and constancy across
the three headers before constructing the mappings. Reject duplicate CCDs
before conversion to dictionaries. Strip only the final CCD suffix from
STARFIL. Use None for an absent keyword. In the second mapping retain the
exact tuple (PHOTREF, PLVER, FILTER). Missing STARFIL is modeled as a private
group, which cannot establish independence in the real data.

For marginal alarm probability p, an independent shock of weight w has
survival probability (1-p)^w. Each trial shares a star-family shock of
weight x and a reference-tuple shock of weight y and has a private shock
of weight 1-x-y. Weights partition negative log survival. For S star groups
and R reference groups the all-zero probability is
(1-p)^[59(1-x-y) + Sx + Ry]. Invert at 0.05 for the one-sided 95% limit.
The exponent counts weighted shocks and is not an empirical sample size.

On the Clock C metadata snapshot, 35 star groups (one missing) and 46
reference groups give 48 and 15 pairs, with 10 in common. The limit is
4.950761% at zero weights and 5.106859% at x=y=0.05. It reaches 5% at
x=y approximately 0.016109. This scenario does not replace the protocol.

Archived graph SHA-256
`1b1275a0e4d00921b720e26ce668429f338b31a76c08eb88cf92c13067e16523`.
Independent decimal calculation SHA-256
`816a3e066e1d780513021d4eace8d1b98bc78ad45bc36413b947868ec51a7252`.
