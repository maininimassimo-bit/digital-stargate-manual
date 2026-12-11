"""Compare Orion night pairs on the same held-out stars without refitting scales."""
from hashlib import sha256
import json
from pathlib import Path
import sys


HERE = Path(__file__).parent
RECIPES = ("unconvolved", "header", "trainingMoments")


def p90(values):
    samples = sorted(abs(value) for value in values)
    q = 0.9 * (len(samples) - 1)
    lo = int(q)
    hi = min(lo + 1, len(samples) - 1)
    return samples[lo] + (q - lo) * (samples[hi] - samples[lo])


def score(rows, fold):
    metrics = {}
    for idx, recipe in enumerate(RECIPES):
        scales = fold["statistics"][recipe]["trainFluxScale"]
        metrics[recipe] = {
            "momentArcsec2P90": p90([row["moments"][idx] for row in rows]),
            **{f"fluxRadius{radius}P90": p90([row["ratios"][idx][radius] / scales[radius] - 1
                                              for row in rows]) for radius in ("3", "7")},
        }
    return metrics


def compare(pairs, group):
    folds = []
    for pair in pairs:
        [fold] = [item for item in pair["comparison"]["folds"] if item["trainingGroup"] == group]
        rows = {row["id"]: row for row in fold["test"]}
        assert len(rows) == len(fold["test"]) == fold["commonPhotometricTest"]
        full = score(list(rows.values()), fold)
        for recipe in RECIPES:
            expected = fold["statistics"][recipe]
            assert abs(full[recipe]["momentArcsec2P90"] - expected["testMomentDifferenceArcsec2"]["p90Abs"]) < 1e-12
            for radius in ("3", "7"):
                assert abs(full[recipe][f"fluxRadius{radius}P90"] - expected["flux"][radius]["p90Abs"]) < 1e-12
        folds.append((fold, rows))
    first, second = folds
    common = sorted(first[1].keys() & second[1].keys())
    assert len(common) >= 5
    results = []
    for pair, (fold, rows) in zip(pairs, folds, strict=True):
        metrics = score([rows[star] for star in common], fold)
        empirical = metrics["trainingMoments"]
        deltas = {control: {key: value - metrics[control][key] for key, value in empirical.items()}
                  for control in ("unconvolved", "header")}
        results.append(dict(exposures=pair["referenceIds"], fullSupport=len(rows), p90=metrics,
                            deltaTrainingMinusControl=deltas))
    return dict(trainingGroup=group, sharedStars=len(common), heldOutIds=common, pairMetrics=results)


def main(source, output):
    spec_raw = (HERE / "protocollo.json").read_bytes()
    protocol = json.loads(spec_raw)
    raw = source.read_bytes()
    source_sha = sha256(raw).hexdigest()
    assert source_sha == protocol["sourceSha256"]
    source_report = json.loads(raw)
    assert source_report["schema"] == "BKL046_ZTF_UNTESTED_NIGHT_PAIRS_MEASUREMENT_V1"
    assert not source_report["usesOldReferenceSciencePixels"] and not source_report["nativePixInsightExecution"]
    [orion] = [item for item in source_report["fields"] if item["field"] == "Orion"]
    [m20] = [item for item in source_report["fields"] if item["field"] == "M20"]
    pairs = orion["pairs"]
    assert len(pairs) == 2 and all(pair["state"] == "COMPLETE" for pair in pairs)
    assert len({ref[:8] for pair in pairs for ref in pair["referenceIds"]}) == 4
    report = dict(schema="BKL046_ZTF_ORION_SHARED_HELDOUT_STARS_V1",
                  sourceSha256=source_sha, protocolSha256=sha256(spec_raw).hexdigest(),
                  baselineMetricsReproduced=True, existingPairSpecificScalesPreserved=True,
                  folds=[compare(pairs, group) for group in (0, 1)],
                  m20States=[dict(exposures=pair["referenceIds"], state=pair["state"]) for pair in m20["pairs"]],
                  nativePixInsightExecution=False, scientificClosures=0)
    with output.open("x", encoding="utf-8", newline="\n") as out:
        json.dump(report, out, sort_keys=True, indent=2, allow_nan=False)
        out.write("\n")


if __name__ == "__main__":
    main(*(Path(value) for value in sys.argv[1:]))
