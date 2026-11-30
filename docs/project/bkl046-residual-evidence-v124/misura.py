"""Score the geometry of frozen wing predictions without changing any fit."""
from collections import defaultdict
from hashlib import sha256
import json
from math import fsum, hypot, isfinite
from pathlib import Path
from statistics import median
import sys

roles = ("circular", "elliptic", "standard", "focus")


def digest(raw):
    return sha256(raw).hexdigest()


def load(path, expected):
    raw = path.read_bytes()
    assert digest(raw) == expected, path
    return json.loads(raw)


def index(rows):
    result = {row["file"]: row for row in rows}
    assert len(result) == len(rows)
    return result


def score(observed, model, old_flux):
    assert len(observed) == len(model) and all(isfinite(p) for p in observed + model)
    residual = [p - o for p, o in zip(model, observed, strict=True)]
    flux = fsum(observed)
    assert flux > 0 and abs(fsum(model) / flux - 1 - old_flux) < 1e-11
    absolute = fsum(map(abs, residual))
    assert absolute > 0
    return dict(pixelL2=hypot(*residual) / hypot(*observed),
                absIntegrated=abs(fsum(residual)) / flux,
                cancellation=1 - abs(fsum(residual)) / absolute)


def main(output, volume, plan_pin):
    plan = load(output / "protocollo.json", plan_pin)
    gd = volume / "BKL046-GD153-ePSF-ali-v1"
    grw = volume / "BKL046-GRW70-PSF-ali-v1"
    gplan, graw, ganalytic = plan["GD153"]
    rplan, rraw = plan["GRW70"]
    gd_report = load(gd / "riepilogo.json", gplan)
    grw_report = load(grw / "riepilogo.json", rplan)
    assert gd_report["detailsSha256"] == graw and grw_report["detailsSha256"] == rraw
    gd_empirical = index(load(gd / "predizioni.json", graw))
    gd_analytic = index(load(volume / "BKL046-GD153-PSF-CALSPEC-v1" / "predizioni.json", ganalytic))
    grw_details = index(load(grw / "predizioni.json", rraw))
    assert set(gd_empirical) == set(gd_analytic) == set(index(gd_report["rows"]))
    assert set(grw_details) == set(index(grw_report["rows"]))
    exposures = []
    for row in gd_report["rows"]:
        name = row["file"]
        empirical, analytic = gd_empirical[name], gd_analytic[name]
        observed = empirical["measuredWingElectrons"]
        assert observed == analytic["observedWingElectrons"] and len(observed) == row["heldoutPixels"]
        assert empirical["exposureSeconds"] == analytic["exposureSeconds"]
        values = {}
        for role in roles[:2]:
            values[role] = score(observed, analytic[role]["predictedWingElectrons"], row["matchedAnalyticWing"][role])
        for role in roles[2:]:
            values[role] = score(observed, empirical[role]["wingElectrons"], row[role]["relativeWingFluxError"])
        exposures.append(dict(target="GD153", chip=1, file=name, visit=row["visit"], band=row["band"],
                              pixels=len(observed), metrics=values))
    for row in grw_report["rows"]:
        name = row["file"]
        detail = grw_details[name]
        observed = detail["observedWing"]
        assert len(observed) == row["wingPixels"]
        values = {role: score(observed, detail["predictions"][role]["wing"], row[role]["relativeWing"])
                  for role in roles}
        exposures.append(dict(target="GRW70", chip=row["chip"], file=name, visit=row["visit"], band=row["band"],
                              pixels=len(observed), metrics=values))
    assert len(exposures) == 44 and sum(row["pixels"] for row in exposures) == 11604
    groups = defaultdict(list)
    for row in exposures:
        groups[row["target"], row["chip"], row["band"], row["visit"]].append(row)
    visits = []
    endpoints = ("pixelL2", "absIntegrated", "cancellation")
    for (target, chip, band, visit), rows in sorted(groups.items()):
        values = {role: {field: median(row["metrics"][role][field] for row in rows)
                         for field in endpoints} for role in roles}
        visits.append(dict(target=target, chip=chip, band=band, visit=visit, exposures=len(rows), metrics=values))
    groups = defaultdict(list)
    for visit in visits:
        groups[visit["target"], visit["chip"], visit["band"]].append(visit)
    summary = []
    for (target, chip, band), rows in sorted(groups.items()):
        values = {role: {field: median(row["metrics"][role][field] for row in rows)
                         for field in endpoints} for role in roles}
        paired = {}
        for field in endpoints[:2]:
            delta = [row["metrics"]["standard"][field] - row["metrics"]["circular"][field] for row in rows]
            paired[field] = dict(lower=sum(x < -1e-12 for x in delta), higher=sum(x > 1e-12 for x in delta),
                                 tied=sum(abs(x) <= 1e-12 for x in delta), medianDifference=median(delta))
        summary.append(dict(target=target, chip=chip, band=band, visits=len(rows), medians=values,
                            standardVersusCircular=paired))
    assert len(summary) == 9
    data = dict(schema=plan["schema"], protocolSha256=plan_pin, exposures=exposures, visits=visits,
                byTargetChipBand=summary, pixels=11604, nativeExecutions=0, scientificClosures=0)
    raw = (json.dumps(data, indent=2, sort_keys=True, allow_nan=False) + "\n").encode()
    path = output / "riepilogo.json"
    if path.exists():
        assert path.read_bytes() == raw
    else:
        with path.open("xb") as file:
            file.write(raw)
    print(digest(path.read_bytes()))


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:3]), sys.argv[3])
