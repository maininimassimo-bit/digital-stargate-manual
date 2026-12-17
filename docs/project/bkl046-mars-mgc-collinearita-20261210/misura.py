"""Quantify the conditioning of the DECam two-level background diagnostic."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import runpy

import numpy as np


ROOT = Path(__file__).resolve().parent
INJECTION = ROOT.parent / "BKL046-MARS-MGC-Additivo-Moltiplicativo-20261210/misura.py"
PROTOCOL_SHA = "bbe18b10f6208ff62394f09fd3d95d546eb64a08eb4197c496b7fd944d7dc1a3"
PAIRS = ((0.99, 1.01), (0.90, 1.10), (0.75, 1.25))
PEDESTALS = (0, 10000, 50000)


def pin(path, expected):
    if sha256(path.read_bytes()).hexdigest() != expected:
        raise ValueError(f"Fixed input differs: {path.name}")


def rms(values):
    return float(np.std(values, dtype=np.float64))


def correlation(left, right):
    a, b = left-left.mean(), right-right.mean()
    return float(np.clip(np.mean(a*b)/(rms(a)*rms(b)), -1, 1))


def condition(corr, levels):
    score = abs(corr)*sum(levels)/np.sqrt(len(levels)*sum(level*level for level in levels))
    if score >= 1-1e-14:
        return {"rank": 1, "conditionNumber": None}
    return {"rank": 2, "conditionNumber": float(np.sqrt((1+score)/(1-score)))}


def estimate(low_frame, high_frame, levels):
    low, high = levels
    recovered_gain = (high_frame-low_frame)/(high-low)
    return low_frame-low*recovered_gain, recovered_gain


def analyze(additive, gain, error):
    rho = correlation(additive, gain)
    comparisons = {}
    for levels in PAIRS:
        low, high = levels
        low_frame, high_frame = additive+low*gain, additive+high*gain
        exact_add, exact_gain = estimate(low_frame, high_frame, levels)
        if rms(exact_add-additive) > 1e-8 or rms(exact_gain-gain) > 1e-8:
            raise ValueError("Noiseless paired estimate differs")
        est_add, est_gain = estimate(low_frame-error, high_frame+error, levels)
        add_error, gain_error = rms(est_add-additive), rms(est_gain-gain)
        expected_gain_error = 2*rms(error)/(high-low)
        if not (abs(gain_error-expected_gain_error)<1e-8 and
                abs(add_error-(low+high)*expected_gain_error/2)<1e-8):
            raise ValueError("Observed error amplification differs from paired contrast")
        comparisons[f"{low:.2f}/{high:.2f}"] = {
            **condition(rho, levels),
            "additiveRmsErrorAdu": add_error,
            "gainTermRmsErrorAdu": gain_error,
            "additiveRelativeRmsError": add_error/rms(additive),
            "gainTermRelativeRmsError": gain_error/rms(gain),
        }
    return {"spatialCorrelation": rho, "singleLevel": condition(rho, [1]),
            "gainTermRmsAdu": rms(gain), "pairResults": comparisons}


def measure(archive, flat_archive):
    pin(ROOT/"PROTOCOLLO.md", PROTOCOL_SHA)
    pin(INJECTION, "7477428987f8a78f1bcf4b8f3d8bb85225eac0230c5895d6607dc9aa980b3988")
    previous = runpy.run_path(str(INJECTION))
    observed_path = previous["OBSERVED"]
    pin(observed_path, previous["PINS"][observed_path])
    observed = runpy.run_path(str(observed_path))
    for file, digest in observed["PINS"].items():
        pin(file, digest)
    references = runpy.run_path(str(observed["BACKGROUND"]))
    source, source_sha = previous["read_pilot"](archive, flat_archive)
    points = json.loads(observed["POINTS"].read_bytes())
    column = points["columns"].index("rawMinusScaledInstCal")
    (first, second) = observed["EXPOSURES"]
    shapes = {exposure: observed["template"](points["fields"]["center"], exposure, column, source.shape,
                                             references["basis"])[0] for exposure in (first, second)}
    data = {}
    for exposure, alternative in ((first, second), (second, first)):
        shape = shapes[exposure]
        error = shapes[alternative]/rms(shapes[alternative])
        samples = {
            str(pedestal): analyze(shape, shape*(source+pedestal)/10000, error)
            for pedestal in PEDESTALS
        }
        uniform = analyze(shape, shape, error)
        if uniform["singleLevel"]["rank"] != 1 or any(row["rank"] != 2 for row in uniform["pairResults"].values()):
            raise ValueError("Exact collinearity control failed")
        data[exposure] = {"pedestalAdu": samples, "uniform10000Adu": uniform}
    return {"schema": "BKL046_MGC_ADDITIVE_GAIN_CONDITIONING_V1", "pilotSha256": source_sha,
            "protocolSha256": PROTOCOL_SHA, "differentialErrorPerArmRmsAdu": 1,
            "simulatedPedestalsAndError": True, "exposures": data, "nativeExecutions": 0, "scientificClosure": False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--flat-archive", action="store_true")
    args = parser.parse_args()
    encoded = json.dumps(measure(args.archive, args.flat_archive), indent=2, sort_keys=True, allow_nan=False)
    with args.output.open("x", encoding="utf-8", newline="\n") as stream:
        stream.write(encoded+"\n")


if __name__ == "__main__":
    main()
