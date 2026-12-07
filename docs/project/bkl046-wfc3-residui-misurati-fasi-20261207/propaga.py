"""Apply held-out WFC3 differential vectors to the sealed weighted phase bank."""
from contextlib import redirect_stdout
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
import runpy
import sys
from tempfile import TemporaryDirectory

MEASURE = "81de8fbefadae0cdd7402dd3d5cd4f8e511e35c70ed988fd44f6e60daffefcee"
ASTROMETRY = "4085e4bd02b4e605b053980131a8ac9be418ee4ebeaa10e4c091a79f4d24cc7e"
ASTRO_PLAN = "4730076d19f638f806bd6acccc919641a882bcea53f8ff4ad318564e6fd30b46"
WEIGHT_CODE = "379cae9b1feb69964cc5f12ea56da658251fcdd5443935633c0a5a08f026a73c"
WEIGHTS = "893d5f3722c82379f68643ab49c9eb10d1d2dd53bc3353dbeb3a3e236e6da15d"

ORIGINAL = """            raw=np.linalg.norm(to_anchor(bx)-ax,axis=1)
            corrected=np.linalg.norm(to_anchor(bx-current["offsets"][method])-(ax-anchor["offsets"][method]),axis=1)"""
INSTRUMENTED = ORIGINAL + """
            export_vectors(exposure, chip, method, to_anchor(bx)-ax,
                to_anchor(bx-current["offsets"][method])-(ax-anchor["offsets"][method]), raw, corrected)"""


def pinned(path, expected):
    value = path.read_bytes()
    if sha256(value).hexdigest() != expected:
        raise ValueError(f"Pin mismatch: {path.name}")
    return value


def astrometry(wfc, deps, work, np):
    source = pinned(wfc / "misura.py", MEASURE).decode()
    if source.count(ORIGINAL) != 1:
        raise ValueError("Unexpected instrumentation site")
    vectors = {}

    def record(exposure, chip, method, uncorrected, compensated, raw, corrected):
        for label, series, expected in (("raw", uncorrected, raw), ("translation", compensated, corrected)):
            key = exposure, chip, method, label
            if key in vectors or not np.array_equal(np.linalg.norm(series, axis=1), expected):
                raise ValueError("Unexpected astrometric residuals")
            vectors[key] = series

    context = {"__name__": "instrumented", "export_vectors": record}
    exec(compile(source.replace(ORIGINAL, INSTRUMENTED), "misura.py", "exec"), context)
    prior = pinned(wfc / "riepilogo.json", ASTROMETRY)
    with TemporaryDirectory(prefix="astrometria-", dir=work) as temporary:
        root = Path(temporary)
        (root / "protocollo.json").write_bytes(pinned(wfc / "protocollo.json", ASTRO_PLAN))
        with redirect_stdout(StringIO()):
            context["main"](root, wfc, wfc.parent, deps, ASTRO_PLAN)
        if (root / "riepilogo.json").read_bytes() != prior:
            raise ValueError("Instrumentation changed the astrometry report")
    return json.loads(prior), vectors


def experiment(wfc, phase, weights, deps, work):
    sys.path.insert(0, str(deps))
    import numpy as np
    pinned(weights / "pesi.py", WEIGHT_CODE)
    weight_ops = runpy.run_path(str(weights / "pesi.py"))
    geometry = json.loads(pinned(phase / "riscontro.json", weight_ops["PHASE_REPORT"]))
    prior_weights = json.loads(pinned(weights / "riscontro.json", WEIGHTS))
    measured, vectors = astrometry(wfc, deps, work, np)
    ratio = weight_ops["ratio"]
    reports = []
    for chip in (1, 2):
        label = f"WFC3/UVIS{chip}"
        group, = (g for g in geometry["groups"] if g["instrumentRegion"] == label)
        weighted, = (g for g in prior_weights["groups"] if g["region"] == label)
        grid = group["positions"]
        stored = weighted["points"]
        if [r["pixel"] for r in grid] != [r["pixel"] for r in stored]:
            raise ValueError("Changed support or row order")
        nominal = np.array([r["phaseOffsets"] for r in grid])
        sigma = np.array([r["sigmaRelative"] for r in stored])
        start = ratio(np, nominal, sigma)
        if not np.allclose(start, [r["weighted"] for r in stored], atol=1e-14, rtol=0):
            raise ValueError("Zero-vector control failed")
        passed = start >= .1
        cases = []
        for (frame, detector, method, correction), series in sorted(vectors.items()):
            if detector != chip:
                continue
            if frame != "iabj01yvq" or len(series) != {1: 174, 2: 148}[chip]:
                raise ValueError("Changed measured cohort")
            perturbations = np.zeros((len(series), 4, 2))
            perturbations[:, group["frames"].index(frame)] = -series
            values = ratio(np, nominal[None] + perturbations[:, None], sigma[None])
            outcomes = values >= .1
            cardinality = outcomes.sum(axis=1)
            up = (outcomes & ~passed).sum(axis=1)
            down = (~outcomes & passed).sum(axis=1)
            if not np.array_equal(cardinality - int(passed.sum()), up - down):
                raise ValueError("Inconsistent transition counts")
            norms = np.linalg.norm(series, axis=1)
            cases.append(dict(method=method, correction=correction, sourceCount=len(series),
                              vectorNormMedianPx=float(np.median(norms)),
                              vectorNormP90Px=float(np.quantile(norms, .9)),
                              aboveThresholdP10MedianP90=np.quantile(cardinality, [.1, .5, .9]).tolist(),
                              anyGain=int(np.count_nonzero(up)), anyLoss=int(np.count_nonzero(down)),
                              maximumGains=int(up.max()), maximumLosses=int(down.max())))
        if len(cases) != 6:
            raise ValueError("Incomplete measured residual cases")
        reports.append(dict(chip=chip, positions=len(grid), nominalPass=int(passed.sum()), cases=cases))
    return dict(schema="BKL046_WFC3_HELDOUT_REGISTRATION_PHASE_STRESS_V1",
                reports=reports, astrometryReplayed=True, nominalWeightsReplayed=True,
                rejectedPairs=[{k: row[k] for k in ("exposure", "chip", "state", "paired")}
                               for row in measured["comparisons"] if row["state"] != "EVALUATED"],
                astrometrySha256=ASTROMETRY, weightsSha256=WEIGHTS,
                fullFourExposureErrorsMeasured=False, independentVisit=False,
                nativeExecutions=0, scientificClosures=0)


if __name__ == "__main__":
    result = experiment(*(Path(arg) for arg in sys.argv[1:]))
    print(json.dumps(result, indent=2, sort_keys=True, allow_nan=False))
