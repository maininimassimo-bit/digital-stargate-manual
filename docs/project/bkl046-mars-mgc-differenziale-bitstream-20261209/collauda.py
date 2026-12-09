"""Reproduce the three-arm evaluation with the same samples in a zlib bitstream."""
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys
from tempfile import TemporaryDirectory
import zlib

import numpy as np

from valuta import ARMS, ROOT, associated_models, build


OLD_REPORT = ROOT.parent / "BKL046-MARS-DECam-valutatore-differenziale-MGC-20261203/riscontro.json"
OLD_PIN = "29d31c5024daa1da0219df1dcbe5f96d108a4dffe93885ffacffa68399c3a63c"
ENCODER = ROOT.parent / "BKL046-MARS-MGC-XISF-Zlib-20261209/collauda.py"
ENCODER_PIN = "bc78c0055d4d195e5f8c50a54c343403b49ec252779d96d554134867325fba8a"


def pinned(path, pin):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != pin:
        raise ValueError(f"Fixed fixture differs: {path.name}")
    return raw


def reject(function, expected):
    try:
        function()
    except ValueError as error:
        if str(error) == expected:
            return expected
        raise
    raise ValueError(f"Invalid case accepted: {expected}")


def statistics(result):
    return {name: result[name] for name in ("background", "sources")}


def main(output, archive, decoder):
    previous = json.loads(pinned(OLD_REPORT, OLD_PIN))
    pinned(ENCODER, ENCODER_PIN)
    sys.path.insert(0, str(ENCODER.parent))
    encode = runpy.run_path(str(ENCODER))["build"]
    experiment = build(archive, decoder)
    base = np.full(experiment.dimensions, -40.)
    gradient = experiment.inputs["gradientOnly"] - experiment.inputs["original"]
    probes = experiment.inputs["gradientAndSources"] - experiment.inputs["gradientOnly"]

    def compressed(plane, header=None):
        data = np.frombuffer(plane.astype("<f4").tobytes(), dtype=np.uint8).reshape(-1, 4)
        shuffled = data.T.tobytes()
        return encode(experiment.header if header is None else header, zlib.compress(shuffled, 1),
                      "Float32", "little", f"zlib+sh:{len(shuffled)}:4", checksum="fill")

    base_file = compressed(base)
    gradient_file = compressed(base+gradient+80.)
    leak_file = compressed(base+gradient+80.+.35*probes)
    nominal = {"original": base_file, "gradientOnly": gradient_file, "gradientAndSources": gradient_file}
    cases = {"expected": nominal, "leaked": dict(nominal, gradientAndSources=leak_file),
             "flat": dict.fromkeys(ARMS, base_file)}
    acceptance = {}
    with TemporaryDirectory() as folder:
        directory = Path(folder)
        manifest = directory / "manifest.json"
        for label, models in cases.items():
            description = {}
            for arm, payload in models.items():
                filename = f"{label}-{arm}.xisf"
                (directory / filename).write_bytes(payload)
                description[arm] = {"file": filename, "sha256": sha256(payload).hexdigest()}
            manifest.write_text(json.dumps(description), encoding="utf-8")
            measured = experiment.evaluate(*associated_models(manifest, directory))
            if statistics(measured) != statistics(previous["results"][label]):
                raise ValueError(f"Compression changed the metrics: {label}")
            acceptance[label] = {"statistics": statistics(measured), "originalCompressedPinsVerified": True}
        description["original"]["file"] = "../gradient.xisf"
        manifest.write_text(json.dumps(description), encoding="utf-8")
        denied_path = reject(lambda: associated_models(manifest, directory), "MGC_MODEL_MANIFEST_ENTRY")

    mismatched = {name: sha256(value).hexdigest() for name, value in nominal.items()}
    mismatched["gradientOnly"] = "0"*64
    denied_pin = reject(lambda: experiment.evaluate(nominal, mismatched), "DIFFERENTIAL_MODEL_PIN:gradientOnly")
    header = experiment.header.copy()
    header["CRPIX1"] += 1
    shifted = dict(nominal, gradientOnly=compressed(base+gradient+80., header))
    denied_wcs = reject(lambda: experiment.evaluate(shifted, {name: sha256(value).hexdigest()
                                                             for name, value in shifted.items()}),
                        "DIFFERENTIAL_MODEL_WCS_DRIFT")
    result = {"accepted": acceptance, "rejected": [denied_path, denied_pin, denied_wcs],
              "previousUncompressedReportSha256": OLD_PIN, "modelProvenance": "synthetic zlib-shuffled XISF",
              "nativeExecutions": 0, "scientificClosure": False}
    with output.open("x", encoding="utf-8", newline="\n") as stream:
        stream.write(json.dumps(result, indent=2, sort_keys=True, allow_nan=False) + "\n")


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
