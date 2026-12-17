"""Test the frozen differential zero on observed Orion pairs if complete support permits."""
from collections import Counter
from hashlib import sha256
import json
from math import log10
from pathlib import Path
import runpy
from statistics import median
import sys


def pinned(path, digest):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != digest:
        raise ValueError(f"Hash mismatch: {path.name}")
    return raw


def magnitude_sum(first, second):
    return -2.5 * log10(10**(-.4*first) + 10**(-.4*second))


def main(orion, pair_engine, isolated, calibration, output):
    root = Path(__file__).parent
    authority = "793a435c74887194564e64ab0619d9ef94e5cb79b31773a83fbf0b00fb7ec864"
    plan = json.loads(pinned(root / "protocollo.json", authority))
    driver = orion / "orion.py"
    pinned(driver, plan["orionSource"])
    pinned(orion / "ps1.csv", plan["orionCatalog"])
    old = sys.argv[:]
    try:
        sys.argv = [str(driver), str(orion)]
        q = runpy.run_path(str(driver))
    finally:
        sys.argv = old
    source = pair_engine / "verifica.py"
    methods = {"__file__": str(source), "__name__": "frozen_m20_pair_measure"}
    code = pinned(source, plan["m20PairSourceSha256"])
    exec(compile(code, str(source), "exec"), methods)
    policy = json.loads(pinned(pair_engine / "protocollo.json", plan["m20PairPlanSha256"]))
    policy.update(catalogSha256=plan["orionCatalog"], selectionRadiusArcsec=plan["candidateRadiusArcsec"],
                  centerDegrees=[q["position"].ra.deg, q["position"].dec.deg])
    np = q["np"]
    pairs = methods["catalog_pairs"](np, orion / "ps1.csv", policy)
    visits = sorted(q["selected_refs"])
    prior = json.loads(pinned(isolated / "riscontro.json", plan["orionIsolatedReceipt"]))
    calibrations = json.loads(pinned(calibration / "riscontro.json", plan["orionCalibrationReceipt"]))
    if calibrations["visits"] != visits or not calibrations["exactOrionNominalReplay"]:
        raise ValueError("Orion zero source differs")
    controls = {(ref, row["id"]): (row["ps1r"], row[side]["empirical"])
                for block in prior["pairs"] for row in block["measurements"]
                for ref, side in zip(block["visits"], ("first", "second"), strict=True)}
    targets = {row[role] for row in pairs for role in ("faint", "bright")}
    if {ident for _, ident in controls}.intersection(targets):
        raise ValueError("A pair component overlaps isolated calibration controls")

    fits = {}
    grid = np.arange(23) - 11
    for ref in visits:
        visit = q["visit"](ref)
        empirical = q["psf_stamp"](visit)
        image, header, iw = q["image_for"](ref, "sciimg")
        mask, _, mw = q["image_for"](ref, "mskimg")
        kernels = {}
        for width in plan["widths"]:
            if width == 1:
                kernels[width] = empirical
            else:
                axes = grid / width
                first = np.stack([np.interp(axes, grid, row, left=0, right=0) for row in empirical])
                resized = np.stack([np.interp(axes, grid, row, left=0, right=0) for row in first.T]).T
                kernels[width] = resized / resized.sum()
        for pair in pairs:
            fits[ref, pair["faint"]] = {
                w: methods["measure"](q, pair, image, mask, iw, mw, header, visit, kernel)
                for w, kernel in kernels.items()
            }

    def complete_fit(record):
        return record["status"] == "OK" and None not in (record["faintJointMag"], record["brightJointMag"])

    supported = [p for p in pairs if all(complete_fit(fit)
                 for ref in visits for fit in fits[ref, p["faint"]].values())]
    roster = []
    for i, (low, high) in enumerate(plan["strataArcsec"]):
        in_range = lambda p: low <= p["separation"] < high or (i == len(plan["strataArcsec"])-1 and p["separation"] == high)
        roster.append(dict(separationArcsec=[low, high], candidates=sum(in_range(p) for p in pairs),
                           completePairs=sum(in_range(p) for p in supported)))
    coverage = len(supported) >= plan["minimumCompletePairs"] and all(
        r["completePairs"] >= plan["minimumPairsPerStratum"] for r in roster)
    status = Counter(fit["status"] if fit["status"] != "OK" or complete_fit(fit) else "NONPOSITIVE_COMPONENT"
                     for arm in fits.values() for fit in arm.values())

    # Record descriptive endpoints even when the complete support falls below the frozen coverage floor.
    folds = []
    for fold in calibrations["folds"]:
        train = fold["trainingIds"]
        if set(train) & targets or set(train) & set(fold["heldIds"]):
            raise ValueError("Fold support overlaps")
        anchor = {ref: median(controls[ref, ident][0] - controls[ref, ident][1] for ident in train) for ref in visits}
        arms = []
        for model in fold["models"]:
            width = model["width"]
            values = []
            for pair in supported:
                contrast, common, adjusted = [], [], []
                ref_faint, ref_bright = pair["magnitudes"]
                ref_total = magnitude_sum(ref_faint, ref_bright)
                for ref in visits:
                    result = fits[ref, pair["faint"]][width]
                    faint, bright = result["faintJointMag"], result["brightJointMag"]
                    total = magnitude_sum(faint, bright) - ref_total + anchor[ref]
                    contrast.append((faint - bright) - (ref_faint - ref_bright))
                    common.append(total)
                    adjusted.append(total + model["deltaMag"][ref])
                values.append(dict(faint=pair["faint"], contrast=median(abs(x) for x in contrast),
                                   commonTotal=median(abs(x) for x in common),
                                   recalibratedTotal=median(abs(x) for x in adjusted)))
            arms.append(dict(width=width, pairRows=values))
        folds.append(dict(axis=fold["axis"], trainingSide=fold["trainingSide"], arms=arms))

    report = dict(schema=plan["schema"], protocolSha256=authority, candidatePairs=len(pairs),
                  completePairs=len(supported), visited=visits, fitStatusCounts=dict(status),
                  fullTransferSupport=coverage, calibrationControlsDisjoint=True,
                  bySeparation=roster, folds=folds,
                  catalogPairs=pairs, completePairIds=[p["faint"] for p in supported],
                  fits=[dict(visit=ref, faint=ident, widths=result) for (ref, ident), result in sorted(fits.items())],
                  nativeExecutions=0, scientificClosures=0)
    with output.open("x", encoding="utf-8", newline="\n") as writer:
        json.dump(report, writer, sort_keys=True, indent=2, allow_nan=False)
        writer.write("\n")


if __name__ == "__main__":
    main(*(Path(x) for x in sys.argv[1:]))
