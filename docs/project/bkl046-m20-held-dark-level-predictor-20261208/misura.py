"""Fit additive spatial and dark-level predictors on held M20 quadrants."""
from hashlib import sha256
import json
from pathlib import Path
import sys

PLAN = "bd01c801db659ca49da24199c333c0c88ea2b3f1115a078b3165dd30d4884d1e"


def pinned(path, expected):
    data = path.read_bytes()
    if sha256(data).hexdigest() != expected:
        raise ValueError(f"source hash: {path}")
    return data


def fit(np, x, y, baseline, contrast, models, minimum):
    regions = {
        "NE": (x >= 0) & (y >= 0), "NW": (x < 0) & (y >= 0),
        "SE": (x >= 0) & (y < 0), "SW": (x < 0) & (y < 0),
    }
    results = {}
    for quadrant, test in regions.items():
        train = ~test
        if test.sum() < minimum:
            raise ValueError(f"held quadrant support: {quadrant}")
        scale = np.std(baseline[train])
        if scale <= 0:
            raise ValueError("constant dark reference")
        dark = (baseline - baseline[train].mean()) / scale
        constant = np.ones(len(x))
        choices = {
            "constant": (constant,),
            "coordinates": (constant, x / 100, y / 100),
            "darkLevel": (constant, dark),
            "coordinatesAndDarkLevel": (constant, x / 100, y / 100, dark),
        }
        fold = {}
        for name in models:
            cols = choices[name]
            matrix = np.column_stack(cols)
            coefficients, _, rank, _ = np.linalg.lstsq(matrix[train], contrast[train], rcond=None)
            if rank != len(cols):
                raise ValueError(f"rank deficient: {name}")
            residual = contrast[test] - matrix[test] @ coefficients
            fold[name] = dict(medianAbsoluteDn=float(np.median(abs(residual))),
                              medianSignedDn=float(np.median(residual)),
                              darkCoefficient=float(coefficients[-1]/scale) if name in
                              ("darkLevel", "coordinatesAndDarkLevel") else None)
        results[quadrant] = dict(heldPoints=int(test.sum()), models=fold)
    score = {}
    for name in models:
        score[name] = float(np.median([row["models"][name]["medianAbsoluteDn"] for row in results.values()]))
    comparison = sum(
        row["models"]["coordinatesAndDarkLevel"]["medianAbsoluteDn"] <
        row["models"]["coordinates"]["medianAbsoluteDn"] for row in results.values()
    )
    return dict(folds=results, medianOfQuadrantAbsoluteErrorsDn=score, addedDarkLevelImprovedQuadrants=comparison)


def main(root, output):
    spec = json.loads(pinned(root / "protocollo.json", PLAN))
    base = root / "banco"
    sector = {"__name__": "frozen_sector_bank"}
    source = base / "misura.py"
    exec(compile(pinned(source, spec["sectorCodeSha256"]), str(source), "exec"), sector)
    protocol = json.loads(pinned(base / "protocollo.json", spec["sectorPlanSha256"]))
    fn = base / "sampler" / "misura.py"
    sampler = {"__name__": "frozen_visit_sampler"}
    exec(compile(pinned(fn, protocol["samplerSha256"]), str(fn), "exec"), sampler)
    config = json.loads(pinned(base / "sampler" / "protocollo.json", protocol["samplerConfigSha256"]))
    np = sampler["np"]
    x, y, sky = sector["grid"](sampler, config)
    years = {}
    for condition in protocol["triplets"]:
        vectors, weight = sector["visit_vectors"](base / condition["source"], condition, sampler, sky)
        common = np.isfinite(vectors).all(axis=0)
        if int(common.sum()) < config["minimumSamples"] or common.mean() < config["minimumCommonFraction"]:
            raise ValueError("triplet common support")
        d0, d1, bright = (vector[common].astype(float) for vector in vectors)
        average = (1-weight)*d0 + weight*d1
        measures = {
            "brightMinusDark": (average, bright - average),
            "laterMinusEarlierDark": (d0, d1 - d0),
        }
        results = {name: fit(np, x[common], y[common], baseline, contrast, spec["models"],
                            protocol["minimumHeldSamples"]) for name, (baseline, contrast) in measures.items()}
        years[condition["year"]] = dict(commonPoints=int(common.sum()), metrics=results)
    report = dict(schema="BKL046_M20_DARK_LEVEL_PREDICTOR_RESULT_V1", protocolSha256=PLAN,
                  years=years, nativeExecutions=0, scientificClosures=0)
    with output.open("x", encoding="utf-8", newline="\n") as file:
        json.dump(report, file, sort_keys=True, indent=2, allow_nan=False)
        file.write("\n")


if __name__ == "__main__":
    main(*(Path(x).resolve() for x in sys.argv[1:]))
