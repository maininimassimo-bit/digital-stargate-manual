"""Solve the LMC reconstruction noise crossover against each compatible quartet."""
from hashlib import sha256
import json
from pathlib import Path
import sys

CODE = "b5bcebd3e90cd7c8709d0c5facc2dca2badd0e0fcebeb8f06e703426a060c5b4"
PRIOR = "839a919e5c40eacc97f3ad641454e433e219860cdcf1c6046296c713fbb5b95a"
RECORD = "        best = np.min(results[:-1], axis=0)"
MODEL = "            results.append([mean + scale**2 * var[None] for scale in LEVELS])"


def read(path, expected):
    value = path.read_bytes()
    if sha256(value).hexdigest() != expected:
        raise ValueError(f"Pin mismatch: {path.name}")
    return value


def classify(np, thresholds, zero, amplitudes):
    return dict(observations=int(thresholds.size), strictlyBetterAtZero=int(zero.sum()),
                thresholdZero=int((thresholds == 0).sum()),
                p50P90P95P99=np.quantile(thresholds, [.5, .9, .95, .99]).tolist(),
                maximum=float(thresholds.max()),
                below={str(x): int((thresholds < x).sum()) for x in amplitudes})


def main(model, measure, lmc, geom, weight, deps, work, stress):
    sys.path.insert(0, str(deps))
    import numpy as np
    # Keep the original program's execution and output; capture its affine terms.
    path = model / "incertezza.py"
    source = read(path, CODE).decode()
    if source.count(MODEL) != 1 or source.count(RECORD) != 1:
        raise ValueError("Unexpected instrumentation sites")
    rows = []
    levels = (.05, .2, 1.)

    def gather(plane, reference, target, terms):
        component_error = np.stack([r[0] for r in terms])
        noise_variance = np.stack([r[1] for r in terms])
        variance_gain = noise_variance[:-1] - noise_variance[-1]
        if np.any(variance_gain <= 0):
            raise ValueError("Expected strictly positive variance gain for each tested node")
        bias_cost = component_error[-1] - component_error[:-1]
        threshold = np.sqrt(np.maximum(0, np.max(bias_cost / variance_gain[:, None], axis=0)))
        at_zero = (bias_cost < 0).all(axis=0)
        if not np.isfinite(threshold).all():
            raise ValueError("Invalid crossover")
        rows.append((plane, reference, target, threshold, at_zero))

    text = source.replace("        results = []\n        for keep", "        results = []\n        terms = []\n        for keep")
    text = text.replace(MODEL, "            terms.append((mean, var))\n" + MODEL)
    text = text.replace(RECORD, "        gather(plane, reference, target, terms)\n" + RECORD)
    context = {"__name__": "instrumented", "gather": gather}
    exec(compile(text, str(path), "exec"), context)
    prior = context["main"](measure, lmc, geom, weight, deps, work, stress)
    if prior != json.loads(read(model / "riscontro.json", PRIOR)):
        raise ValueError("Frozen MSE model changed")
    if len(rows) != len(prior["measuredResidualScenarios"]) or len(rows) != 8:
        raise ValueError("Unexpected scenario roster")
    results = []
    for row, original in zip(rows, prior["measuredResidualScenarios"], strict=True):
        plane, reference, target, thresholds, zeros = row
        if (plane, reference, target) != (original["plane"], original["reference"], original["target"]):
            raise ValueError("Unexpected scenario order")
        values = {name: classify(np, thresholds[..., i], zeros[..., i], levels)
                  for i, name in enumerate(("component0", "averageComponents"))}
        for level in levels:
            for name in values:
                if values[name]["below"][str(level)] != original["scores"][str(level)][name]["better"]:
                    raise ValueError("Observed counts differ from the analytic thresholds")
        results.append(dict(plane=plane, reference=reference, target=target, outcomes=values))
    combined = {name: classify(np, np.concatenate([r[3][..., i].ravel() for r in rows]),
                                np.concatenate([r[4][..., i].ravel() for r in rows]), levels)
                for i, name in enumerate(("component0", "averageComponents"))}
    return dict(schema="BKL046_LMC_LINEAR_ALIAS_NOISE_CROSSOVER_V1", results=results, combined=combined,
                modelReplayed=True, originalThreeLevelsReproduced=True, onePerturbedExposurePerScenario=True,
                nativeExecutions=0, scientificClosures=0)


if __name__ == "__main__":
    print(json.dumps(main(*(Path(k) for k in sys.argv[1:])), indent=2, sort_keys=True, allow_nan=False))
