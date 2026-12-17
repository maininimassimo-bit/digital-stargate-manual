"""Compare two frozen Orion registration sensitivities for scientific review."""
from decimal import Decimal
from hashlib import sha256
import json
from pathlib import Path
import sys

PINS = {
    "rules": "c63ca45bdb90fea1ee673b67ad6f4b12f465199653fa778dc1682b111c9424ea",
    "evaluator": "fcad8d7f94b36b99ee754f10cf0f40978da20f14aa21ef1d42c9af9e04cdf3b7",
    "interleaved": "308b25d4b6b4e019480d2122bfa9209885531cb5b9b59b3d1e18bb3b581633a4",
}
RADII = ("3", "7")
HISTORIC = tuple(map(Decimal, ("0", "0.005", "0.010", "0.025", "0.050", "0.100")))
EXTRA = tuple(map(Decimal, ("0.015", "0.035", "0.075")))


def read(path, pin):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != pin:
        raise ValueError(f"Unexpected source: {path.name}")
    return raw


def load(rules, evaluator, interleaved):
    prior = json.loads(read(rules, PINS["rules"]))
    namespace = {"__name__": "pinned_evaluator", "__file__": str(evaluator)}
    exec(compile(read(evaluator, PINS["evaluator"]), str(evaluator), "exec"), namespace)
    angles = json.loads(read(interleaved, PINS["interleaved"]))
    if (prior["schema"] != "BKL046_MARS_ZTF_CANDIDATE_REVIEW_RULES_V1"
            or prior["thresholdsApproved"] or prior["scientificClosures"] or prior["nativeAdmission"]
            or angles["schema"] != "BKL046_ZTF_REGISTRATION_ENVELOPE_INTERLEAVED_V1"
            or not angles["originalEightDirectionReplayExact"]
            or angles["nativeAcceptanceLimitsApproved"] or angles["nativeExecutions"]
            or angles["scientificClosures"]):
        raise ValueError("Unexpected scope of candidate sources")
    return prior, namespace, angles["fields"]["Orion"]


def build(prior, expanded):
    old_rows = prior["orionFixtureGrid"]
    if tuple(Decimal(r["shiftPx"]) for r in old_rows) != HISTORIC:
        raise ValueError("Unexpected historic grid")
    samples = {Decimal(s): v for s, v in expanded.items()}
    if set(samples) != set(HISTORIC[1:] + EXTRA):
        raise ValueError("Unexpected expanded grid")
    for step, row in samples.items():
        ceiling = next(value for value in HISTORIC if value >= step)
        if Decimal(str(row["oldMatchPx"])) != ceiling or row["sharedStars"] != 199:
            raise ValueError("Expanded row differs from the frozen case")
        for aperture in RADII:
            values = row["apertures"][aperture]
            if (len(values["directionP90Pp"]) != 32
                    or values["measuredPeakPp"] != max(values["directionP90Pp"].values())):
                raise ValueError("Missing or inconsistent angles")

    rows = []
    for old in old_rows:
        shift = Decimal(old["shiftPx"])
        included = [row for step, row in sorted(samples.items()) if step <= shift]
        bounds = {}
        for aperture in RADII:
            historical = old["p90Pp"][aperture]
            peaks = [row["apertures"][aperture]["measuredPeakPp"] for row in included]
            bounds[aperture] = dict(historical=historical, expanded=max([historical, *peaks]))
        rows.append(dict(shiftPx=old["shiftPx"], apertures=bounds, expandedNonzeroLevels=len(included)))
    return dict(schema="BKL046_MARS_ORION_DUAL_SENSITIVITY_CANDIDATE_V1", pins=PINS, steps=rows,
                thresholdsApproved=False, scientificClosures=0, nativeExecutions=0)


def assess(prior, namespace, table, shift, residuals):
    legacy = namespace["orion"](prior, shift, residuals)
    if legacy["state"] != "REVIEW_ONLY":
        return legacy
    entry = next(row for row in table["steps"] if row["shiftPx"] == legacy["fixtureShiftPx"])
    outcomes = {}
    for radius in RADII:
        observed = namespace["nonnegative"](residuals[radius])
        limit = entry["apertures"][radius]
        upper = Decimal(str(limit["expanded"]))
        lower = Decimal(str(limit["historical"]))
        if observed > upper:
            status = "ABOVE_BOTH_EMPIRICAL_ENVELOPES"
        elif observed > lower:
            status = "SENSITIVE_TO_DIRECTION_GRID_REVIEW_REQUIRED"
        else:
            status = "AT_OR_BELOW_BOTH_EMPIRICAL_ENVELOPES"
        outcomes[radius] = dict(observedAbsP90Pp=str(observed), historicalP90Pp=str(lower),
                                expandedP90Pp=str(upper), comparison=status,
                                originalClassification=legacy["apertures"][radius]["classification"])
    return dict(state="REVIEW_ONLY", registrationBoundPx=legacy["registrationBoundPx"],
                fixtureShiftPx=legacy["fixtureShiftPx"], apertures=outcomes,
                psf=legacy["psf"], background=legacy["background"])


def test(prior, namespace, table):
    subset = (
        ("changedAtPointOne", "0.1", {"3": "1.0", "7": "0.15"}, "7", "SENSITIVE_TO_DIRECTION_GRID_REVIEW_REQUIRED"),
        ("changedAtPointZeroFive", "0.049", {"3": "0.1", "7": "0.092"}, "7", "SENSITIVE_TO_DIRECTION_GRID_REVIEW_REQUIRED"),
        ("changedAtPointZeroOne", "0.010", {"3": "0.1", "7": "0.0301"}, "7", "SENSITIVE_TO_DIRECTION_GRID_REVIEW_REQUIRED"),
        ("aboveBoth", "0.100", {"3": "1.405", "7": "0.161"}, "7", "ABOVE_BOTH_EMPIRICAL_ENVELOPES"),
        ("belowBoth", "0.100", {"3": "0.10", "7": "0.14"}, "7", "AT_OR_BELOW_BOTH_EMPIRICAL_ENVELOPES"),
        ("noChangeAtPointZeroTwoFive", "0.025", {"3": "0.1", "7": "0.066"}, "7", "ABOVE_BOTH_EMPIRICAL_ENVELOPES"),
        ("zero", "0", {"3": "0", "7": "0"}, "7", "AT_OR_BELOW_BOTH_EMPIRICAL_ENVELOPES"),
        ("outside", "0.10000001", {"3": "0", "7": "0"}, None, "OUTSIDE_SHIFT_FIXTURE_DOMAIN"),
    )
    cases = {}
    for name, shift, metrics, radius, expected in subset:
        value = assess(prior, namespace, table, shift, metrics)
        actual = value["state"] if radius is None else value["apertures"][radius]["comparison"]
        if actual != expected:
            raise ValueError(f"Unexpected case: {name} {actual}")
        cases[name] = value
    limits = table["steps"][-1]["apertures"]["7"]
    for bound, expected in (
        ("historical", "AT_OR_BELOW_BOTH_EMPIRICAL_ENVELOPES"),
        ("expanded", "SENSITIVE_TO_DIRECTION_GRID_REVIEW_REQUIRED"),
    ):
        result = assess(prior, namespace, table, "0.100", {"3": "0", "7": str(limits[bound])})
        if result["apertures"]["7"]["comparison"] != expected:
            raise ValueError(f"Boundary fails: {bound}")
        cases[f"equal_{bound}"] = result
    for name, shift, metrics in (
        ("rejectNonfinite", "0.100", {"3": "0", "7": "NaN"}),
        ("rejectNegative", "-0.001", {"3": "0", "7": "0"}),
        ("rejectMissing", "0.100", {"7": "0"}),
    ):
        try:
            assess(prior, namespace, table, shift, metrics)
        except ValueError:
            cases[name] = "REFUSED"
        else:
            raise ValueError(f"Invalid case accepted: {name}")
    return dict(schema="BKL046_MARS_ORION_DUAL_SENSITIVITY_REPLAY_V1", cases=cases,
                simulatedMeasurements=True, nativeExecutions=0, scientificClosures=0)


if __name__ == "__main__":
    rules, evaluator, interleaved, out = map(Path, sys.argv[1:])
    prior, module, expanded = load(rules, evaluator, interleaved)
    table = build(prior, expanded)
    report = test(prior, module, table)
    out.mkdir()
    for name, value in (("tolleranze-candidate.json", table), ("riscontro.json", report)):
        raw = (json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()
        with (out / name).open("xb") as writer:
            writer.write(raw)
        print(name, sha256(raw).hexdigest())
