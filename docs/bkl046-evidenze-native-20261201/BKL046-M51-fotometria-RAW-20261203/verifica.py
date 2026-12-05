import argparse
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys


PINS = {
    "gaiaProgram": "fc7ecc8d228b148f87d17da6e51b321b09918cb3eb00f78db3acd0a2c8ba07b7",
    "gaiaReport": "0a6f366bb95b9d83526d2a45e63408ca8b286553249a26079adaf7e6259f1aad",
    "xpReport": "9b3309c5288f3a2fd56e142e095108ddb776f674debff9b13c202ce00105fb28",
    "rawpyWheel": "fb91f8fb21b56037ecc3c062ce2de4d97fdc7d4ecb1d2738280461d74c593562",
}
APERTURE = 6
ANNULUS = (9, 13)
MIN_SNR = 10


def photometry(np, image, colors, center, peaks, limits):
    x, y = center
    r = ANNULUS[1]
    if x < r or y < r or x + r >= image.shape[1] or y + r >= image.shape[0]:
        return {"status": "EDGE"}
    separation = np.linalg.norm(peaks - center, axis=1)
    if (separation < r).sum() != 1:
        return {"status": "DETECTED_NEIGHBOR"}
    left, top = int(x) - r, int(y) - r
    box = np.s_[top:top+2*r+2, left:left+2*r+2]
    yy, xx = np.indices(image[box].shape)
    dist = np.hypot(xx + left - x, yy + top - y)
    local = image[box]
    phase = colors[box]
    core = dist <= APERTURE
    annulus = (dist >= ANNULUS[0]) & (dist <= r)
    channels = {}
    for channel, index in (("red", 0), ("blue", 2)):
        target = phase == index
        inside, outer = local[target & core], local[target & annulus]
        if inside.size < 20 or outer.size < 40:
            return {"status": "INSUFFICIENT_COVERAGE"}
        if inside.max() >= limits[index] or outer.max() >= limits[index]:
            return {"status": "DECODER_LIMIT", "channel": channel}
        background = np.median(outer)
        sigma = max(1., float(1.4826 * np.median(abs(outer - background))))
        signal = inside.sum(dtype=float) - inside.size * background
        # A background-only screen. It does not estimate photon noise or calibration errors.
        score = signal / (sigma * np.sqrt(inside.size))
        if score < MIN_SNR:
            return {"status": "LOW_BACKGROUND_SNR", "channel": channel}
        channels[channel] = {"signalDN": float(signal), "sampleCount": int(inside.size),
                             "backgroundOnlySNR": float(score)}
    color = -2.5 * np.log10(channels["blue"]["signalDN"] / channels["red"]["signalDN"])
    return {"status": "MEASURED", "blueMinusRedMag": float(color), "channels": channels}


def main():
    parser = argparse.ArgumentParser()
    for key in ("sources", "packages", "vc", "wheel", "output"):
        parser.add_argument("--" + key, type=Path, required=True)
    args = parser.parse_args()
    study = args.sources / "BKL046-M51-Gaia-riferimento-v1"
    capture = args.sources / "BKL046-CFA-Whirlpool-EOS6D-v1"
    matcher = args.sources / "BKL046-M51-associazioni-stellari-v1"

    def checked(path, key):
        data = path.read_bytes()
        if sha256(data).hexdigest() != PINS[key]:
            raise ValueError(f"Input differs: {path.name}")
        return data

    import tempfile
    from zipfile import ZipFile
    wheel = checked(args.wheel, "rawpyWheel")
    source = checked(study / "misura.py", "gaiaProgram").decode("utf-8-sig")
    predecessor = json.loads(checked(study / "riscontro.json", "gaiaReport"))
    xp = json.loads(checked(args.sources / "BKL046-M51-GaiaXP-coorte-20261203/riscontro.json", "xpReport"))
    code, marker, _ = source.partition('with args.output.open("x"')
    if not marker:
        raise ValueError("Frozen write boundary differs")

    with tempfile.TemporaryDirectory(prefix="bkl046-m51-rawpy-", ignore_cleanup_errors=True) as directory:
        with ZipFile(BytesIO(wheel)) as archive:
            archive.extractall(directory)
        saved = sys.argv
        scope = {"__name__": "frozen_gaia_reference"}
        try:
            sys.argv = ["misura.py", *map(str, (study, capture, matcher, directory, args.packages, args.vc, args.output))]
            exec(compile(code, str(study / "misura.py"), "exec"), scope)
        finally:
            sys.argv = saved
        if scope["report"] != predecessor:
            raise ValueError("Frozen Gaia astrometric report did not replay")
        np, rawpy = scope["np"], scope["rawpy"]
        common = set.intersection(*(set(ctx["test"]) for ctx in scope["contexts"]))
        if xp["eligibleSpectra"] != xp["requested"] or len(common) != xp["threeFrameCommonEligibleXP"]:
            raise ValueError("Spectral cohort differs")

        measured_frames = []
        from collections import Counter
        for sample, positions in zip(scope["receipt"]["samples"], scope["contexts"], strict=True):
            pinned_raw = scope["pinned"](scope["originals"] / sample["file"], sample["sha256"])
            with rawpy.imread(BytesIO(pinned_raw)) as frame:
                image, colors = frame.raw_image_visible, frame.raw_colors_visible
                np.testing.assert_array_equal(colors[:2, :2], [[0, 1], [3, 2]])
                peaks = 2 * (scope["stars"](image, frame.white_level) + scope["center"]) + .5
                limits = frame.camera_white_level_per_channel or [frame.white_level] * 4
                if min(limits[0], limits[2]) <= 0:
                    raise ValueError("Missing channel limits")
                results = {
                    str(source_id): photometry(np, image, colors, 2 * (positions["test"][source_id] + scope["center"]) + .5,
                                               peaks, limits)
                    for source_id in sorted(common)
                }
            measured_frames.append({"rawSha256": sample["sha256"], "decoderLimits": list(map(int, limits)),
                                    "counts": dict(sorted(Counter(row["status"] for row in results.values()).items())),
                                    "stars": results})
        # Release DLL-directory handles before removing the temporary package.
        for handle in scope["dlls"]:
            handle.close()

    stars = [str(source_id) for source_id in sorted(common)
             if all(frame["stars"][str(source_id)]["status"] == "MEASURED" for frame in measured_frames)]
    colors = np.array([[frame["stars"][source_id]["blueMinusRedMag"] for source_id in stars] for frame in measured_frames])
    if len(stars) < 10:
        raise ValueError("Too few common measurements for a repeatability statistic")
    comparisons = []
    for i, j in ((0, 1), (0, 2), (1, 2)):
        differences = colors[j] - colors[i]
        median = np.median(differences)
        comparisons.append({"frames": [i+1, j+1], "medianSignedChangeMag": float(median),
                            "p90AbsoluteChangeMag": float(np.quantile(abs(differences), .9)),
                            "p90AbsoluteCenteredChangeMag": float(np.quantile(abs(differences-median), .9))})
    result = {
        "schema": "BKL046_M51_RAW_BAYER_PHOTOMETRY_V1",
        "inputPins": PINS,
        "frozenAstrometryReplayed": True,
        "apertureNativePixels": APERTURE,
        "annulusNativePixels": list(ANNULUS),
        "minimumBackgroundOnlySNR": MIN_SNR,
        "candidateStars": len(common),
        "commonMeasuredStars": len(stars),
        "frames": measured_frames,
        "repeatability": comparisons,
        "nativeExecutions": 0,
        "scientificClosures": 0,
    }
    with args.output.open("x", encoding="utf-8", newline="\n") as out:
        json.dump(result, out, indent=2, allow_nan=False)
        out.write("\n")


if __name__ == "__main__":
    main()
