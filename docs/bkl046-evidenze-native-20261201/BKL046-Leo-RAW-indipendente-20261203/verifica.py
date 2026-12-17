import argparse
import ast
from hashlib import sha256
from io import BytesIO
import json
import os
from pathlib import Path
import struct
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile
from zlib import crc32


PINS = {
    "tail": "1a218ed5b2721cca90aa0d93cc9b004c773bdedf788d9ea0b116418440af1bea",
    "exif": "b8d75d6cad057ebe33539f52df3a408184706f9a5d45ec55c491133df87d3ee2",
    "wheel": "fb91f8fb21b56037ecc3c062ce2de4d97fdc7d4ecb1d2738280461d74c593562",
    "m51": "01e6cd14008e54021a5982690be30ab583e35ed1eb4537dcc4ac5ccdc2fca25a",
}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def pinned(path, key):
    raw = path.read_bytes()
    require(sha256(raw).hexdigest() == PINS[key], f"Frozen source differs: {path.name}")
    return raw


def main():
    parser = argparse.ArgumentParser()
    for key in ("sources", "originals", "packages", "vc", "output"):
        parser.add_argument("--" + key, type=Path, required=True)
    args = parser.parse_args()
    sys.path.insert(0, str(args.packages))
    import numpy as np

    receipt_raw = (args.originals / "acquisizione.json").read_bytes()
    receipt = json.loads(receipt_raw)
    require(receipt["origin"]["TAIL_PIN"] == PINS["tail"] and len(receipt["samples"]) == 3,
            "Unexpected capture receipt")
    prior = json.loads(pinned(args.sources / "BKL046-CFA-Whirlpool-EOS6D-v1/riscontro.json", "m51"))
    prior_hashes = {entry["sha256"] for entry in prior["exposures"]}
    new_hashes = {entry["sha256"] for entry in receipt["samples"]}
    require(len(new_hashes) == 3 and not new_hashes & prior_hashes, "Reused raw capture")
    path = args.sources / "BKL046-CFA-IC1805-v1/audit_raw.py"
    exif_source = pinned(path, "exif")
    exif_functions = [node for node in ast.parse(exif_source).body
                      if isinstance(node, ast.FunctionDef) and node.name == "exif"]
    require(len(exif_functions) == 1, "Missing frozen EXIF parser")
    scope = {"require": require, "struct": struct}
    exec(compile(ast.Module(body=exif_functions, type_ignores=[]), str(path), "exec"), scope)
    wheel = pinned(args.sources / "BKL046-M51-fotometria-RAW-20261203/rawpy-0.25.1-cp312-cp312-win_amd64.whl", "wheel")
    exposures = []
    with TemporaryDirectory(prefix="bkl046-leo-origin-", ignore_cleanup_errors=True) as directory:
        with ZipFile(BytesIO(wheel)) as archive:
            archive.extractall(directory)
        sys.path.insert(0, directory)
        with os.add_dll_directory(str(Path(directory)/"rawpy")), os.add_dll_directory(str(args.vc)):
            import rawpy
            require(rawpy.__version__ == "0.25.1" and rawpy.libraw_version == (0, 21, 4), "Unexpected decoder")
            for entry in receipt["samples"]:
                raw = (args.originals / entry["file"]).read_bytes()
                require(len(raw) == entry["bytes"] and sha256(raw).hexdigest() == entry["sha256"]
                        and f"{crc32(raw):08x}" == entry["crc32"], "Capture length, hash, or CRC differs")
                metadata = scope["exif"](raw)
                require(metadata["model"] == "Canon EOS 6D" and metadata["secondsNumerator"] > 0
                        and metadata["secondsDenominator"] > 0, "Incompatible camera or exposure")
                with rawpy.imread(BytesIO(raw)) as camera:
                    shape = camera.raw_image_visible.shape
                    colors = camera.raw_colors_visible
                    phases = colors[:2, :2]
                    require(tuple(shape) == (3670, 5496), "Unexpected mosaic dimensions")
                    np.testing.assert_array_equal(phases, [[0, 1], [3, 2]])
                    require(all((colors[y::2, x::2] == phases[y, x]).all()
                                for y in range(2) for x in range(2)), "Nonperiodic Bayer pattern")
                    exposures.append({"sha256": entry["sha256"], "member": entry["member"], "capture": metadata,
                                      "visiblePhase": "RGGB", "visibleShapeYX": list(shape),
                                      "cropOriginYX": [camera.sizes.top_margin, camera.sizes.left_margin],
                                      "whiteLevelPerChannel": camera.camera_white_level_per_channel})
    result = {
        "schema": "BKL046_LEO_INDEPENDENT_RAW_PROVENANCE_V1",
        "inputPins": PINS,
        "acquisitionSha256": sha256(receipt_raw).hexdigest(),
        "availableLights": receipt["scientificLightCount"],
        "exposures": exposures,
        "distinctRawCapturesFromM51": True,
        "astrometricFieldVerified": False,
        "nativeExecutions": 0,
        "scientificClosures": 0,
    }
    with args.output.open("x", encoding="utf-8", newline="\n") as out:
        json.dump(result, out, indent=2, allow_nan=False)
        out.write("\n")


if __name__ == "__main__":
    main()
