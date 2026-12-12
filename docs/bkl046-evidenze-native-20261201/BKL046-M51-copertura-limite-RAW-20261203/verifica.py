import argparse
from hashlib import sha256
from io import BytesIO
import json
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile


PINS = {
    "coverage": "445d2a6d52a25dd930c8513f359b87f2c5fb6b4f15ac004ba2d26fe591713612",
    "acquisition": "95e4253dd93eca3ab2b8565bd12fe598967cd0e7fa290011bca8438db73fde36",
    "wheel": "fb91f8fb21b56037ecc3c062ce2de4d97fdc7d4ecb1d2738280461d74c593562",
}
KEYS = ("red", "blue", "bothInSamePose")


def pinned(path, digest):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != digest:
        raise ValueError(f"Frozen source differs: {path.name}")
    return raw


def support(np, saturation, x, y, parity):
    h, w = saturation.shape
    px, py = (x-parity)/2, (y-parity)/2
    geom = (px >= 0) & (px <= w-1) & (py >= 0) & (py <= h-1)
    x0 = np.floor(np.clip(px, 0, w-1)).astype(np.int32)
    y0 = np.floor(np.clip(py, 0, h-1)).astype(np.int32)
    x1, y1 = np.minimum(x0+1, w-1), np.minimum(y0+1, h-1)
    need_x1, need_y1 = px > x0, py > y0
    blocked = (saturation[y0, x0]
               | (need_x1 & saturation[y0, x1])
               | (need_y1 & saturation[y1, x0])
               | (need_x1 & need_y1 & saturation[y1, x1]))
    return geom, geom & ~blocked


def controls(np):
    plane = np.zeros((3, 3), dtype=bool)
    plane[1, 1] = True
    x = np.array([0., .5, 1., 2., 4., 4.5])
    y = np.array([0., .5, 1., 2., 4., 4.])
    for parity in (0, 1):
        geom, valid = support(np, plane, x+parity, y+parity, parity)
        np.testing.assert_array_equal(geom, [True, True, True, True, True, False])
        np.testing.assert_array_equal(valid, [True, False, False, False, True, False])


def scan(np, shape, matrices, masks, stripe):
    h, w = shape
    joint_count = np.zeros((2, 3, 4), dtype=np.int64)
    frame_lost = np.zeros((3, 3), dtype=np.int64)
    all_lost = np.zeros((3, 4, 4), dtype=np.int64)
    x = np.arange(w, dtype=float)[None, :]
    for start in range(0, h, stripe):
        y = np.arange(start, min(start+stripe, h), dtype=float)[:, None]
        counts = np.zeros((2, 3, len(y), w), dtype=np.uint8)
        for i, ((matrix, shift), (red, blue)) in enumerate(zip(matrices, masks, strict=True)):
            u = matrix[0][0]*x + matrix[1][0]*y + shift[0]
            v = matrix[0][1]*x + matrix[1][1]*y + shift[1]
            red_geom, red_valid = support(np, red, u, v, 0)
            blue_geom, blue_valid = support(np, blue, u, v, 1)
            geom = np.array((red_geom, blue_geom, red_geom & blue_geom))
            valid = np.array((red_valid, blue_valid, red_valid & blue_valid))
            counts[0] += geom
            counts[1] += valid
            frame_lost[i] += (geom & ~valid).sum(axis=(1, 2))
        for key in range(3):
            g, a = counts[:, key]
            joint_count[0, key] += np.bincount(g.ravel(), minlength=4)
            joint_count[1, key] += np.bincount(a.ravel(), minlength=4)
            all_lost[key] += np.bincount((g*4+a).ravel(), minlength=16).reshape(4, 4)
    if np.triu(all_lost, 1).any() or not (joint_count.sum(axis=2) == h*w).all():
        raise ValueError("Invalid coverage transition")
    return {
        "geometryHistogram": dict(zip(KEYS, joint_count[0].tolist(), strict=True)),
        "acceptedHistogram": dict(zip(KEYS, joint_count[1].tolist(), strict=True)),
        "pixelsChangingContributionCount": dict(zip(KEYS, (all_lost.sum(axis=(1, 2))
                                               - np.trace(all_lost, axis1=1, axis2=2)).tolist(), strict=True)),
        "transitionRowsGeometricColumnsAccepted": dict(zip(KEYS, all_lost.tolist(), strict=True)),
        "perFrameLostRedBlueBoth": frame_lost.tolist(),
    }


def main():
    parser = argparse.ArgumentParser()
    for key in ("sources", "packages", "vc", "output"):
        parser.add_argument("--" + key, type=Path, required=True)
    args = parser.parse_args()
    sys.path.insert(0, str(args.packages))
    import numpy as np

    controls(np)
    coverage = json.loads(pinned(args.sources / "BKL046-M51-copertura-intero-campo-20261203/riscontro.json", PINS["coverage"]))
    source = args.sources / "BKL046-CFA-Whirlpool-EOS6D-v1/originali"
    acquisition = json.loads(pinned(source / "acquisizione.json", PINS["acquisition"]))
    wheel = pinned(args.sources / "BKL046-M51-fotometria-RAW-20261203/rawpy-0.25.1-cp312-cp312-win_amd64.whl", PINS["wheel"])
    shape = tuple(coverage["shapeYX"])
    masks, frames = [], []
    with TemporaryDirectory(prefix="bkl046-m51-coverage-raw-", ignore_cleanup_errors=True) as directory:
        with ZipFile(BytesIO(wheel)) as archive:
            archive.extractall(directory)
        sys.path.insert(0, directory)
        with os.add_dll_directory(str(Path(directory)/"rawpy")), os.add_dll_directory(str(args.vc)):
            import rawpy
            if rawpy.__version__ != "0.25.1" or rawpy.libraw_version != (0, 21, 4):
                raise ValueError("Unexpected decoder")
            for sample in acquisition["samples"]:
                with rawpy.imread(BytesIO(pinned(source / sample["file"], sample["sha256"]))) as image:
                    if image.raw_image_visible.shape != shape:
                        raise ValueError("Unexpected frame shape")
                    np.testing.assert_array_equal(image.raw_colors_visible[:2, :2], [[0, 1], [3, 2]])
                    limits = image.camera_white_level_per_channel or [image.white_level]*4
                    if min(limits[0], limits[2]) <= 0:
                        raise ValueError("Missing channel limits")
                    red = image.raw_image_visible[::2, ::2] >= limits[0]
                    blue = image.raw_image_visible[1::2, 1::2] >= limits[2]
                    masks.append((red, blue))
                    frames.append({"sha256": sample["sha256"], "redLimitDN": int(limits[0]), "blueLimitDN": int(limits[2]),
                                   "redSamplesAtOrAboveLimit": int(red.sum()), "blueSamplesAtOrAboveLimit": int(blue.sum())})

    results = {}
    for method, ref in coverage["results"].items():
        scanned = scan(np, shape, ref["frameMatricesAndOffsets"], masks, 48)
        if scanned["geometryHistogram"] != ref["contributionCountHistogram"]:
            raise ValueError("Full-frame geometric baseline differs")
        results[method] = scanned
    report = {
        "schema": "BKL046_M51_FULL_FRAME_BILINEAR_DECODER_LIMIT_EXCLUSION_V1",
        "inputPins": PINS,
        "shapeYX": shape,
        "sameGeometricSupportAsPredecessor": True,
        "rule": "Reject a channel contribution if any positive-weight RAW sample meets or exceeds the decoder limit",
        "frames": frames,
        "results": results,
        "nativeExecutions": 0,
        "scientificClosures": 0,
    }
    with args.output.open("x", encoding="utf-8", newline="\n") as out:
        json.dump(report, out, indent=2, allow_nan=False)
        out.write("\n")


if __name__ == "__main__":
    main()
