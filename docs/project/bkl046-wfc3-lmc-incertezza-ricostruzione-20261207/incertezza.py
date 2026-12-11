"""Quantify the LMC phase model reconstruction error on matched support."""
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys

GEOM_CODE = "b89fe9e9d1fa3be610ab43d99542adee11ce4e2047b57ffe2721258a4dd61eb6"
GEOM = "6e389a78360907595d755ff1bfa179c35a9bc5b12872d7db5be4f2fc5d3ff513"
STRESS_CODE = "c66340376298af69254ff8892942c3a5b430d3582be99250487eed054cdbE864".lower()
STRESS = "f5909c65f8c8c4f22659d6405bb7163a85a1b0b6514da676c41ca79f314eba5b"
LEVELS = (.05, .2, 1.)


def pinned(path, expected):
    value = path.read_bytes()
    if sha256(value).hexdigest() != expected:
        raise ValueError(f"Pin mismatch: {path.name}")
    return value


def design(np, phase):
    aliases = np.array([[0, 0], [1, 0], [0, 1], [1, 1]])
    return np.exp(2j * np.pi * (phase @ aliases.T))


def operator(np, phase, sigma):
    if not (np.isfinite(sigma).all() and (sigma > 0).all()):
        raise ValueError("Invalid uncertainty")
    w = design(np, phase) / sigma[..., None]
    u, s, vh = np.linalg.svd(w, full_matrices=False)
    if np.any(s[..., -1] / s[..., 0] <= 1e-12):
        raise ValueError("Rank refusal on frozen support")
    inv = (vh.conj().swapaxes(-2, -1) / s[..., None, :]) @ u.conj().swapaxes(-2, -1)
    if not np.allclose(inv @ w, np.eye(4), atol=1e-8, rtol=0):
        raise ValueError("Whitened least-squares control")
    diag = (abs(inv)**2).sum(axis=-1)
    return inv, np.stack((diag[:, 0], diag.mean(axis=1)), axis=-1)


def compare(np, full, best):
    ratio = full / best
    tolerance = 1e-10
    return dict(observations=int(ratio.size), better=int((ratio < 1-tolerance).sum()),
                tied=int((abs(ratio-1) <= tolerance).sum()), worse=int((ratio > 1+tolerance).sum()),
                ratioP10MedianP90=np.quantile(ratio, [.1, .5, .9]).tolist())


def nominal(np, geom, lmc, weight, deps):
    path = geom / "copertura.py"
    source = pinned(path, GEOM_CODE).decode()
    site = "        cases = []"
    if source.count(site) != 1:
        raise ValueError("Coverage instrumentation site")
    outcomes = []

    def record(i, phase, sigma, shared):
        p, s = phase[shared], sigma[shared]
        s /= np.median(s, axis=1)[:, None]
        all_variance = operator(np, p, s)[1]
        quartets = []
        for drop in range(5):
            keep = [k for k in range(5) if k != drop]
            quartets.append(operator(np, p[:, keep], s[:, keep])[1])
        best = np.min(quartets, axis=0)
        results = [compare(np, all_variance[:, k], best[:, k]) for k in range(2)]
        if any(result["worse"] for result in results):
            raise ValueError("Adding a measured row increased matched-model variance")
        outcomes.append(dict(plane=i+1, component0=results[0], averageComponents=results[1]))

    context = {"__name__": "instrumented", "__file__": str(path), "record": record}
    exec(compile(source.replace(site, "        record(i, phase, sigma, shared)\n" + site),
                 str(path), "exec"), context)
    prior = context["diagnose"](lmc, weight, deps)
    if prior != json.loads(pinned(geom / "copertura-con-supporto-comune.json", GEOM)):
        raise ValueError("Frozen geometry changed")
    return outcomes


def stressed(np, measure, lmc, geom, weight, deps, work, stress):
    source = pinned(stress / "propaga.py", STRESS_CODE).decode()
    site = "                all_members = (*combinations(range(5), 4), tuple(range(5)))"
    if source.count(site) != 1:
        raise ValueError("Stress instrumentation site")
    scenarios = []

    def evaluate_uncertainty(plane, reference, target, phase, sigma, vectors, a, b):
        sigma = sigma / np.median(sigma, axis=1)[:, None]
        shift = np.zeros((len(vectors), 5, 2))
        shift[:, b] = -vectors
        true = phase[None] + shift[:, None]
        configurations = [tuple(k for k in range(5) if k != drop) for drop in range(5) if drop not in (a, b)]
        results = []
        for keep in configurations + [tuple(range(5))]:
            s = sigma[:, keep]
            inv, var = operator(np, phase[:, keep], s)
            error = inv[None] @ (design(np, true[:, :, keep]) / s[None, ..., None]) - np.eye(4)
            diag = (abs(error)**2).sum(axis=-1)
            mean = np.stack((diag[..., 0], diag.mean(axis=-1)), axis=-1)
            results.append([mean + scale**2 * var[None] for scale in LEVELS])
        best = np.min(results[:-1], axis=0)
        full = np.asarray(results[-1])
        scores = {str(level): dict(component0=compare(np, full[k, ..., 0], best[k, ..., 0]),
                                  averageComponents=compare(np, full[k, ..., 1], best[k, ..., 1]))
                  for k, level in enumerate(LEVELS)}
        scenarios.append(dict(plane=plane, reference=reference, target=target, scores=scores))

    text = "                evaluate_uncertainty(i+1, reference, target, phase[mask], sigma[mask], scenario, a, b)\n"
    context = {"__name__": "instrumented", "evaluate_uncertainty": evaluate_uncertainty}
    exec(compile(source.replace(site, text + site), "propaga.py", "exec"), context)
    replayed = context["main"](measure, lmc, geom, weight, deps, work)
    if replayed != json.loads(pinned(stress / "riscontro.json", STRESS)):
        raise ValueError("Frozen astrometric stress changed")
    if len(scenarios) != 8:
        raise ValueError("Scenario roster")
    return scenarios


def main(measure, lmc, geom, weight, deps, work, stress):
    sys.path.insert(0, str(deps))
    import numpy as np
    nominal_results = nominal(np, geom, lmc, weight, deps)
    scenario_results = stressed(np, measure, lmc, geom, weight, deps, work, stress)
    return dict(schema="BKL046_LMC_LINEAR_ALIAS_RECONSTRUCTION_UNCERTAINTY_V1",
                nominal=nominal_results, measuredResidualScenarios=scenario_results,
                geometryReplayed=True, stressReplayed=True, simultaneousUncertaintyMeasured=False,
                syntheticSignalCovariance="identity", nativeExecutions=0, scientificClosures=0)


if __name__ == "__main__":
    print(json.dumps(main(*(Path(k) for k in sys.argv[1:])), indent=2, sort_keys=True, allow_nan=False))
