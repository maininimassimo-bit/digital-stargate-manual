# Five-epoch track review

Development only. Call `motion_groups.group_tracks` with a list or tuple of
up to 512 valid hypotheses. Each entry is a tuple of a unique string ID
(1–128 characters) and a tuple of five coordinate pairs (tuples of finite
Python floats or integers up to 10 million arcseconds in absolute value).
The caller must validate identical chronological epochs, tangent plane,
units, provenance and fit validity. Do not split oversized fields into
independent chunks because that can hide neighbors.

Sort by coordinates then ID. Assign a track to the compatible group
minimizing its maximum distance to a member, breaking ties by creation
order. Compatibility requires at most one arcsecond at every epoch to
every member. Report the member minimizing the sum of maximum distances,
breaking ties by sorted input order. Retain all IDs and flag multi-member
groups and external neighbors within the same tolerance of any member.
A singleton without neighbors can still be a blend.

The two CCD 19 development fields supplied 143 valid fitted hypotheses
across two injection series. Replay reproduced 113 representatives and
their group sizes, including 20 groups needing review. This is a review
index only. Never count the representatives as confirmed objects, suppress
the original measurements, or use these results as S1 acceptance.
