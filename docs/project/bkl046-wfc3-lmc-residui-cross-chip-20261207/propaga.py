"""Replay the accepted LMC residuals on the frozen cross-chip phase support."""
from contextlib import redirect_stdout
from hashlib import sha256
from io import StringIO
from itertools import combinations
import json
from pathlib import Path
import runpy
import sys
from tempfile import TemporaryDirectory

MEASURE = "3894c05e1199f0143f74cdbf3f85ac998984f73824b02ac3bc8dcb37253b6f04"
PLAN = "f866ff43c0f5bad6a16b572e70abccca9c828466f0ecc17732798222ad89fe10"
ASTRO_REPORT = "8b2ab9b1b51becabb3d3ee4b76eece34bd619ce58feb19a4c4b75466a2701ffd"
COVERAGE_CODE = "b89fe9e9d1fa3be610ab43d99542adee11ce4e2047b57ffe2721258a4dd61eb6"
COVERAGE = "6e389a78360907595d755ff1bfa179c35a9bc5b12872d7db5be4f2fc5d3ff513"
SITE = '                result["measures"][method]=dict(raw=stats(raw),translation=stats(corrected))'
INSERT = """                if method == "symmetric" and guard["outcome"] == "PASS":
                    collect(reference, exposure, source_chip, chip, native_a, a_wcs,
                            [fields[p["visitOrder"][0],base]["wcs"] for base in (1,2)],
                            to_anchor(bx-current["offsets"][method])-(ax-anchor["offsets"][method])-proper_motion,
                            corrected)
"""


def pinned(path, expected):
    value = path.read_bytes()
    if sha256(value).hexdigest() != expected:
        raise ValueError(f"Pin mismatch: {path.name}")
    return value


def astrometry(np, measure, lmc, deps, work):
    source = pinned(measure / "misura.py", MEASURE).decode()
    if source.count(SITE) != 1:
        raise ValueError("Astrometry instrumentation site")
    vectors = {}

    def record(reference, target, source_chip, target_chip, origin, parent_wcs, base_wcs, delta, norms):
        key = reference, target, source_chip, target_chip
        if key in vectors or not np.array_equal(np.linalg.norm(delta, axis=1), norms):
            raise ValueError("Astrometry vector mismatch")
        start = parent_wcs.pixel_to_world_values(*origin.T)
        finish = parent_wcs.pixel_to_world_values(*(origin+delta).T)
        vectors[key] = [np.column_stack(w.world_to_pixel_values(*finish)) -
                        np.column_stack(w.world_to_pixel_values(*start)) for w in base_wcs]

    context = {"__name__": "instrumented", "collect": record}
    exec(compile(source.replace(SITE, INSERT + SITE), "misura.py", "exec"), context)
    prior = pinned(measure / "riepilogo.json", ASTRO_REPORT)
    with TemporaryDirectory(prefix="astrometria-", dir=work) as temporary:
        replica = Path(temporary)
        (replica / "protocollo.json").write_bytes(pinned(measure / "protocollo.json", PLAN))
        for name in ("gaia-covarianza.csv", "query.adql"):
            (replica / name).write_bytes((measure / name).read_bytes())
        with redirect_stdout(StringIO()):
            context["main"](replica, lmc, lmc.parent, deps, PLAN)
        if (replica / "riepilogo.json").read_bytes() != prior:
            raise ValueError("Astrometry replay changed")
    if len(vectors) != 4 or sum(len(v[0]) for v in vectors.values()) != 129:
        raise ValueError("Altered admitted astrometry")
    return vectors


def endpoints(np, ratio, phase, sigma, vectors, target_index):
    nominal = ratio(np, phase, sigma) >= .1
    shift = np.zeros((len(vectors), phase.shape[1], 2))
    shift[:, target_index] = -vectors
    outcome = ratio(np, phase[None] + shift[:, None], sigma[None]) >= .1
    counts = outcome.sum(axis=1)
    up = (outcome & ~nominal).sum(axis=1)
    down = (~outcome & nominal).sum(axis=1)
    if not np.array_equal(counts-nominal.sum(), up-down):
        raise ValueError("Threshold transitions")
    return dict(nominalPass=int(nominal.sum()), p10MedianP90=np.quantile(counts, [.1, .5, .9]).tolist(),
                scenariosWithLoss=int((down>0).sum()), scenariosWithGain=int((up>0).sum()),
                changes=bool(np.any(up) or np.any(down)))


def phase_experiment(np, geom, lmc, weights, deps, vectors):
    path = geom / "copertura.py"
    source = pinned(path, COVERAGE_CODE).decode()
    site = "        cases = []"
    if source.count(site) != 1:
        raise ValueError("Coverage instrumentation site")
    collected = []

    def record(i, ids, eligible, chosen, phase, sigma, shared, ratio):
        for (reference, target, chip_a, chip_b), v in sorted(vectors.items()):
            scenario = v[i]
            if not np.isfinite(scenario).all():
                raise ValueError("Nonfinite cross-chip transport")
            a, b = ids.index(reference), ids.index(target)
            mask = shared & eligible[:, a] & eligible[:, b] & (chosen[:, a]+1 == chip_a) & (chosen[:, b]+1 == chip_b)
            point_count = int(mask.sum())
            cases = []
            if point_count:
                all_members = (*combinations(range(5), 4), tuple(range(5)))
                for members in all_members:
                    if a in members and b in members:
                        value = endpoints(np, ratio, phase[mask][:, members], sigma[mask][:, members],
                                          scenario, members.index(b))
                        cases.append(dict(frames=[ids[k] for k in members], **value))
            collected.append(dict(referencePlane=i+1, reference=reference, target=target,
                                  referenceDetector=chip_a, targetDetector=chip_b,
                                  points=point_count, heldOut=len(scenario), cases=cases))

    extra = "        record(i, ids, eligible, chosen, phase, sigma, shared, ratio)\n"
    context = {"__name__": "instrumented", "__file__": str(path), "record": record}
    exec(compile(source.replace(site, extra + site), str(path), "exec"), context)
    replayed = context["diagnose"](lmc, weights, deps)
    if replayed != json.loads(pinned(geom / "copertura-con-supporto-comune.json", COVERAGE)):
        raise ValueError("Cross-chip geometry replay changed")
    cohorts = replayed["results"]
    quartet = [sum(r["cases"][k]["sharedSupport"]["weightedPass"] for r in cohorts) for k in range(5)]
    separate = sum(max(c["sharedSupport"]["weightedPass"] for c in r["cases"][:5]) for r in cohorts)
    if quartet != [64, 69, 68, 67, 70] or separate != 73:
        raise ValueError("Comparative quartet counts")
    return collected, quartet, separate


def main(measure, lmc, geom, weights, deps, work):
    sys.path.insert(0, str(deps))
    import numpy as np
    vectors = astrometry(np, measure, lmc, deps, work)
    cases, quartet, separate = phase_experiment(np, geom, lmc, weights, deps, vectors)
    return dict(schema="BKL046_LMC_HELDOUT_CROSS_CHIP_PHASE_STRESS_V1", cases=cases,
                weightedPassSameQuartet=quartet, weightedPassSeparateQuartetPerChip=separate,
                previousAstrometryReplayed=True, previousGeometryReplayed=True,
                jointTranslationMeasured=False, nativeExecutions=0, scientificClosures=0)


if __name__ == "__main__":
    print(json.dumps(main(*(Path(k) for k in sys.argv[1:])), indent=2, sort_keys=True, allow_nan=False))
