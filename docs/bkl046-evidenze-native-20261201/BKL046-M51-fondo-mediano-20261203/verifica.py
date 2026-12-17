import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys


ROOT = "BKL046-M51-covarianza-fondo-RAW-20261203"
PROGRAM_PIN = "1297edd6c01b25a049c4c515061fb38ee766475e9a71160aabcbc920a31b7be0"
REPORT_PIN = "7b67d3989f361cfdefbb62ff6f1a148741a7493dfb453ea8b0456183ed58817c"
SEED = 46712
SIMULATIONS = 1024


def main():
    parser = argparse.ArgumentParser()
    for key in ("sources", "packages", "vc", "output"):
        parser.add_argument("--" + key, type=Path, required=True)
    args = parser.parse_args()
    sys.path.insert(0, str(args.packages))
    import numpy as np

    previous = args.sources / ROOT
    program, report = ((previous / name).read_bytes() for name in ("verifica.py", "riscontro.json"))
    if sha256(program).hexdigest() != PROGRAM_PIN or sha256(report).hexdigest() != REPORT_PIN:
        raise ValueError("Frozen blank-aperture study differs")
    prior = json.loads(report)
    sky = {"__name__": "frozen_sky_covariance"}
    exec(compile(program, str(previous / "verifica.py"), "exec"), sky)
    geometry = json.loads(sky["pinned"](args.sources / "BKL046-M51-copertura-intero-campo-20261203/riscontro.json",
                                       sky["PINS"]["geometry"]))
    model_path = args.sources / "BKL046-M51-covarianza-apertura-20261203/verifica.py"
    model = {"__name__": "frozen_aperture_covariance"}
    exec(compile(sky["pinned"](model_path, sky["PINS"]["model"]), str(model_path), "exec"), model)
    model["controls"](np)
    transforms = [(np.array(matrix), np.array(shift))
                  for matrix, shift in geometry["results"]["similarity"]["frameMatricesAndOffsets"]]
    images = sky["load_images"](np, args.sources, args.vc, tuple(geometry["shapeYX"]))
    yy, xx = np.indices((27, 27)) - 13
    radial = np.hypot(xx, yy)
    core, ring = radial <= 6, (radial >= 9) & (radial <= 13)
    selected = core | ring
    offsets = np.column_stack((xx[selected], yy[selected]))
    core, ring = core[selected], ring[selected]
    signed_weights = np.where(core, 1., -core.sum()/ring.sum())
    ncore = int(core.sum())
    rng = np.random.default_rng(SEED)
    results = {}

    def aperture(values, use_median):
        background = np.median(values[..., ring], axis=-1) if use_median else values[..., ring].mean(axis=-1)
        return values[..., core].sum(axis=-1)-ncore*background

    for name, parity in (("red", 0), ("blue", 1)):
        planes = [np.ascontiguousarray(image[parity::2, parity::2]) for image in images]
        measured, simulated = [], []
        for index, (center, baseline) in enumerate(prior["methods"][name]["probeCentersAndFrameFluxVariances"]):
            accumulated = np.zeros(len(offsets))
            synthetic = np.zeros((SIMULATIONS, len(offsets))) if index % 8 == 0 else None
            for plane, (matrix, shift), (prior_flux, prior_var, _, sigma) in zip(planes, transforms, baseline, strict=True):
                points = (center+offsets)@matrix+shift
                ids, weights = model["interpolation"](np, points, parity, plane.shape[1])
                pixels = np.sum(weights*plane.ravel()[ids], axis=1)
                np.testing.assert_allclose(signed_weights@pixels, prior_flux, atol=1e-10, rtol=0)
                np.testing.assert_allclose(sigma**2*model["variances"](np, ids, weights, signed_weights)[0],
                                           prior_var, atol=1e-10, rtol=0)
                accumulated += pixels / 3.
                if synthetic is not None:
                    unique, reverse = np.unique(ids, return_inverse=True)
                    draws = rng.normal(0., sigma, size=(SIMULATIONS, len(unique)))
                    lookup = reverse.reshape(ids.shape)
                    for j in range(4):
                        synthetic += (draws[:, lookup[:, j]] * weights[:, j]) / 3.
            linear_sigma = np.sqrt(sum(frame[1] for frame in baseline))/3.
            measured.append([float(aperture(accumulated, operator)/linear_sigma) for operator in (False, True)])
            if synthetic is not None:
                ratio_linear = np.std(aperture(synthetic, False), ddof=1)/linear_sigma
                ratio_median = np.std(aperture(synthetic, True), ddof=1)/linear_sigma
                simulated.append([float(ratio_linear), float(ratio_median)])
        metrics = np.array(measured)
        simulations = np.array(simulated)
        empirical_std = [float(sky["mad"](np, metrics[:, j])) for j in range(2)]
        if not .90 < np.median(simulations[:, 0]) < 1.10:
            raise ValueError("Gaussian control does not reproduce analytic mean-background variance")
        results[name] = {
            "probes": len(metrics),
            "empiricalRobustStdMeanThenMedian": empirical_std,
            "empiricalP90AbsMeanThenMedian": np.quantile(abs(metrics), .9, axis=0).tolist(),
            "simulationProbes": len(simulations),
            "simulationMeanAndMedianStdOverAnalyticMeanStdP05P50P95": np.quantile(simulations, [.05, .5, .95], axis=0).tolist(),
            "empiricalProbeFluxesInAnalyticMeanStdUnits": measured,
        }
    data = {
        "schema": "BKL046_M51_MEAN_VERSUS_MEDIAN_SKY_VARIANCE_V1",
        "programSha256": PROGRAM_PIN,
        "reportSha256": REPORT_PIN,
        "empiricalInputAperturesExactlyReplayed": True,
        "simulationAssumption": "independent Gaussian RAW noise with measured per-pose local variance",
        "simulationsPerProbe": SIMULATIONS,
        "simulationSampling": "every eighth accepted probe in fixed order",
        "seed": SEED,
        "results": results,
        "nativeExecutions": 0,
        "scientificClosures": 0,
    }
    with args.output.open("x", encoding="utf-8", newline="\n") as out:
        json.dump(data, out, indent=2, allow_nan=False)
        out.write("\n")


if __name__ == "__main__":
    main()
