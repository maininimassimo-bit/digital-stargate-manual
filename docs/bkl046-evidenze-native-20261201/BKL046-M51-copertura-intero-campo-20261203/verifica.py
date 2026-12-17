import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory


PREVIOUS = "BKL046-M51-registrazione-comune-20261203"
PINS = {
    "program": "5ac6924656d1476deb3ecdbd0450dd907bf31f2aa420aae121f180cd195d8436",
    "report": "360282e23e34ab5ede2be670f43cdc595523e2394a1b496b299a4bfc250c798b",
    "phase": "01e6cd14008e54021a5982690be30ab583e35ed1eb4537dcc4ac5ccdc2fca25a",
}


def scan(np, shape, transforms, stripe):
    height, width = shape
    columns = np.arange(width, dtype=float)[None, :]
    counts = np.zeros((3, len(transforms)+1), dtype=np.int64)
    digests = [sha256() for _ in range(3)]
    for start in range(0, height, stripe):
        rows = np.arange(start, min(start+stripe, height), dtype=float)[:, None]
        support = np.zeros((3, len(rows), width), dtype=np.uint8)
        for matrix, offset in transforms:
            x = matrix[0, 0]*columns + matrix[1, 0]*rows + offset[0]
            y = matrix[0, 1]*columns + matrix[1, 1]*rows + offset[1]
            # A zero-weight neighbor outside the image is not needed at an exactly sampled coordinate.
            red = (x >= 0) & (x <= width-2) & (y >= 0) & (y <= height-2)
            blue = (x >= 1) & (x <= width-1) & (y >= 1) & (y <= height-1)
            support[0] += red
            support[1] += blue
            support[2] += red & blue
        for index, plane in enumerate(support):
            digests[index].update(plane.tobytes(order="C"))
            counts[index] += np.bincount(plane.ravel(), minlength=len(transforms)+1)
    if not (counts.sum(axis=1) == height*width).all():
        raise ValueError("Coverage histogram does not span the entire grid")
    return {
        "contributionCountHistogram": dict(zip(("red", "blue", "bothInSamePose"), counts.tolist(), strict=True)),
        "mapSha256Uint8RowMajor": dict(zip(("red", "blue", "bothInSamePose"),
                                         [item.hexdigest() for item in digests], strict=True)),
    }


def verify_scan(np):
    height, width = 8, 10
    identity = (np.eye(2), np.zeros(2))
    duplicate = scan(np, (height, width), [identity, identity], 3)["contributionCountHistogram"]
    for key, expected in (("red", 63), ("blue", 63), ("bothInSamePose", 48)):
        if duplicate[key] != [height*width-expected, 0, expected]:
            raise ValueError("Two-pose identity control failed")
    shifted = (np.eye(2), np.array([2., 0.]))
    translated = scan(np, (height, width), [identity, shifted], 4)["contributionCountHistogram"]
    if translated["bothInSamePose"] != [26, 18, 36]:
        raise ValueError("Translated two-pose support control failed")


def main():
    parser = argparse.ArgumentParser()
    for key in ("sources", "packages", "vc", "output"):
        parser.add_argument("--" + key, type=Path, required=True)
    args = parser.parse_args()
    sys.path.insert(0, str(args.packages))
    import numpy as np

    def checked(path, key):
        raw = path.read_bytes()
        if sha256(raw).hexdigest() != PINS[key]:
            raise ValueError(f"Frozen source differs: {path.name}")
        return raw

    verify_scan(np)
    previous = args.sources / PREVIOUS
    program = checked(previous / "verifica.py", "program")
    evidence = checked(previous / "riscontro.json", "report")
    phase = json.loads(checked(args.sources / "BKL046-CFA-Whirlpool-EOS6D-v1/riscontro.json", "phase"))
    exposures = phase["exposures"]
    shape = exposures[0]["visibleShapeYX"]
    if len(exposures) != 3 or any(n % 2 for n in shape):
        raise ValueError("Unexpected capture dimensions")
    if any(entry["visiblePhase"] != "RGGB" or entry["visibleShapeYX"] != shape for entry in exposures):
        raise ValueError("Unexpected per-frame Bayer layout")

    shared = {"__name__": "frozen_shared_registration"}
    exec(compile(program, str(previous / "verifica.py"), "exec"), shared)
    fit = shared["fit_transform"]
    fitted = {"similarity": [], "affine": []}

    def retain(np, reference, observed, kind):
        matrix, offset = fit(np, reference, observed, kind)
        if len(reference) == 29:
            fitted[kind].append((matrix, offset))
        return matrix, offset

    shared["fit_transform"] = retain
    with TemporaryDirectory(prefix="bkl046-m51-coverage-") as directory:
        output = Path(directory) / "shared.json"
        saved = sys.argv
        try:
            sys.argv = ["verifica.py", "--sources", str(args.sources), "--packages", str(args.packages),
                        "--vc", str(args.vc), "--output", str(output)]
            shared["main"]()
        finally:
            sys.argv = saved
        if output.read_bytes() != evidence:
            raise ValueError("Shared registration did not replay byte for byte")
    results = {}
    for kind, matrices in fitted.items():
        if len(matrices) != 2:
            raise ValueError("Expected two observed frame mappings")
        transforms = [(np.eye(2), np.zeros(2)), *matrices]
        cover = scan(np, shape, transforms, 64)
        if cover != scan(np, shape, transforms, 217):
            raise ValueError("Independent stripe sizes give different coverage maps")
        results[kind] = {
            "frameMatricesAndOffsets": [[matrix.tolist(), offset.tolist()] for matrix, offset in transforms],
            **cover,
        }
    data = {
        "schema": "BKL046_M51_FULL_FRAME_BILINEAR_GEOMETRIC_SUPPORT_V1",
        "pins": PINS,
        "shapeYX": shape,
        "referenceGrid": "first visible RAW frame in stored orientation",
        "minRequiredSamples": "every positive-weight bilinear contributor in each requested parity",
        "geometryOnly": True,
        "stripeSizes": [64, 217],
        "results": results,
        "nativeExecutions": 0,
        "scientificClosures": 0,
    }
    with args.output.open("x", encoding="utf-8", newline="\n") as out:
        json.dump(data, out, indent=2, allow_nan=False)
        out.write("\n")


if __name__ == "__main__":
    main()
