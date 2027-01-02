# BKL-031 F9 — Repeatable current-night planner

| Field | Value |
|---|---|
| Status | **ACCEPTED — CLOSED / POST-MERGE VERIFIED** |
| Date | 2026-09-18 |
| Governing decision | ADR-012 |
| Environment / authority | `EVALUATION` / `NONE` / `READ_ONLY` |

## Purpose

F9 converts the bounded F8 demonstration into a repeatable current-night pipeline:

`MeteoHub run discovery → ephemeral GRIB acquisition → protected-site point extraction → current-night astronomy → setup/target suitability → explainable ranking/windows → sanitised portal projection`.

## Operating model

The scheduled GitHub workflow runs four times daily at 00:15, 06:15, 12:15 and 18:15 UTC, six hours apart (02:15, 08:15, 14:15 and 20:15 Europe/Rome during CEST; 01:15, 07:15, 13:15 and 19:15 during CET). This shortens the interval during which a missed scheduled refresh can leave the projection unavailable, while keeping every run within the approved EUR 0 MeteoHub and public-repository runner path. GitHub cron is best effort and may be delayed or skipped; the portal therefore continues to enforce the 18-hour freshness ceiling and fails closed. A separately authorized `workflow_dispatch` diagnostic path is available only with explicit `ALLOW_ONE_TEST_ACQUISITION` confirmation and a purpose string. There is no daily acquisition counter, automatic retry or stale-data fallback. The public repository uses standard GitHub-hosted runners; the job additionally requires explicit activation variable `F9_ZERO_EUR_GUARD=CONFIRMED`. Once activated, each run discovers one fresh ICON-2I run, downloads the seven variables required by the accepted scoring method, extracts the governed site point server-side and disposes the temporary directory automatically.

The durable projection retains provider, authority, model, run, retrieval time, byte count and SHA-256 per source file. It never retains raw GRIB bytes or coordinates. An 18-hour run-age ceiling and complete current-night coverage are mandatory.

The projection carries forward the F8 governed setup profiles and target/source provenance. F9 recomputes a single versioned heuristic suitability score (`BKL031-F9-SETUP-SUITABILITY@1.0`) for every current target/setup pair so catalog and history candidates are comparable: framing 45%, filter/signal 30%, and image-scale/object-class 25%. This F9 method is distinct from the bounded F8 scores; it is a heuristic, not an optical calibration. Astronomy is recomputed for the current night using explicit Swiss Ephemeris Moshier mode plus sidereal-target geometry. The explicit `MOSEPH` flag prevents an implicit switch to external ephemeris files. No prior forecast or ranking is used as fallback.

## Target ranking and lunar suitability

F9 method `BKL031-F9-SWISSEPH-MOSHIER-SIDEREAL@1.2` keeps the existing final
advisory weights: astronomy 60%, weather 30%, and setup suitability 10%.
Target windows require two adjacent hourly samples to pass the common weather
policy, solar altitude at or below −18°, and target altitude at or above 20°.
The owner selected the 20° target-altitude floor on 2026-09-26. Targets are
ordered by their highest eligible-window advisory score; ties are broken by the
number of eligible two-hour windows, then setup-suitability score, then stable
target key. Targets without a qualifying window follow those with one.

The astronomy factor retains altitude, darkness, and a lunar term with the
existing 0.55 / 0.20 / 0.25 weights. The lunar suitability factor is
`1 - illuminatedFraction × max(0, sin(radians(clamp(moonAltitudeDeg, 0°, 90°)))) × max(0, 1 − separationDeg / 90°)`.
It reduces the lunar contribution when the Moon is above the horizon, more
illuminated, and closer to the target. Its per-window penalty and mean lunar
inputs are shown for explanation. This is an advisory heuristic: it does not
model atmospheric extinction, local obstructions, filter-specific skyglow,
seeing, or physical setup limits and is not a scientific performance
calibration. It does not create an observing go/no-go or device command.

## Failure behavior

Discovery failure, HTTP/content-type mismatch, oversized GRIB input, missing messages, non-finite values, variable-time misalignment, missing night coverage, stale run, invalid setup/target binding, privacy leakage or authority drift aborts publication. Because the consumer independently recomputes freshness, an old projection becomes unavailable rather than historical evidence being shown as current.

## Weather eligibility for ranked windows

The portal's hourly weather signal and ranked forecast windows use the same
published F9 eligibility policy. A forecast hour is eligible only when cloud
cover is at most 20%, precipitation is zero, wind is at most 15 km/h, gusts
at most 20 km/h, and relative humidity at most 90%. The dew-point margin is
computed per hourly sample as ambient temperature minus dew-point temperature;
a margin at or below 3 °C is NO-GO, and only a value above 3 °C passes this
planner check. This owner-selected F9 planning threshold is versioned as
`DSG-F9-PLANNER-WEATHER-GATE@1.3` (numerical zero handling added on 2026-10-14;
physical weather limits are unchanged after the explicitly declared normalization below). On 2026-09-27 the owner separately amended
the BKL-032 dew-point readiness threshold to the same ≤3 °C blocking boundary
(DLG-144); this does not merge the planner and readiness policies, whose other
weather constraints remain distinct. The 20% cloud limit is the owner's stricter
planning constraint for dome/session suitability and does not replace or
change the BKL-032 cloud threshold of 50%.

Each hourly row is explicitly GO or NO-GO with its failing weather reasons.
Multi-hour forecast windows are omitted from ranking when any included hourly
sample violates a required bound; unavailable, stale, incomplete or malformed
weather inputs fail closed and do not produce an eligible window. Consequently,
the target ranking is advisory only and can be absent while an older projection
is awaiting the next routine refresh. This presentation is not operational
readiness, dome-opening authorization, scheduling, command or Safety Authority;
BKL-032 and local physical interlocks retain their respective authority.

## Cost and retention

### Accumulated precipitation precision

The ICON-2I run `2026100600` reproduced a previously uncovered failure:
the nearest-point total fell from 0.00390625 to 0 mm between 05:00 and
06:00 UTC, while the two GRIB `packingError` values were 0.001953125 and
0.00390625 mm. This decrement is compatible with the declared packing
uncertainty; it is not evidence that precipitation was absent. The diagnostic
used the currently available official run, not retained bytes from the failed
workflow. Raw GRIB was deleted; no site/grid coordinates are published.

The reader requires accumulation from step zero, one origin/grid/nearest point,
the supported kg m**-2 unit and finite nonnegative packing errors. Duplicate
valid times and changed accumulation identities abort acquisition. A negative
difference is accepted only within the sum of the two endpoint errors, without
an extra fixed tolerance. That hour carries `precipitationUncertain: true`;
its numeric placeholder is zero, but both publisher and consumer exclude it
from eligible windows and display its precipitation as indeterminate, including
the nightly total. Larger regressions or missing precision evidence abort
publication. Policy 1.2 retained every positive amount even below display precision;
policy 1.3 introduces only the bounded numerical-zero convention described below.
Version 1.1 projections cannot
be reused as version 1.2, and older consumers suspend their ranking when they
see the new policy identifier.

This interpretation follows the [ECMWF ecCodes packing-precision explanation](https://confluence.ecmwf.int/plugins/viewsource/viewpagesrc.action?pageId=208501579).
The ECMWF product-specific fixed thresholds are not adopted for ICON-2I.

The approved monetary budget is EUR 0. MeteoHub is a no-fee open-data path and standard GitHub-hosted runners are free for this public repository. The explicit activation guard remains enabled. The workflow uploads no artifacts and commits only the sanitised JSON projection. GRIB retention is `NONE_EPHEMERAL_ONLY`.

### Numerical zero for negligible positive traces — 14 October 2026

The published ICON-2I run 2026101412 contained hourly increments up to
2.946505750977754e-16 mm. The strict positive-value comparison classified all
16 samples as rain despite mean cloud cover 4.65625%. The Owner requested correction.
The new **advisory numerical convention** treats only values in (0, 1e-12] mm
as numerical zero. This is an explicit fixed tolerance, nine orders below the
0.001 mm display precision; it is not an ecCodes-derived error bound, nor proof
that the original model values are bitwise zero. The original positive values
remain in `precipitationNumericalTraceMm` for audit.

Do not clip arbitrary increments to the GRIB `packingError`: a small real shower
can lie below that uncertainty. Values above 1e-12 mm remain positive, including
1e-7 mm and 0.0001 mm; indeterminate hours remain ineligible. Temperature, cloud,
wind, gust, humidity and dewpoint constraints and the negative-accumulator checks
are preserved. Publisher normalization precedes weather factors and ranking;
the consumer requires policy 1.3 and validates the normalized fields. The sky
summary, table, gates and windows therefore use the same effective precipitation.

`--normalize-existing` re-derives a sanitized public projection deterministically,
recomputes weather factors and windows, and runs the full validator. Run, source
hashes, retrieval/generation timestamps and astronomy are preserved: conversion
does not make stale data fresh. Unrecognized policies fail closed. Scheduled
acquisition applies the same normalization to every new run.

Rollback must restore a matching producer/consumer policy and re-derive or freshly
acquire its projection; older consumers suspend ranking on 1.3. Never remove the
uncertainty handling from the 6 October correction or silently change BKL-032.

## Acceptance boundary

Closure evidence is recorded in `docs/project/BKL-031-CLOSURE-2026-09-18.md`. PR #301 merged at `4a509d574a004fe7fb72bc6c678c9e7f71fe821f`; the governed workflows, documentation validation, Word generation and GitHub Pages deployment passed, and the public Manciano planner was verified directly. The F9 weather-eligibility portal increment is recorded in PR #373, merged as `fd59ba711697efcd324af8a77ae78855fb174f40` on 2026-09-24; its post-merge F9 governance, strict documentation validation and Pages workflows succeeded. S10 remains `UNAVAILABLE`; the capability remains advisory, read-only and outside readiness, scheduling, command and Safety Authority.


### Hourly precipitation endpoints, 2 January 2027

For an hourly sample at time t, subtract the TOT_PREC value at t minus one hour from the value at t. Both endpoints must belong to the same validated accumulation series. Missing values of other variables at the earlier endpoint do not extend the interval. Without the preceding hourly accumulation, mark precipitation as indeterminate using the existing uncertainty flag and exclude the sample from eligible windows. Retain the regression check across consecutive common samples, including gaps. This applies to newly acquired projections.
