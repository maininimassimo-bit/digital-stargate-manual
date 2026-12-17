# Does a wider aperture rescue real WFC3/UVIS saturation trails?

We reproduced all 892 previously screened Omega Centauri F814W source/exposure records byte for byte at the measurement-object level. The paired sensitivity experiment keeps the same stellar positions, long exposures, two short references, 1-pixel margin around a trail, 97% common usable support and 5% photometric tolerance for three radii. It uses the same disjoint sky annuli (20–23 and 25–28 pixels) at every radius. This isolates the radius change within the settings of this comparison.

| Aperture radius | Trail not contained | Other saturation component in aperture | Measured | Within 5% |
| ---: | ---: | ---: | ---: | ---: |
| 12 px | 602 | 153 | 3 | 1 |
| 15 px | 462 | 243 | 1 | 0 |
| 18 px | 356 | 319 | 0 | 0 |

At 18 pixels, 246 of the 602 cases initially rejected as uncontained get another rejection. These comprise 139 other saturation components, 63 cases with insufficient common support, 29 with no verified short centroid and 15 with incomplete short footprint. The other 356 still have uncontained trails. The result is for a crowded field with this instrument, masks and reference images. It preserves all diagnostic failures, including cases preempted by an earlier rejection test. The result does not determine physical charge loss, isolate ADC clipping in an ADC-flagged cohort, or validate a native implementation.
