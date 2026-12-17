"""Audit spatial residuals of the actual SMP31 restorations against the separate 590 s exposure."""
from hashlib import sha256
import json
from pathlib import Path
import sys

import numpy as np


ROOT = Path(__file__).parent.parent / "BKL046-DeMCELS-SMP31-recupero-reale-controllo-590s-20261206"
SCRIPT_PIN = "619e86929c7d6b487ecbb646e101954207f4de3ed7b55790a677ec71adc3bd9c"
REPORT_PIN = "d3770944b4311f9144d6de31fbc603e53f7bfb417aadad129ee73ea9a724c1a7"
OBSERVATION_POINT = '            cases.append({"long":name,"independent30SecondTemplate":short,'


def checked(path, expected):
    data = path.read_bytes()
    if sha256(data).hexdigest() != expected:
        raise ValueError(f"{path.name}: fingerprint differs")
    return data


def spatial(target, restored, proxy, support, point):
    east, north = point.spherical_offsets_to(target["sky"])
    east, north = east.arcsec, north.arcsec
    quadrants = {
        "NE": (east >= 0) & (north >= 0),
        "NW": (east < 0) & (north >= 0),
        "SE": (east >= 0) & (north < 0),
        "SW": (east < 0) & (north < 0),
    }
    output = []
    for radius, weights in zip((1.5, 2.5, 3.5), target["weights"], strict=True):
        select = (weights > 0) & support
        coverage = float(weights[select].sum() / weights.sum())
        assert coverage >= .995
        w = weights[select]
        recovered = restored[select]
        reference = proxy[select]
        delta = recovered - reference
        normalization = float(w @ reference)
        total = float(w @ recovered)
        assert min(normalization, total) > 0
        residual = w * delta / normalization
        region_stats = {}
        for label, region in quadrants.items():
            inside = region[select]
            subtotal = float(w[inside] @ reference[inside])
            assert subtotal > 0
            region_stats[label] = dict(
                referenceShare=subtotal / normalization,
                signedDifferenceRelativeToRegion=float(w[inside] @ delta[inside]) / subtotal,
            )
        centroid_shift = [float((w * recovered) @ coord[select]) / total
                          - float((w * reference) @ coord[select]) / normalization
                          for coord in (east, north)]
        output.append(dict(
            radiusArcsec=radius, supportFraction=coverage,
            signedFluxDifference=float(residual.sum()),
            summedAbsolutePixelDifference=float(np.abs(residual).sum()),
            positiveResidualFlux=float(residual[residual > 0].sum()),
            negativeResidualFluxMagnitude=float(-residual[residual < 0].sum()),
            centroidOffsetEastNorthArcsec=centroid_shift,
            centroidOffsetMagnitudeArcsec=float(np.hypot(*centroid_shift)),
            quadrants=region_stats,
        ))
    return output


def run():
    code = ROOT / "verifica.py"
    source = checked(code, SCRIPT_PIN).decode("utf-8")
    baseline = json.loads(checked(ROOT / "riscontro.json", REPORT_PIN))
    assert source.count(OBSERVATION_POINT) == 1
    hook = ('            observe(name, short, target, restored["intensity"], '
            'proxy_value, support, mask["SOURCE"])\n')
    results = {}

    def observe(long, short, *values):
        key = long, short
        if key in results:
            raise ValueError("Duplicate observation")
        results[key] = spatial(*values)

    observed_source = source.replace(OBSERVATION_POINT, hook + OBSERVATION_POINT)
    context = {"__name__": "pinned_reconstruction", "__file__": str(code), "observe": observe}
    exec(compile(observed_source, str(code), "exec"), context)
    recalculated = context["run"]()

    official = {(c["long"], c["independent30SecondTemplate"]): c for c in baseline["cases"]}
    rerun = {(c["long"], c["independent30SecondTemplate"]): c for c in recalculated["cases"]}
    assert official.keys() == rerun.keys() == results.keys() and len(results) == 17
    cases = []
    for (long, short), radii in sorted(results.items()):
        for a, b, s in zip(official[(long, short)]["radii"], rerun[(long, short)]["radii"], radii, strict=True):
            assert a["radiusArcsec"] == b["radiusArcsec"] == s["radiusArcsec"]
            signed = a["filled"]["fractionalDifference"]
            assert abs(signed - b["filled"]["fractionalDifference"]) < 1e-12
            assert abs(signed - s["signedFluxDifference"]) < 1e-12
            assert abs(signed - s["positiveResidualFlux"] + s["negativeResidualFluxMagnitude"]) < 1e-12
            assert abs(signed - sum(q["referenceShare"] * q["signedDifferenceRelativeToRegion"]
                                   for q in s["quadrants"].values())) < 1e-12
        cases.append(dict(long=long, short=short, radii=radii))

    summary = {}
    for index, aperture in enumerate((1.5, 2.5, 3.5)):
        rows = [c["radii"][index] for c in cases]
        within = [r for r in rows if abs(r["signedFluxDifference"]) <= .05]
        summary[str(aperture)] = dict(
            withinFivePercentIntegrated=len(within),
            withinIntegratedWithMoreThanFivePercentAbsoluteResidual=sum(
                r["summedAbsolutePixelDifference"] > .05 for r in within),
            withinIntegratedWithMoreThanFivePercentInAtLeastOneQuadrant=sum(
                max(abs(q["signedDifferenceRelativeToRegion"]) for q in r["quadrants"].values()) > .05
                for r in within),
            maxAbsoluteResidualWithinIntegrated=max((r["summedAbsolutePixelDifference"] for r in within), default=None),
            centroidOffsetRangeArcsec=[min(r["centroidOffsetMagnitudeArcsec"] for r in rows),
                                      max(r["centroidOffsetMagnitudeArcsec"] for r in rows)],
        )
    return dict(schema="BKL046_SMP31_REAL_SATURATION_SPATIAL_RESIDUALS_V1",
                evidenceSha256=REPORT_PIN, implementationSha256=SCRIPT_PIN, proxy=baseline["proxy"],
                totalChecksAgainstPinnedPhotometry=51, pixelWiseCovarianceModeled=False,
                sameExposureTruthAvailable=False, certifiedSpatialResolutionOrDeconvolution=False,
                scientificClosure=False, summary=summary, cases=cases)


if __name__ == "__main__":
    result = run()
    with Path(sys.argv[1]).open("x", encoding="utf-8", newline="\n") as out:
        json.dump(result, out, indent=2, allow_nan=False)
        out.write("\n")

