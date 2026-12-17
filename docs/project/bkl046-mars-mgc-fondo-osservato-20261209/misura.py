"""Transfer two measured DECam residual shapes into the fixed offline MGC benchmark."""
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys
import zlib

import numpy as np
from scipy.interpolate import griddata
from scipy.ndimage import gaussian_filter, map_coordinates


ROOT = Path(__file__).resolve().parent
BACKGROUND = ROOT.parent / "BKL046-MARS-MGC-Riferimenti-Fondo-20261209/misura.py"
POINTS = ROOT.parent / "BKL046-MARS-Orion-residuo-riferimenti-20261203/punti-DECam.json"
PINS = {
    ROOT / "PROTOCOLLO.md": "0ba5d06ed84233d927b18b71ed8b8c59b4b22fc884ef4d6e37c53d729a0e1eda",
    BACKGROUND: "bcc9c4f40a0976e57035f4d6f3c1ccd687224cba8ec5f1becba8689314da5fd8",
    POINTS: "dbd8dcc230469abe08990f2e9b39d69c7e38b5f59424dcf177c08e6e884c6bad",
}
EXPOSURES = ("728257", "819787")


def verify_pins(pins):
    for path, digest in pins.items():
        if sha256(path.read_bytes()).hexdigest() != digest:
            raise ValueError(f"Fixed input differs: {path.name}")


def template(center, exposure, column, size, basis):
    x, y = (np.array(center[axis]) for axis in ("x", "y"))
    value = np.asarray(center["epochs"][exposure][column], dtype=float)
    if (len(x) != 441 or len(y) != 441 or len(value) != 441 or len(set(zip(x, y, strict=True))) != 441
            or min(x) != 0 or max(x) != 20 or min(y) != 0 or max(y) != 20):
        raise ValueError("Archived DECam point grid differs")
    valid = np.isfinite(value)
    design, _ = basis(x/10-1, y/10-1, 2)
    fit, _, rank, _ = np.linalg.lstsq(design[valid], value[valid], rcond=None)
    if rank != 6:
        raise ValueError("Observed shape fit is rank deficient")
    remainder = value[valid] - design[valid] @ fit
    coordinate = np.column_stack((x[valid], y[valid]))
    yy, xx = np.mgrid[0:21, 0:21]
    interpolated = griddata(coordinate, remainder, (xx, yy), method="linear")
    outside = ~np.isfinite(interpolated)
    interpolated[outside] = griddata(coordinate, remainder, (xx[outside], yy[outside]), method="nearest")
    filtered = gaussian_filter(interpolated, 1, mode="nearest")
    rescaled_y, rescaled_x = np.meshgrid(np.linspace(0, 20, size[0]), np.linspace(0, 20, size[1]), indexing="ij")
    raster = map_coordinates(filtered, [rescaled_y, rescaled_x], order=1, mode="nearest")
    raster -= raster.mean()
    rms = raster.std()
    if not np.isfinite(rms) or rms <= 0:
        raise ValueError("Observed shape RMS is undefined")
    return raster*(100/rms), {"observedGridValues": int(valid.sum()), "outsideSampleHull": int(outside.sum()),
                              "transferredRmsAdu": 100}


def adjustment(source, change):
    raw = (source+change).astype("<f4")
    return raw.astype(np.float64), sha256(raw.tobytes()).hexdigest()


def main(output, archive, decoder):
    verify_pins(PINS)
    estimators = runpy.run_path(str(BACKGROUND))
    verify_pins(estimators["PINS"])
    encoder_file = estimators["ENCODER"]
    sys.path.insert(0, str(encoder_file.parent))
    encode = runpy.run_path(str(encoder_file))["build"]
    tools = runpy.run_path(str(estimators["EVALUATOR"]))
    experiment = tools["build"](archive, decoder)
    source = experiment.inputs["original"]
    probes = experiment.inputs["gradientAndSources"] - experiment.inputs["gradientOnly"]
    document = json.loads(POINTS.read_bytes())
    center = document["fields"]["center"]
    column = document["columns"].index("rawMinusScaledInstCal")
    estimates = {
        "plane": (estimators["polynomial"], 1), "quadratic": (estimators["polynomial"], 2),
        "smooth128": (estimators["smooth"], 128), "smooth512": (estimators["smooth"], 512),
    }

    def serialize(plane):
        data = plane.astype("<f4").tobytes()
        return encode(experiment.header, zlib.compress(data, 1), "Float32", "little",
                      f"zlib:{len(data)}", checksum="fill")

    results = {}
    source_tile = estimators["tiles"](source)
    baseline = {label: serialize(estimate(*source_tile, experiment.dimensions, parameter))
                for label, (estimate, parameter) in estimates.items()}
    for exposure in EXPOSURES:
        change, geometry = template(center, exposure, column, experiment.dimensions, estimators["basis"])
        quantized, pin1 = adjustment(source, change)
        quantized_with_probes, pin2 = adjustment(source+change, probes)
        experiment.inputs["gradientOnly"] = quantized
        experiment.inputs["gradientAndSources"] = quantized_with_probes
        derived_tiles = {arm: estimators["tiles"](experiment.inputs[arm]) for arm in tools["ARMS"][1:]}
        metrics = {}
        for label, (estimate, parameter) in estimates.items():
            models = {arm: serialize(estimate(*grid, experiment.dimensions, parameter))
                      for arm, grid in derived_tiles.items()}
            models["original"] = baseline[label]
            measurements = experiment.evaluate(models, {arm: sha256(value).hexdigest() for arm, value in models.items()})
            metrics[label] = {key: measurements[key] for key in ("background", "sources")}
        results[exposure] = {"shape": geometry, "modelMetrics": metrics,
                             "derivedFloat32PlaneSha256": {"gradientOnly": pin1, "gradientAndSources": pin2}}
    report = {"sourcePointReportSha256": PINS[POINTS], "protocolSha256": PINS[ROOT / "PROTOCOLLO.md"],
              "results": results, "nativeExecutions": 0, "scientificClosure": False}
    with output.open("x", encoding="utf-8", newline="\n") as stream:
        stream.write(json.dumps(report, indent=2, sort_keys=True, allow_nan=False) + "\n")


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
