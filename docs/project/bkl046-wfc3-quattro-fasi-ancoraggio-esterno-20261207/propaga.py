"""Propagate measured cross-visit astrometry while preserving shared-source errors."""
from contextlib import redirect_stdout
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
import runpy
import sys
from tempfile import TemporaryDirectory

MEASURE = "b100e23f8200d69a136fd00f07967f9e8da42cbfde2c315799c2242148137466"
PLAN = "74a4a0d6a6542b74502035bcaa13f9d256f0cce8eb1e0a18a53dcc5b9cb314cf"
REPORT = "ed83f6bb989ef98c0aa595840c469821cb7dc016e5d73d7048aaa321357845f9"
PHASE = "be5af700ff21291cbdf34af38f3e13c86488c69f4d130357689cf7c6eed07380"
WEIGHTS = "893d5f3722c82379f68643ab49c9eb10d1d2dd53bc3353dbeb3a3e236e6da15d"
WEIGHT_CODE = "379cae9b1feb69964cc5f12ea56da658251fcdd5443935633c0a5a08f026a73c"

ORIGINAL = '                result["measures"][method]=dict(raw=stats(raw),translation=stats(corrected))'
INSTRUMENTED = """                if source_chip == chip:
                    collect(exposure, chip, method, selected, native_a, a_wcs,
                            fields[p["targets"][0],chip]["wcs"], to_anchor(bx)-ax-proper_motion,
                            to_anchor(bx-current["offsets"][method])-(ax-anchor["offsets"][method])-proper_motion,
                            raw, corrected)
""" + ORIGINAL


def read_pin(path, expected):
    value = path.read_bytes()
    if sha256(value).hexdigest() != expected:
        raise ValueError(f"Pin mismatch: {path.name}")
    return value


def replay(root, deps, work, np):
    source = read_pin(root / "misura.py", MEASURE).decode()
    if source.count(ORIGINAL) != 1:
        raise ValueError("Unexpected instrumentation site")
    vectors = {}

    def record(exposure, chip, method, ids, origin, anchor, base, raw, corrected, n_raw, n_corrected):
        def project(pixels):
            return np.column_stack(base.world_to_pixel_values(*anchor.pixel_to_world_values(*pixels.T)))

        start = project(origin)
        for key, series, norms in (("raw", raw, n_raw), ("translation", corrected, n_corrected)):
            row = (chip, method, key, exposure)
            if row in vectors or not np.array_equal(np.linalg.norm(series, axis=1), norms):
                raise ValueError("Unexpected residuals")
            values = project(origin + series) - start
            if not np.isfinite(values).all():
                raise ValueError("Nonfinite residual transport")
            vectors[row] = dict(zip(ids, values, strict=True))

    context = {"__name__": "instrumented", "collect": record}
    exec(compile(source.replace(ORIGINAL, INSTRUMENTED), "misura.py", "exec"), context)
    prior = read_pin(root / "riepilogo.json", REPORT)
    with TemporaryDirectory(prefix="astrometria-", dir=work) as temporary:
        replica = Path(temporary)
        (replica / "protocollo.json").write_bytes(read_pin(root / "protocollo.json", PLAN))
        for name in ("gaia-covarianza.csv", "query.adql"):
            (replica / name).write_bytes((root / name).read_bytes())
        with redirect_stdout(StringIO()):
            context["main"](replica, root, root.parent, deps, PLAN)
        if (replica / "riepilogo.json").read_bytes() != prior:
            raise ValueError("Instrumentation changed the astrometry report")
    return json.loads(prior), vectors


def experiment(root, phase_folder, weights_folder, deps, work):
    sys.path.insert(0, str(deps))
    import numpy as np
    read_pin(weights_folder / "pesi.py", WEIGHT_CODE)
    ratio = runpy.run_path(str(weights_folder / "pesi.py"))["ratio"]
    phases = json.loads(read_pin(phase_folder / "riscontro.json", PHASE))
    weights = json.loads(read_pin(weights_folder / "riscontro.json", WEIGHTS))
    prior, vectors = replay(root, deps, work, np)
    results = []
    for chip in (1, 2):
        label = f"WFC3/UVIS{chip}"
        group, = (r for r in phases["groups"] if r["instrumentRegion"] == label)
        weighted, = (r for r in weights["groups"] if r["region"] == label)
        ids = group["frames"]
        accepted = [r["exposure"] for r in prior["comparisons"]
                    if r["chip"] == r["anchorChip"] == chip and r["state"] == "EVALUATED"]
        absent = [r for r in ids if r not in accepted]
        if accepted[:2] != ids[:2]:
            raise ValueError("First two exposures did not qualify")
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
        for method in ("peak3", "fixed5", "fixed7"):
            for correction in ("raw", "translation"):
                by_frame = {frame: vectors[chip, method, correction, frame] for frame in accepted}
                intersection = set.intersection(*(set(v) for v in by_frame.values()))
                ensemble = accepted if len(intersection) >= 20 else accepted[:2]
                common = sorted(set.intersection(*(set(by_frame[f]) for f in ensemble)))
                if len(common) < 20:
                    raise ValueError("Insufficient joint support for the first pair")
                perturbation = np.zeros((len(common), len(ids), 2))
                initial = np.array([by_frame[ids[0]][s] for s in common])
                for frame in ensemble[1:]:
                    perturbation[:, ids.index(frame)] = initial - np.array([by_frame[frame][s] for s in common])
                outcomes = ratio(np, nominal[None] + perturbation[:, None], sigma[None]) >= .1
                totals = outcomes.sum(axis=1)
                gained = (outcomes & ~passed).sum(axis=1)
                lost = (~outcomes & passed).sum(axis=1)
                if not np.array_equal(totals - passed.sum(), gained - lost):
                    raise ValueError("Transition arithmetic")
                cases.append(dict(method=method, correction=correction, allAcceptedCommon=len(intersection),
                    used=ensemble, withoutMeasuredPerturbation=[f for f in ids if f not in ensemble],
                    heldOut=len(common), anyGain=int(np.count_nonzero(gained)), anyLoss=int(np.count_nonzero(lost)),
                    countP10MedianP90=np.quantile(totals, [.1, .5, .9]).tolist()))
        results.append(dict(chip=chip, positions=len(grid), nominalPass=int(passed.sum()),
                            astrometryAdmitted=accepted, astrometryRefused=absent, cases=cases))
    return dict(schema="BKL046_WFC3_CROSS_VISIT_REFERENCE_PHASE_STRESS_V1", results=results,
                crossVisitReference=True, independentDitherBank=False, sameField=True,
                replayedAstrometrySha256=REPORT, weightedGeometrySha256=WEIGHTS,
                nativeExecutions=0, scientificClosures=0)


if __name__ == "__main__":
    print(json.dumps(experiment(*(Path(arg) for arg in sys.argv[1:])), indent=2, sort_keys=True, allow_nan=False))
