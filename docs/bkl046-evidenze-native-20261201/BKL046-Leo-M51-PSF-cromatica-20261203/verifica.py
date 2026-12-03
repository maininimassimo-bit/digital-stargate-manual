import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys


ROOT = "BKL046-Leo-M51-raggio-apertura-20261203"
PROGRAM_PIN = "d564688706884d94939b354ff168e433a40cc102fb37d7b6ae4ffb1ba4b41cb5"
REPORT_PIN = "f1cab9eeb3fc1a9ea841ffc8e9a2791ff223b5dc810c30f91647a20f6f5bd65a"


def moment(np, values, xx, yy, core, annulus):
    sky = values[annulus]
    median = np.median(sky)
    sigma = max(1., float(1.4826*np.median(abs(sky-median))))
    signal = values[core]-median
    flux = signal.sum()
    if flux < 20*sigma*np.sqrt(core.sum()):
        return None
    xy = np.column_stack((xx[core], yy[core]))
    mean = np.sum(signal[:, None]*xy, axis=0)/flux
    centered = xy-mean
    covariance = centered.T @ (signal[:, None]*centered) / flux
    eigenvalues = np.linalg.eigvalsh(covariance)
    if eigenvalues[0] <= 0 or np.linalg.norm(mean) > 2:
        return None
    return {
        "centroidXY": mean.tolist(),
        "radialRmsPx": float(np.sqrt(eigenvalues.sum())),
        "axisRatio": float(np.sqrt(eigenvalues[0]/eigenvalues[1])),
    }


def measure(np, interpolate, image, center, limits):
    x, y = center
    offsets = np.arange(-13., 14.)
    if min(x, y, image.shape[1]-1-x, image.shape[0]-1-y) < 15:
        return None
    yy, xx = np.meshgrid(offsets, offsets, indexing="ij")
    radius = np.hypot(xx, yy)
    core, ring = radius <= 6, (radius >= 9) & (radius <= 13)
    by_band = {}
    for parity, index, label in ((0, 0, "red"), (1, 2, "blue")):
        values, contributors = interpolate(np, image[parity::2, parity::2], y+offsets, x+offsets, parity, parity)
        if (contributors[core | ring] >= limits[index]).any():
            return None
        metric = moment(np, values, xx, yy, core, ring)
        if metric is None:
            return None
        by_band[label] = metric
    return by_band


def controls(np):
    y, x = np.indices((27, 27)) - 13
    rad = np.hypot(x, y)
    small, large = (moment(np, 100 + 500*np.exp(-rad**2/(2*sigma**2)), x, y,
                           rad <= 6, (rad >= 9) & (rad <= 13)) for sigma in (1., 1.8))
    np.testing.assert_allclose(small["centroidXY"], [0., 0.], atol=1e-14)
    np.testing.assert_allclose(large["axisRatio"], 1., atol=1e-14)
    if not 1.6 < large["radialRmsPx"]/small["radialRmsPx"] < 1.9:
        raise ValueError("Synthetic chromatic-width control failed")
    if moment(np, np.ones_like(rad)*100, x, y, rad <= 6, (rad >= 9) & (rad <= 13)) is not None:
        raise ValueError("Blank aperture yielded a PSF")


def summarize(np, frames, stars, seed):
    indices = np.random.default_rng(seed).integers(len(stars), size=(4096, len(stars)))
    output = []
    for frame in frames:
        red, blue = (np.array([frame[key][channel]["radialRmsPx"] for key in stars]) for channel in ("red", "blue"))
        shift = np.array([np.array(frame[key]["blue"]["centroidXY"])-frame[key]["red"]["centroidXY"] for key in stars])
        delta = blue-red
        medians = np.median(delta[indices], axis=1)
        output.append({
            "medianRedBlueRadialRmsPx": [float(np.median(v)) for v in (red, blue)],
            "medianBlueMinusRedRadialRmsPx": float(np.median(delta)),
            "bootstrapP05P95MedianWidthDifferencePx": np.quantile(medians, [.05, .95]).tolist(),
            "p90ChromaticCentroidSeparationPx": float(np.quantile(np.linalg.norm(shift, axis=1), .9)),
            "medianSignedCentroidShiftXY": np.median(shift, axis=0).tolist(),
        })
    return output


def main():
    parser = argparse.ArgumentParser()
    for name in ("sources", "packages", "vc", "output"):
        parser.add_argument("--" + name, type=Path, required=True)
    args = parser.parse_args()
    sys.path.insert(0, str(args.packages))
    import numpy as np

    controls(np)
    root = args.sources / ROOT
    code = (root / "verifica.py").read_bytes()
    report_bytes = (root / "riscontro.json").read_bytes()
    if sha256(code).hexdigest() != PROGRAM_PIN or sha256(report_bytes).hexdigest() != REPORT_PIN:
        raise ValueError("Frozen aperture transfer differs")
    aperture = {"__name__": "frozen_aperture_transfer"}
    exec(compile(code, str(root / "verifica.py"), "exec"), aperture)
    files = {}
    for key, (location, pin) in aperture["FILES"].items():
        files[key] = (args.sources / location).read_bytes()
        if sha256(files[key]).hexdigest() != pin:
            raise ValueError(f"Frozen source differs: {location}")

    results = {}
    configure = aperture["instruments"]
    for field in ("m51", "leo"):
        retained = []

        def extra(scope, apertures):
            configure(scope, apertures)
            original = scope["measure"]
            control = scope["verify_interpolation"]
            doing_control = False

            def instrumental_control(np):
                nonlocal doing_control
                doing_control = True
                try:
                    control(np)
                finally:
                    doing_control = False

            def measure_and_capture(np, image, xy, limits, radius, ring):
                measured = original(np, image, xy, limits, radius, ring)
                if not doing_control:
                    psf = measure(np, scope["interpolate"], image, xy, limits) if measured["status"] == "MEASURED" else None
                    retained.append((measured, psf))
                return measured

            scope["measure"] = measure_and_capture
            scope["verify_interpolation"] = instrumental_control

        aperture["instruments"] = extra
        photometry = aperture["replay"](args, files, field)
        entries = iter(retained)
        frames = []
        for frame in photometry:
            kept = {}
            for key, contour in frame.items():
                baseline, moments = next(entries)
                if baseline != contour["6"]:
                    raise ValueError("Replayed PSF order differs")
                if moments is not None:
                    kept[key] = moments
            frames.append(kept)
        if next(entries, None) is not None:
            raise ValueError("Unexpected extra PSF measurements")
        common = sorted(set.intersection(*(set(frame) for frame in frames)), key=int)
        if len(common) < 15:
            raise ValueError("Insufficient common usable PSFs")
        results[field] = {
            "usableStarsEachPose": [len(frame) for frame in frames],
            "commonStars": len(common),
            "statsByPose": summarize(np, frames, common, 46063),
            "momentsBySource": [{key: frame[key] for key in common} for frame in frames],
        }

    report = {
        "schema": "BKL046_M51_LEO_CHROMATIC_PSF_MOMENTS_V1",
        "apertureProgramSha256": PROGRAM_PIN,
        "apertureReportSha256": REPORT_PIN,
        "radiusPx": 6,
        "backgroundAnnulusNativePx": [9, 13],
        "momentSignal": "signed sky-subtracted bilinear samples in a fixed aperture",
        "empiricalPsfIncludesInterpolation": True,
        "controlsPassed": ["blankApertureRejected", "symmetricSyntheticCentroidAndWidthRatio"],
        "fields": results,
        "nativeExecutions": 0,
        "scientificClosures": 0,
    }
    with args.output.open("x", encoding="utf-8", newline="\n") as out:
        json.dump(report, out, indent=2, allow_nan=False)
        out.write("\n")


if __name__ == "__main__":
    main()
