"""Measure separation of additive and multiplicative maps in fixed DECam injections."""

import argparse
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import runpy

from astropy.io import fits
import numpy as np


ROOT = Path(__file__).resolve().parent
OBSERVED = ROOT.parent / "BKL046-MARS-MGC-Fondo-Osservato-20261209/misura.py"
PINS = {
    ROOT / "PROTOCOLLO.md": "5b4744b6e662a481f8e101c3a64dfef309d6f4047e6a04c9b44046bea833c438",
    OBSERVED: "52c626bad7faedc0cf6183777c122403e97cc06e11f32d370c93d913f6c819b3",
}
MANIFEST_SHA = "052d7a2a54a21192ad39914932580b22ee7863e4544b58707e3ee12a4fee548f"
LEVELS = (0.75, 1.25)


def mean_square(array):
    return float(np.mean(np.square(array, dtype=np.float64)))


def centered(array):
    return array - np.mean(array, dtype=np.float64)


def energy_metric(observed, known):
    reference = centered(known)
    measured = centered(observed)
    level = mean_square(reference)
    return {
        "relativeRms": np.sqrt(mean_square(measured-reference)/level),
        "projection": float(np.mean(measured*reference)/level),
    }


def components(contrasts):
    low, high = (contrasts[level] for level in LEVELS)
    gain = (high-low)/(LEVELS[1]-LEVELS[0])
    return low-LEVELS[0]*gain, gain


def read_pilot(archive, flat_archive):
    manifest_dir = archive if flat_archive else archive / "BKL046-MARS-DECam-ingressi-differenziali-MGC-20261203"
    pilot_dir = archive if flat_archive else archive / "BKL046-MARS-DECam-ingressi-piano-20261203"
    manifest_raw = (manifest_dir / "manifest.json").read_bytes()
    if sha256(manifest_raw).hexdigest() != MANIFEST_SHA:
        raise ValueError("Unexpected differential manifest")
    manifest = json.loads(manifest_raw)
    info = manifest["original"]
    path = pilot_dir / info["name"]
    raw = path.read_bytes()
    if len(raw) != info["bytes"] or sha256(raw).hexdigest() != info["sha256"]:
        raise ValueError("Unexpected pilot FITS")
    with fits.open(BytesIO(raw), memmap=False) as stack:
        hdu = stack[0]
        if (len(stack) != 1 or hdu.verify_checksum() != 1 or hdu.verify_datasum() != 1
                or hdu.header["BITPIX"] != -32 or hdu.data.shape != tuple(reversed(manifest["geometry"]))
                or not np.isfinite(hdu.data).all()):
            raise ValueError("Invalid pilot FITS")
        return hdu.data.astype(np.float64), info["sha256"]


def experiment(archive, flat_archive=False):
    if any(sha256(file.read_bytes()).hexdigest() != pin for file, pin in PINS.items()):
        raise ValueError("Protocol or source code drift")
    observed = runpy.run_path(str(OBSERVED))
    observed["verify_pins"](observed["PINS"])
    references = runpy.run_path(str(observed["BACKGROUND"]))
    observed["verify_pins"](references["PINS"])
    source, source_sha = read_pilot(archive, flat_archive)
    points = json.loads(observed["POINTS"].read_bytes())
    column = points["columns"].index("rawMinusScaledInstCal")
    estimators = {
        "plane": (references["polynomial"], 1), "quadratic": (references["polynomial"], 2),
        "smooth128": (references["smooth"], 128), "smooth512": (references["smooth"], 512),
    }
    results = {}
    tile = references["tiles"]
    base = {level: (level*source).astype("<f4") for level in LEVELS}
    for exposure in observed["EXPOSURES"]:
        additive, geometry = observed["template"](points["fields"]["center"], exposure, column,
                                                    source.shape, references["basis"])
        gain = source*additive/10000
        correlation = float(np.mean(centered(additive)*centered(gain)) /
                            np.sqrt(mean_square(centered(additive))*mean_square(centered(gain))))
        row = {"sameLevelSpatialCorrelation": correlation, "shape": geometry,
               "additiveRmsAdu": np.sqrt(mean_square(centered(additive))),
               "gainTermRmsAduAtUnitLevel": np.sqrt(mean_square(centered(gain)))}
        quantized = {}
        raw_joint = {}
        statistics = {}
        for level in LEVELS:
            expected = level*source
            frames = {name: image.astype("<f4") for name, image in (
                ("additive", expected+additive), ("gain", expected+level*gain),
                ("joint", expected+additive+level*gain),
            )}
            quantized[str(level)] = {"base": sha256(base[level].tobytes()).hexdigest(),
                                      **{name: sha256(value.tobytes()).hexdigest() for name, value in frames.items()}}
            raw_joint[level] = frames["joint"].astype(np.float64)-base[level]
            statistics[level] = {"base": tile(base[level]), **{name: tile(value) for name, value in frames.items()}}
        raw_a, raw_g = components(raw_joint)
        row["float32Control"] = {"additive": energy_metric(raw_a, additive), "gain": energy_metric(raw_g, gain)}
        if max(result["relativeRms"] for result in row["float32Control"].values()) > 0.0001:
            raise ValueError("Float32 injection does not recover the known components")
        row["float32InputSha256"] = quantized
        row["estimators"] = {}
        for name, (fit, parameter) in estimators.items():
            contrasts = {}
            for level, grids in statistics.items():
                model = {arm: fit(*grid, source.shape, parameter) for arm, grid in grids.items()}
                contrasts[level] = {arm: model[arm]-model["base"] for arm in ("additive", "gain", "joint")}
            model_a, model_g = components({level: parts["joint"] for level, parts in contrasts.items()})
            nonlinearity = {
                str(level): np.sqrt(mean_square(centered(parts["joint"]-parts["additive"]-parts["gain"])) /
                                    mean_square(centered(additive+level*gain)))
                for level, parts in contrasts.items()
            }
            row["estimators"][name] = {
                "additive": energy_metric(model_a, additive), "gain": energy_metric(model_g, gain),
                "relativeSuperpositionError": nonlinearity,
            }
        results[exposure] = row
    return {"schema": "BKL046_MGC_ADDITIVE_GAIN_OFFLINE_V1", "pilotSha256": source_sha,
            "protocolSha256": PINS[ROOT / "PROTOCOLLO.md"], "signalLevels": LEVELS,
            "gainFractionalRms": 0.01, "simulatedIntensitiesAndGain": True,
            "results": results, "nativeExecutions": 0, "scientificClosure": False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--flat-archive", action="store_true", help="use one directory for the manifest and pilot FITS")
    args = parser.parse_args()
    encoded = json.dumps(experiment(args.archive, args.flat_archive), indent=2, sort_keys=True, allow_nan=False)
    with args.output.open("x", encoding="utf-8", newline="\n") as stream:
        stream.write(encoded + "\n")


if __name__ == "__main__":
    main()
