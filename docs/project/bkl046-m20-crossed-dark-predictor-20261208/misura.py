"""Contrast shared and crossed dark-frame predictors on the frozen M20 support."""
from hashlib import sha256
import json
from pathlib import Path
import sys

PLAN = "2edbc8a8550ec38fd8cfeab40dddb3e7afbeab4187cd985cd2124a18f0496930"


def pinned(path, expected):
    data = path.read_bytes()
    if sha256(data).hexdigest() != expected:
        raise ValueError(f"source hash: {path}")
    return data


def load(path, expected):
    scope = {"__name__": "frozen_fixture"}
    exec(compile(pinned(path, expected), str(path), "exec"), scope)
    return scope


def compare(np, fitter, x, y, bright, reference, other, minimum):
    models = ("coordinates", "coordinatesAndDarkLevel")
    contrast = bright - reference
    shared = fitter(np, x, y, reference, contrast, models, minimum)
    crossed = fitter(np, x, y, other, contrast, models, minimum)
    if shared["medianOfQuadrantAbsoluteErrorsDn"]["coordinates"] != (
            crossed["medianOfQuadrantAbsoluteErrorsDn"]["coordinates"]):
        raise ValueError("common spatial baseline")
    crossed_better = sum(
        crossed["folds"][q]["models"]["coordinatesAndDarkLevel"]["medianAbsoluteDn"] <
        shared["folds"][q]["models"]["coordinatesAndDarkLevel"]["medianAbsoluteDn"]
        for q in shared["folds"]
    )
    return dict(shared=shared, crossed=crossed, crossingImprovedQuadrants=crossed_better)


def main(root, output):
    spec = json.loads(pinned(root / "protocollo.json", PLAN))
    prev = root / "banco-precedente"
    fitter = load(prev / "misura.py", spec["previousCodeSha256"])["fit"]
    previous = json.loads(pinned(prev / "protocollo.json", spec["previousPlanSha256"]))
    base = prev / "banco"
    sector = load(base / "misura.py", previous["sectorCodeSha256"])
    config = json.loads(pinned(base / "protocollo.json", previous["sectorPlanSha256"]))
    sampler = load(base / "sampler" / "misura.py", config["samplerSha256"])
    sampling = json.loads(pinned(base / "sampler" / "protocollo.json", config["samplerConfigSha256"]))
    np = sampler["np"]
    x, y, sky = sector["grid"](sampler, sampling)
    years = {}
    for trial in config["triplets"]:
        vectors, _ = sector["visit_vectors"](base / trial["source"], trial, sampler, sky)
        common = np.isfinite(vectors).all(axis=0)
        if int(common.sum()) < sampling["minimumSamples"] or common.mean() < sampling["minimumCommonFraction"]:
            raise ValueError("triplet common support")
        early, late, bright = (vector[common].astype(float) for vector in vectors)
        kwargs = dict(np=np, fitter=fitter, x=x[common], y=y[common], bright=bright,
                      minimum=config["minimumHeldSamples"])
        years[trial["year"]] = dict(commonPoints=int(common.sum()),
            earlierReference=compare(**kwargs, reference=early, other=late),
            laterReference=compare(**kwargs, reference=late, other=early))
    with output.open("x", encoding="utf-8", newline="\n") as file:
        json.dump(dict(schema="BKL046_M20_CROSSED_DARK_PREDICTOR_RESULT_V1", protocolSha256=PLAN,
                       years=years, nativeExecutions=0, scientificClosures=0),
                  file, sort_keys=True, indent=2, allow_nan=False)
        file.write("\n")


if __name__ == "__main__":
    main(*(Path(x).resolve() for x in sys.argv[1:]))
