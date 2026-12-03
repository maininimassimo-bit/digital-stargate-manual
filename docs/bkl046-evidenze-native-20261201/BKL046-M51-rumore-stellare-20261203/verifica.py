import argparse
from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path
import sys


INPUTS = {
    "flat": ("BKL046-M51-flat-bias-20261203/riscontro.json", "5632a49c03e67ddb470b5d3dffe0126553a07c2581c89dc886106f60517ae770"),
    "direct": ("BKL046-M51-fotometria-RAW-20261203/riscontro.json", "e912eb54b5e480d997e31d505dc701230f9d34728619f14f97f8411d291c6cfa"),
    "split": ("BKL046-M51-colore-GaiaXP-20261203/riscontro.json", "21b425374b071bb126738ceb2bf9401820431274e1660c59c1c3ce64c15aa9f1"),
}
MIN_RING_SAMPLES = 40


def load(root):
    results = {}
    for key, (name, digest) in INPUTS.items():
        raw = (root / name).read_bytes()
        if sha256(raw).hexdigest() != digest:
            raise ValueError(f"Frozen source differs: {name}")
        results[key] = json.loads(raw)
    return results


def sigma_model(np, measurements, gain, ring_samples):
    signal, ncore, snr = measurements.transpose(3, 0, 1, 2)
    if not np.isfinite(measurements).all() or (measurements <= 0).any():
        raise ValueError("Invalid measured RAW signal or background noise")
    variance_pixel = (signal / (snr*np.sqrt(ncore)))**2
    variance_ring = (np.pi/2)*variance_pixel*ncore**2/ring_samples
    variance_background = ncore*variance_pixel + variance_ring
    variance_total = variance_background+signal/gain
    mag_factor = 2.5/np.log(10.)
    return (
        mag_factor**2*np.sum(variance_background/signal**2, axis=2),
        mag_factor**2*np.sum(variance_total/signal**2, axis=2),
    )


def main():
    parser = argparse.ArgumentParser()
    for key in ("sources", "packages", "output"):
        parser.add_argument("--" + key, type=Path, required=True)
    args = parser.parse_args()
    sys.path.insert(0, str(args.packages))
    import numpy as np

    data = load(args.sources)
    stars = data["split"]["fitIds"] + data["split"]["testIds"]
    nfit = len(data["split"]["fitIds"])
    ntest = len(data["split"]["testIds"])
    frames = data["direct"]["frames"]
    if nfit != 29 or ntest != 29 or len(set(stars)) != 58 or len(frames) != 3:
        raise ValueError("Frozen cohort differs")
    channels = ("red", "blue")
    color = np.array([[frame["stars"][key]["blueMinusRedMag"] for key in stars] for frame in frames])
    measurements = np.array([
        [
            [[frame["stars"][key]["channels"][channel][field]
              for field in ("signalDN", "sampleCount", "backgroundOnlySNR")] for channel in channels]
            for key in stars
        ]
        for frame in frames
    ])
    factor = 2.5 / np.log(10.)
    np.testing.assert_allclose(color, -factor*np.log(measurements[:, :, 1, 0]/measurements[:, :, 0, 0]),
                               atol=1e-14, rtol=0)
    gains = np.array([[row[channel]["conditionalGainElectronsPerDnP10P50P90"] for channel in channels]
                      for row in data["flat"]["pairs"].values()])
    if (gains <= 0).any():
        raise ValueError("Invalid flat-pair gain")
    gain_cases = {
        "p10Bound": gains[..., 0].min(axis=0),
        "central": np.median(gains[..., 1], axis=0),
        "p90Bound": gains[..., 2].max(axis=0),
    }
    results = {}
    for label, gain in gain_cases.items():
        sky, total = sigma_model(np, measurements, gain, MIN_RING_SAMPLES)
        if (total <= sky).any():
            raise ValueError("Shot noise must increase variance")
        pairs = []
        for i, j in combinations(range(3), 2):
            change = color[j]-color[i]
            offset = np.median(change[:nfit])
            delta = change[nfit:]-offset
            sky_sigma = np.sqrt(sky[i, nfit:]+sky[j, nfit:])
            total_sigma = np.sqrt(total[i, nfit:]+total[j, nfit:])
            normalized = delta/total_sigma
            pairs.append({
                "frames": [i+1, j+1],
                "trainingZeroShiftMag": float(offset),
                "medianExpectedBackgroundAndTotalStdMag": [float(np.median(v)) for v in (sky_sigma, total_sigma)],
                "heldOutP90AbsoluteChangeMag": float(np.quantile(abs(delta), .9)),
                "heldOutP90AbsoluteNormalizedSkyAndTotal": [float(np.quantile(abs(delta/v), .9))
                                                            for v in (sky_sigma, total_sigma)],
                "heldOutMadStdNormalizedTotal": float(1.4826*np.median(abs(normalized-np.median(normalized)))),
            })
        results[label] = {"gainElectronsPerDnRedThenBlue": gain.tolist(), "pairs": pairs}
    report = {
        "schema": "BKL046_M51_DIRECT_RAW_STELLAR_NOISE_BUDGET_V1",
        "inputs": INPUTS,
        "starsTraining": nfit,
        "starsHeldOut": ntest,
        "ringSamplesUsedForConservativeMedianVariance": MIN_RING_SAMPLES,
        "relativeFrameZerosFitOnlyOnTrainingStars": True,
        "models": results,
        "nativeExecutions": 0,
        "scientificClosures": 0,
    }
    with args.output.open("x", encoding="utf-8", newline="\n") as out:
        json.dump(report, out, indent=2, allow_nan=False)
        out.write("\n")


if __name__ == "__main__":
    main()
