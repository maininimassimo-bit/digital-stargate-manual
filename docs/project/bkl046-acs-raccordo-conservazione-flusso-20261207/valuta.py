from collections import Counter, defaultdict
from hashlib import sha256
import json
from math import isclose, isfinite
from pathlib import Path
from statistics import median
import sys

INPUTS = {
    "NGC104": "9b57559999f03ea868d961b85d253a6e959669cefc62f53861bf9afaf565e6e7",
    "NGC288": "d574b3b2a4a3b65c8f91d53861484370027698bb71e4dfd17a6c1d2a431d9db3",
}
CAPS = (1, 2, 3, 5)


def checked(path, field):
    raw = Path(path).read_bytes()
    if sha256(raw).hexdigest() != INPUTS[field]:
        raise ValueError(f"{field} digest mismatch")
    item = json.loads(raw)
    if item["nativeExecutions"] != 0 or item["scientificClosures"] != 0:
        raise ValueError("Unexpected qualification scope")
    return item


def choose_width(direct, candidates, cap):
    eligible = [width for width, rate in candidates.items() if abs(100 * (rate / direct - 1)) <= cap]
    return max(eligible, default=None)


def row_metrics(case, source, exposure):
    direct = case["directChargeRate"]
    target = case["heldOutRate"]
    candidates = {item["widthPx"]: item for item in case["variants"]}
    if (set(candidates) != {0, 1, 2, 3} or min(direct, target) <= 0
            or candidates[0]["apertureRate"] != candidates[1]["apertureRate"]):
        raise ValueError("Changed recomposition scope")
    baseline = dict(fluxErrorPct=case["directChargeErrorPct"],
                    boundaryGradientRmsElectronsPerSecond=case["directChargeBoundaryRmsElectronsPerSecond"],
                    apertureRate=direct)
    metrics = {str(width): {
        "errorPct": item["fluxErrorPct"],
        "boundaryRms": item["boundaryGradientRmsElectronsPerSecond"],
    } for width, item in candidates.items() if width != 1}
    metrics["direct"] = dict(errorPct=baseline["fluxErrorPct"],
                             boundaryRms=baseline["boundaryGradientRmsElectronsPerSecond"])
    values = {width: item["apertureRate"] for width, item in candidates.items() if width != 1}
    for item in (baseline, *candidates.values()):
        if not (isfinite(item["apertureRate"]) and isclose(
                100 * (item["apertureRate"] / target - 1), item["fluxErrorPct"], abs_tol=1e-10)):
            raise ValueError("Aperture rate does not reproduce reference endpoint")
    choices = {}
    for cap in CAPS:
        width = choose_width(direct, values, cap)
        label = "direct" if width is None else str(width)
        choices[str(cap)] = dict(choice=label, **metrics[label])
    return dict(source=source, exposure=exposure, donor=case["donor"], reference=case["reference"],
                annulus=case["skyAnnulusPx"], baseline=metrics["direct"], fixedThree=metrics["3"],
                changesFromDirectPct={str(k): 100 * (v / direct - 1) for k, v in values.items()},
                cap=choices)


def summarize(rows, key):
    paired_groups = defaultdict(list)
    for row in rows:
        paired_groups[row["source"], row["exposure"]].append(row)
    extract = (lambda r: r["cap"][key]) if key in ("1", "2", "3", "5") else lambda r: r[key]
    scores = [extract(r) for r in rows]
    return dict(
        medianAbsoluteFluxErrorPct=median(abs(score["errorPct"]) for score in scores),
        medianBoundaryRms=median(score["boundaryRms"] for score in scores),
        configurationsWithinFive=sum(abs(score["errorPct"]) <= 5 for score in scores),
        sourceExposurePairsAllWithinFive=sum(
            all(abs(extract(row)["errorPct"]) <= 5 for row in group) for group in paired_groups.values()),
        choices=dict(Counter(score.get("choice", key) for score in scores)),
    )


def main(ngc104, ngc288):
    old = checked(ngc104, "NGC104")
    transfer = checked(ngc288, "NGC288")
    rows = {
        "NGC104": [row_metrics(r, "frozenSource", r["long"]) for r in old["records"] if r["status"] == "MEASURED"],
        "NGC288": [row_metrics(trial, r["source"], r["root"]) for r in transfer["cases"]
                   for trial in r.get("trials", ()) if trial["status"] == "MEASURED"],
    }
    if [len(r) for r in rows.values()] != [4, 52] or len(transfer["cases"]) != 64:
        raise ValueError("Unexpected experiment denominator")
    if len({(r["source"], r["exposure"]) for r in rows["NGC288"]}) != 13:
        raise ValueError("Unexpected paired-source roster")
    # These synthetic checks exercise fallback and exact-limit acceptance separately from the evidence.
    if choose_width(100, {0: 90, 2: 99, 3: 103}, 2) != 2 or choose_width(100, {3: 106}, 5) is not None:
        raise ValueError("Selector control failed")
    return dict(schema="BKL046_ACS_RECOMPOSITION_APERTURE_CHANGE_LIMIT_V1",
                inputs=INPUTS, rows=rows,
                summaries={field: {key: summarize(records, key) for key in
                                   ("baseline", "fixedThree", *(str(cap) for cap in CAPS))}
                           for field, records in rows.items()},
                priorStatuses={
                    "NGC104": dict(Counter(r["status"] for r in old["records"])),
                    "NGC288SourceExposures": dict(Counter(r["status"] for r in transfer["cases"])),
                    "NGC288Trials": dict(Counter(t["status"] for r in transfer["cases"] for t in r.get("trials", ()))),
                },
                nativeExecutions=0, scientificClosures=0)


if __name__ == "__main__":
    print(json.dumps(main(*sys.argv[1:]), indent=2, sort_keys=True, allow_nan=False))