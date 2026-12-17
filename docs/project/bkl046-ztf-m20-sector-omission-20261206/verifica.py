"""Sensitivity to removing one spatial sector in the frozen M20 PSF comparison."""
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import sys


HERE = Path(__file__).parent


def read_pinned(path, sha):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != sha:
        raise ValueError(f"Hash mismatch: {path.name}")
    return json.loads(raw)


def percentile90(values):
    ordered = sorted(abs(value) for value in values)
    coordinate = 0.9 * (len(ordered) - 1)
    left = int(coordinate)
    right = min(left + 1, len(ordered) - 1)
    return ordered[left] + (ordered[right] - ordered[left]) * (coordinate - left)


def compare(rows, training_group, minimum):
    train = [row for row in rows if sum(row["sector"]) % 2 == training_group]
    test = [row for row in rows if sum(row["sector"]) % 2 != training_group]
    if min(len(train), len(test)) < minimum:
        return None
    scale = median(row["rawDifferenceMag"] for row in train)
    zp = percentile90([row["zeropointDifferenceMag"] for row in test])
    fitted = percentile90([row["rawDifferenceMag"] - scale for row in test])
    return dict(trainingGroup=training_group, ntrain=len(train), ntest=len(test),
                zeropointP90=zp, fittedP90=fitted, difference=fitted - zp)


def sensitivity(pair, minimum):
    rows = [r for r in pair["rows"] if r["inApertureBaseline"] and not r["inBothImageGuardedControls"]]
    sectors = sorted({tuple(row["sector"]) for row in rows})
    baseline = [compare(rows, group, minimum) for group in range(2)]
    reported = pair["summary"]["apertureOutsideGuarded"]
    assert len(rows) == reported["stars"] and len(reported["folds"]) == 2
    for actual, expected in zip(baseline, reported["folds"], strict=True):
        assert actual["ntrain"] == expected["ntrain"] and actual["ntest"] == expected["ntest"]
        assert abs(actual["zeropointP90"] - expected["zeropointOnly"]["p90Abs"]) < 1e-12
        assert abs(actual["fittedP90"] - expected["fittedScalar"]["p90Abs"]) < 1e-12
    omissions = []
    for sector in sectors:
        filtered = [row for row in rows if tuple(row["sector"]) != sector]
        omissions.append(dict(excludedSector=sector, starsRemoved=len(rows) - len(filtered),
                              folds=[compare(filtered, group, minimum) for group in range(2)]))
    summaries = []
    for group in range(2):
        changes = [r["folds"][group]["difference"] for r in omissions if r["folds"][group] is not None]
        assert changes
        summaries.append(dict(trainingGroup=group, evaluated=len(changes), insufficient=len(sectors)-len(changes),
                              minDelta=min(changes), maxDelta=max(changes),
                              signReversals=sum(delta * baseline[group]["difference"] < 0 for delta in changes)))
    return dict(exposures=pair["exposures"], stars=len(rows), sectors=len(sectors),
                baseline=baseline, summary=summaries, omissions=omissions)


def main(source, output):
    protocol_raw = (HERE / "protocollo.json").read_bytes()
    protocol = json.loads(protocol_raw)
    parent = read_pinned(source, protocol["sourceSha256"])
    assert parent["schema"] == "BKL046_M20_ZTF_PSF_CATALOG_CONTROL_V1"
    assert parent["sharedImagesWithApertureTests"] and not parent["nativePixInsightExecution"]
    results = [sensitivity(pair, protocol["minimumStarsPerFold"]) for pair in parent["pairs"]]
    report = dict(schema="BKL046_M20_ZTF_PSF_SECTOR_OMISSION_V1",
                  protocolSha256=sha256(protocol_raw).hexdigest(),
                  sourceSha256=protocol["sourceSha256"], repeatedExposures=True, nativeExecuted=False,
                  scientificClosures=0, baselineReproduced=True, pairs=results)
    with output.open("x", encoding="utf-8", newline="\n") as out:
        json.dump(report, out, sort_keys=True, indent=2, allow_nan=False)
        out.write("\n")


if __name__ == "__main__":
    main(*(Path(value) for value in sys.argv[1:]))
