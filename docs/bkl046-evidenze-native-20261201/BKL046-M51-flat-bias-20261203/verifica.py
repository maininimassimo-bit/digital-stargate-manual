import argparse
import ast
from hashlib import sha256
from io import BytesIO
from itertools import combinations
import json
import os
from pathlib import Path
import struct
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile
from zlib import crc32


PINS = {
    "acquisition": "19c617a96c12f065bad512b04c8a7c3da2a1d07d6c9c24403735cbce10a1e4cc",
    "exif": "b8d75d6cad057ebe33539f52df3a408184706f9a5d45ec55c491133df87d3ee2",
    "wheel": "fb91f8fb21b56037ecc3c062ce2de4d97fdc7d4ecb1d2738280461d74c593562",
}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def read(path, digest):
    raw = path.read_bytes()
    require(sha256(raw).hexdigest() == digest, f"Source differs: {path.name}")
    return raw


def estimate(np, compared, baseline, phase, limit):
    x_phase, y_phase = phase
    frames = [a[y_phase::2, x_phase::2] for a in (*compared, *baseline)]
    gains, temporal, levels = [], [], []
    for y in range(100, frames[0].shape[0]-196, 128):
        for x in range(100, frames[0].shape[1]-196, 128):
            flat_a, flat_b, bias_a, bias_b = [a[y:y+96, x:x+96].astype(float) for a in frames]
            accepted = (flat_a < limit) & (flat_b < limit) & (bias_a < limit) & (bias_b < limit)
            if accepted.mean() < .995:
                continue
            zero = np.median((bias_a+bias_b)[accepted]/2)
            a, b = flat_a[accepted]-zero, flat_b[accepted]-zero
            signal = np.median(a)
            level_b = np.median(b)
            if min(signal, level_b) < 100:
                continue
            scale = signal / level_b

            def sigma(v):
                return 1.4826*np.median(abs(v-np.median(v)))

            baseline_variance = sigma((bias_a-bias_b)[accepted])**2 / 2
            photon_variance = sigma(a-scale*b)**2 - (1+scale**2)*baseline_variance
            if photon_variance <= 0:
                continue
            gains.append(float(signal*(1+scale)/photon_variance))
            temporal.append(float(np.sqrt(baseline_variance)))
            levels.append([float(signal), float(level_b)])
    require(len(gains) >= 20, "Insufficient tiles with a positive conditional noise estimate")
    return {
        "tiles": len(gains),
        "conditionalGainElectronsPerDnP10P50P90": np.quantile(gains, [.1, .5, .9]).tolist(),
        "medianShortExposureDifferenceSigmaDn": float(np.median(temporal)),
        "medianBiasSubtractedFlatDn": np.median(levels, axis=0).tolist(),
    }


def main():
    parser = argparse.ArgumentParser()
    for key in ("sources", "originals", "packages", "vc", "output"):
        parser.add_argument("--" + key, type=Path, required=True)
    args = parser.parse_args()
    sys.path.insert(0, str(args.packages))
    import numpy as np

    receipt = json.loads(read(args.originals / "acquisizione.json", PINS["acquisition"]))
    source = read(args.sources / "BKL046-CFA-IC1805-v1/audit_raw.py", PINS["exif"])
    exif = [node for node in ast.parse(source).body if isinstance(node, ast.FunctionDef) and node.name == "exif"]
    require(len(exif) == 1, "Missing frozen EXIF parser")
    loader = {"require": require, "struct": struct}
    exec(compile(ast.Module(body=exif, type_ignores=[]), "frozen_exif", "exec"), loader)
    wheel = read(args.sources / "BKL046-M51-fotometria-RAW-20261203/rawpy-0.25.1-cp312-cp312-win_amd64.whl", PINS["wheel"])
    images, info = {}, {}
    with TemporaryDirectory(prefix="bkl046-m51-flats-", ignore_cleanup_errors=True) as directory:
        with ZipFile(BytesIO(wheel)) as archive:
            archive.extractall(directory)
        sys.path.insert(0, directory)
        with os.add_dll_directory(str(Path(directory)/"rawpy")), os.add_dll_directory(str(args.vc)):
            import rawpy
            require(rawpy.__version__ == "0.25.1" and rawpy.libraw_version == (0, 21, 4), "Unexpected decoder")
            for sample in receipt["samples"]:
                name = sample["name"]
                raw = read(args.originals / name, sample["sha256"])
                require(len(raw) == sample["bytes"] and f"{crc32(raw):08x}" == sample["crc32"], "ZIP member differs")
                metadata = loader["exif"](raw)
                require(metadata["iso"] == 800 and metadata["model"] == "Canon EOS 6D", "Incompatible camera")
                with rawpy.imread(BytesIO(raw)) as image:
                    require(image.raw_image_visible.shape == (3670, 5496), "Unexpected frame shape")
                    np.testing.assert_array_equal(image.raw_colors_visible[:2, :2], [[0, 1], [3, 2]])
                    require(image.camera_white_level_per_channel == [12507]*4, "Unexpected metadata limits")
                    images[name] = image.raw_image_visible.copy()
                info[name] = metadata
    bias = [images[key] for key in images if key.startswith("bias")]
    flats = [key for key in images if key.startswith("flat")]
    result = {
        "schema": "BKL046_M51_FLAT_PAIR_CONDITIONAL_GAIN_V1",
        "inputPins": PINS,
        "metadata": info,
        "pairs": {
            f"{first}/{second}": {channel: estimate(np, [images[first], images[second]], bias, phase, 12507)
                                  for channel, phase in (("red", (0, 0)), ("blue", (1, 1)))}
            for first, second in combinations(flats, 2)
        },
        "shortExposureIsTrueZeroExposureBias": False,
        "nativeExecutions": 0,
        "scientificClosures": 0,
    }
    with args.output.open("x", encoding="utf-8", newline="\n") as out:
        json.dump(result, out, indent=2, allow_nan=False)
        out.write("\n")


if __name__ == "__main__":
    main()
