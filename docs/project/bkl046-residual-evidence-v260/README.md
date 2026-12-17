# Held-out CFA censoring: nearest versus bilinear consensus

Reuses all 15 M8/M20 raw exposures and the previous frozen geometry. A held-out code in 40000–61999 is hidden from its estimator. The nearest method uses the previous one-pixel rule. Bilinear interpolation requires identical four-point stencils from the two affines, the same CFA parity, no known dark defect and all four codes below 62000. Three other exposures are required for the paired comparison.

Among 13459 paired estimates in 40000–49999 DN, median absolute relative error increased from 24.68% to 30.51%. Among 7379 paired estimates in 50000–61999 DN, it increased from 29.49% to 38.30%. The experiment scores recovered photosite codes on the same acquisition and reports separately the denominator and availability of each method. It does not validate integrated-flux recovery, actual saturated values, or PixInsight's native operators.

Replay using the path arguments in the previous held-out protocol. The comparison reuses its input hashes, library versions and acquisition subset. The verifier checks the nearest baseline against the previously published reference and checks the paired results.
