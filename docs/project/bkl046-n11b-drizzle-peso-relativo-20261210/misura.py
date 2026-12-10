"""Vary relative exposure weights in the frozen N11B ACS Drizzle experiment."""

from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parent
PLAN = "5b9dbecafdd5352a561ded07e1e26acb9d25408a096334e9f0aac6898a1bb896"
DRIVER = "5425ef222d8c5ecbdab94f1ac2cb9a0ff7319c0998e61798e956a41bea0bbd48"
BASELINE = "dba633e9d6b6438975d5051fafbe60b7f800dfeaceb3d7943deff3d2568d08de"
FACTORS = (.5, .75, 1, 4 / 3, 2)


def pinned(path, expected):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != expected:
        raise ValueError(f"Frozen input differs: {path.name}")
    return raw


def evaluate(np, common, modes, selected, normalization, coadd, profile, scale, pixfrac, align, phase):
    results = {}
    for mode, originals in modes.items():
        visits = []
        for frames, original in zip(selected.values(), originals, strict=True):
            curve = []
            if len(frames) != 2:
                raise ValueError("Frozen visits must have two exposures")
            for factor in FACTORS:
                weighted = []
                for index, frame in enumerate(frames):
                    sigma = frame["rateSigma"]
                    usable = (frame["weights"] > 0) & np.isfinite(sigma) & (sigma > 0)
                    weight = np.zeros_like(sigma, dtype="float32")
                    weight[usable] = 1 if mode == "equalOnErrSupport" else (normalization / sigma[usable]) ** 2
                    if index == 0:
                        weight *= factor
                    weighted.append(dict(frame, weights=weight))
                image, weight, context = coadd(weighted, scale, pixfrac, align, phase)
                base_image, base_weight, base_context = original
                if (not np.array_equal(context, base_context) or
                        not np.array_equal((weight > 0) & np.isfinite(image),
                                           (base_weight > 0) & np.isfinite(base_image))):
                    raise ValueError("Positive weighting unexpectedly changed output support")
                if factor == 1 and not (np.array_equal(image, base_image, equal_nan=True) and
                                        np.array_equal(weight, base_weight, equal_nan=True)):
                    raise ValueError("Unit weighting failed exact image reproduction")
                measurement, refusal = profile(image, np.where(common, weight, 0), scale, phase)
                curve.append({"factor": factor, "reason": refusal,
                              "concentration": None if refusal else float(measurement[1])})
            visits.append(curve)
        grid = []
        for first, second in product(*visits):
            a, b = first["concentration"], second["concentration"]
            grid.append({"weightFactors": [first["factor"], second["factor"]],
                         "deltaPp": None if a is None or b is None else 100 * (b - a)})
        results[mode] = {"visits": visits, "grid": grid}
    return results


def summarize(rows, mode, independently):
    changes, ranges, losing_cases = [], [], []
    trials = 0
    for row in rows:
        grid = row["modes"][mode]["grid"]
        baseline, = [item["deltaPp"] for item in grid if item["weightFactors"] == [1, 1]]
        if baseline is None:
            continue
        matching = [item for item in grid if independently or item["weightFactors"][0] == item["weightFactors"][1]]
        trials += len(matching)
        valid = [item["deltaPp"] for item in matching if item["deltaPp"] is not None]
        if not valid:
            raise ValueError("Unit pair lost from qualified grid")
        losing = sum((delta > 0) != (baseline > 0) for delta in valid)
        if losing:
            losing_cases.append(row["key"])
        ranges.extend(valid)
        changes.extend(delta - baseline for delta in valid)
    return {"qualifiedConfigurations": sum(
                item["deltaPp"] is not None for row in rows for item in row["modes"][mode]["grid"]
                if item["weightFactors"] == [1, 1]),
            "qualifiedPerturbations": len(changes), "refusalsOnQualifiedConfigurations": trials - len(changes),
            "contrastRangePp": [min(ranges), max(ranges)],
            "changeFromNominalRangePp": [min(changes), max(changes)],
            "configurationsWithSignChange": losing_cases}


def main():
    base, runtime, engine, archive, output = map(Path, sys.argv[1:])
    pinned(ROOT / "PROTOCOLLO.md", PLAN)
    source = base / "BKL046-N11B-Drizzle-Pesi-ERR-20261207"
    code = pinned(source / "verifica.py", DRIVER).decode()
    baseline = json.loads(pinned(source / "riscontro.json", BASELINE))
    target = '        for policy in ("oneOrMorePerVisit","bothPerVisit"):'
    if code.count(target) != 1:
        raise ValueError("Frozen weight audit interface differs")
    insertion = ("        extra(np, source, band, selected, scale, pixfrac, alignment, phase,"
                 " coadd, profile, normalization, modes)\n")
    rows = []

    def extra(np, source_id, band, selected, scale, pixfrac, alignment, phase, coadd, profile, normal, modes):
        joint = np.logical_and.reduce([(ctx >= 3) & (wt > 0) & np.isfinite(image)
                                       for visits in modes.values() for image, wt, ctx in visits])
        values = evaluate(np, joint, modes, selected, normal, coadd, profile, scale, pixfrac, alignment, phase)
        rows.append({"key": [source_id, band, scale, pixfrac, alignment, phase], "modes": values})

    api = {"__name__": "pinned_weight_experiment", "__file__": str(source / "verifica.py"), "extra": extra}
    exec(compile(code.replace(target, insertion + target), str(source / "verifica.py"), "exec"), api)
    reproduced = api["main"](base, runtime, engine, archive, source / "protocollo.json")
    if reproduced != baseline or len(rows) != 96:
        raise ValueError("Frozen ERR experiment did not reproduce")
    mode_names = ("equalOnErrSupport", "inverseVariance")
    key_names = ("source", "filter", "scaleArcsec", "pixfrac", "alignment", "outputPhase")
    reference = {tuple(row[name] for name in key_names): row for row in baseline["results"]
                 if row["policy"] == "bothPerVisit"}
    for row in rows:
        original = reference[tuple(row["key"])]
        for mode in mode_names:
            unit, = [item["deltaPp"] for item in row["modes"][mode]["grid"] if item["weightFactors"] == [1, 1]]
            if unit != original["modes"][mode]["deltaPercentagePoints"]:
                raise ValueError("Nominal concentration contrast changed")
    report = {"schema": "BKL046_N11B_DRIZZLE_RELATIVE_EXPOSURE_WEIGHTS_V1",
              "protocolSha256": PLAN, "exactBaselineSha256": BASELINE,
              "rows": rows, "summary": {mode: {
                  "matchedFactors": summarize(rows, mode, False),
                  "independentFactors": summarize(rows, mode, True)} for mode in mode_names},
              "nativeExecutions": 0, "scientificClosures": 0}
    with output.open("x", encoding="utf-8", newline="\n") as file:
        json.dump(report, file, indent=2, sort_keys=True, allow_nan=False)
        file.write("\n")


if __name__ == "__main__":
    main()
