"""Test whether smaller donor-adjusted ZTF stamp residuals improve faint PS1 agreement."""
from collections import defaultdict
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import sys


def pinned(path, digest):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != digest:
        raise ValueError(f"Hash mismatch: {path.name}")
    return raw


def unique(rows, key):
    result = {key(row): row for row in rows}
    if len(result) != len(rows):
        raise ValueError("Duplicate input key")
    return result


def compare(values):
    return dict(pairs=len(values), improved=sum(v < -1e-10 for v in values),
                worsened=sum(v > 1e-10 for v in values), tied=sum(abs(v) <= 1e-10 for v in values),
                medianDeltaMag=median(values))


def aggregate(rows, repeats, name, perturbation, blocked_visits):
    grouped = defaultdict(list)
    repeat_groups = defaultdict(list)
    for row in rows:
        if row["visit"] not in blocked_visits:
            grouped[row["faint"]].append(row)
    for row in repeats:
        if not blocked_visits.intersection(row["visits"]):
            repeat_groups[row["faint"]].append(row["deltas"])
    summaries = []
    for faint, samples in sorted(grouped.items()):
        baseline = median(abs(row["nominalResidual"] + perturbation) for row in samples)
        candidate = median(abs(row["models"][name]["residual"] + perturbation) for row in samples)
        before = repeat_groups[faint]
        if not before:
            raise ValueError("No matching repeatability blocks if block left out")
        repeat_delta = median(abs(row[name]) for row in before) - median(abs(row["nominal"]) for row in before)
        rms_change = median(row["models"][name]["rmsRatio"] - 1 for row in samples)
        summaries.append(dict(faint=faint, visits=len(samples), repeatBlocks=len(before),
                              nominalMedianAbsoluteError=baseline, profileMedianAbsoluteError=candidate,
                              catalogDelta=candidate - baseline, repeatabilityDelta=repeat_delta,
                              rmsDeltaFraction=rms_change))
    return dict(catalog=compare([r["catalogDelta"] for r in summaries]),
                repeatability=compare([r["repeatabilityDelta"] for r in summaries]),
                bothImproved=sum(r["catalogDelta"] < -1e-10 and r["repeatabilityDelta"] < -1e-10 for r in summaries),
                rmsImproved=sum(r["rmsDeltaFraction"] < -1e-10 for r in summaries),
                pairRows=summaries)


def main(donor, contrast, observed, output):
    root = Path(__file__).parent
    authority = "768b6950f99db67edb6916f015ed8dceeef4a1fb5570e016a52fc74e61993855"
    plan = json.loads(pinned(root / "protocollo.json", authority))
    ds, cs, os = [json.loads(pinned(folder / "riscontro.json", plan[key])) for folder, key in
                  ((donor, "donorSha256"), (contrast, "contrastSha256"), (observed, "observedSha256"))]
    if not ds["baselineReplaysExact"] or not ds["donorAndTargetIdsDisjoint"]:
        raise ValueError("Unverified donor baseline")
    source = unique(os["candidates"], lambda x: x["faint"])
    catalog = unique(cs["observations"], lambda x: (x["faint"], x["visit"]))
    widths = unique(ds["stamps"], lambda x: (x["faint"], x["visit"]))
    visit_order = list(os["fits"])
    nominal_by_id = unique([dict(fit, faint=pair["faint"], visit=visit)
                            for visit, fits in os["fits"].items()
                            for pair, fit in zip(os["candidates"], fits, strict=True)],
                           lambda x: (x["faint"], x["visit"]))
    comparable = {key for key, row in catalog.items() if row["status"] == "COMPARED"}
    if set(widths) != comparable or len(widths) != 287 or len(catalog) != 290 or len(source) != 29:
        raise ValueError("Comparable visit cohort changed")
    groups = sorted({tuple(row["visits"]) for row in ds["repeatability"]})
    if len(groups) != 5 or {visit for block in groups for visit in block} != set(visit_order):
        raise ValueError("Visit blocks changed")
    repeats = ds["repeatability"]
    if len(repeats) != 142 or any(set(row["deltas"]) != {"nominal", "global", "local"} for row in repeats):
        raise ValueError("Repeatability support differs")

    rows = []
    for key in sorted(comparable):
        faint, visit = key
        old, stamp, original = catalog[key], widths[key], nominal_by_id[key]
        pair = source[faint]
        if old["bright"] != pair["bright"] or old["separation"] != pair["separation"] or old["separation"] != stamp["separation"]:
            raise ValueError("Pair identity differs")
        ref = pair["magnitudes"][0]
        shift = cs["zeroPoints"][visit]
        nominal = stamp["models"]["nominal"]
        if shift["status"] != "VERIFIED_CONTROL_OFFSET" or original["status"] != "OK":
            raise ValueError("Unexpected catalog or original state")
        intercept = shift["offset"]
        if (nominal["faintMagnitude"] != original["faintJointMag"]
                or nominal["faintMagnitude"] + intercept - ref != old["adjustedFaintJoint"]
                or nominal["faintMagnitude"] - ref != old["rawFaintJoint"]):
            raise ValueError("Nominal PS1 residual did not reproduce")
        models = {}
        for role in ("global", "local"):
            fit = stamp["models"][role]
            if fit["status"] != "OK" or fit["faintMagnitude"] is None or nominal["rms"] <= 0:
                raise ValueError("Common fit support differs")
            models[role] = dict(residual=fit["faintMagnitude"] + intercept - ref, rmsRatio=fit["rms"] / nominal["rms"],
                                width=fit["width"])
        rows.append(dict(faint=faint, bright=old["bright"], visit=visit, separationArcsec=old["separation"],
                         nominalResidual=old["adjustedFaintJoint"], models=models))

    strata = []
    for i, (low, high) in enumerate(plan["strataArcsec"]):
        cases = [row for row in rows if low <= row["separationArcsec"] < high
                 or (i == len(plan["strataArcsec"])-1 and row["separationArcsec"] == high)]
        ids = {row["faint"] for row in cases}
        measures = [row for row in repeats if row["faint"] in ids]
        arms = {}
        for name in ("global", "local"):
            nominal = aggregate(cases, measures, name, 0, set())
            shifts = {str(x): aggregate(cases, measures, name, x, set())["catalog"] for x in plan["zeroOffsetPerturbationsMag"]}
            omissions = []
            for block in groups:
                sensitivity = aggregate(cases, measures, name, 0, set(block))
                omissions.append(dict(omitted=block, catalog=sensitivity["catalog"], repeatability=sensitivity["repeatability"],
                                      bothImproved=sensitivity["bothImproved"]))
            arms[name] = dict(nominal, commonZeroSensitivity=shifts, leaveOneBlockOut=omissions)
        strata.append(dict(separationArcsec=[low, high], pairs=len(ids), stamps=len(cases), repeatComparisons=len(measures), arms=arms))
    report = dict(schema=plan["schema"], protocolSha256=authority, commonStamps=len(rows), pairCount=len(source),
                  calibrationFixedAcrossArms=True, absoluteFluxQualified=False, nativeExecutions=0,
                  scientificClosures=0, strata=strata, observations=rows)
    with output.open("x", encoding="utf-8", newline="\n") as writer:
        json.dump(report, writer, sort_keys=True, indent=2, allow_nan=False)
        writer.write("\n")


if __name__ == "__main__":
    main(*(Path(x) for x in sys.argv[1:]))
