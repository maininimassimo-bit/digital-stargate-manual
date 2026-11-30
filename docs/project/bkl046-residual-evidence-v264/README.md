# NGC288 saturation wings at integer and subpixel centers

Reuse the fixed ACS/WFC F606W source and exposure roster. For each clean short reference fit a translation on pixels within radius 5–11, with a 2-pixel guard around the long saturation trail. Use a fixed training footprint across a ±1 pixel grid with step 1/8 pixel. Final estimates are scored on common valid pixel offsets against the same observed integer-centered short reference flux. Both sky models and guide exchanges must satisfy the 5% threshold.

| Wing annulus | Common measured cases | Integer passes | Subpixel passes | Direct charge sum passes |
| --- | ---: | ---: | ---: | ---: |
| 5–8 px | 13 | 1 | 4 | 13 |
| 8–10 px | 13 | 0 | 2 | 13 |
| 5–10 px | 13 | 3 | 3 | 13 |

The common support filter rejects 28 of the 41 prior cases and retains four of the eight sources. There are 23 additional exclusions inherited from the prior charge-recovery protocol. Five of the 13 measured cases have at least one registration optimum on the search grid boundary. These outcomes limit inference about wider grids, lost cases, other instruments, and the true saturated core. The two background and guide variants reuse the same measurements. Both executed results match byte for byte. No PixInsight run was performed.
