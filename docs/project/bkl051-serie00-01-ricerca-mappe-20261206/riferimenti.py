"""Freeze independent numeric references for historical series 00 and 01."""
from contextlib import ExitStack
from hashlib import file_digest, sha256
import json
from pathlib import Path, PurePosixPath
import runpy
import sys

import numpy as np

PINS = {
    "00": ("calibration-r6-completed-evidence-review-20261027-r1",
           "b556e5d126e41eb108043021ab4c33408888f6fd2326439f9ce0800bdd1e73f1",
           "bias-20261014-readonly-copy-r1", "6985cea31f0cf889a1b3c8a4fdd31847"),
    "01": ("calibration-flat01-completed-evidence-review-20261027-r1",
           "5aa623ad7fd8cb3ab256596c0de394d2721785c95863e17322b7364a522c7054",
           "flat-candidate-readonly-copy-r1", "e477b5047e0a56548493848555130d2e"),
}
ORACLE = "a1129a649b6d67b6a5c5000d601d4c1dceeca5b13b3d40cef7247a7771f0b316"


def main(root, directory):
    oracle_path = root / "work/BKL051-F06-ricostruzione-mappe-interi-20261206/verifica.py"
    assert sha256(oracle_path.read_bytes()).hexdigest() == ORACLE
    oracle = runpy.run_path(str(oracle_path))
    directory.mkdir()
    results = []
    for series, (name, pin, provenance, operation) in PINS.items():
        path = root / "work" / name / "MANIFEST-SHA256.json"
        entries = json.loads(oracle["check"](path.read_bytes(), pin))
        refs = [r for r in entries if f"/{provenance}/sources/" in r["path"] and r["path"].endswith(".xisf")]
        assert len(refs) == len({r["sha256"] for r in refs}) == 10
        outputs = {}
        for kind in ("mean", "variance"):
            refs_to_map = [r for r in entries if operation in r["path"]
                           and r["path"].endswith(f"/group-0-{kind}.xisf")]
            assert len(refs_to_map) == 2
            candidate = {(r["sha256"],r["byteLength"]) for r in refs_to_map}
            assert len(candidate) == 1
            native_sha, native_length = candidate.pop()
            outputs[kind] = dict(expectedNativeFileSha256=native_sha, expectedNativeFileLength=native_length)
        frames = []
        verified = []
        for ref in refs:
            rel = PurePosixPath(ref["path"]).relative_to("G:/DigitalStarGate/BKL051")
            assert ".." not in rel.parts
            raw = oracle["check"](root.joinpath(*rel.parts).read_bytes(), ref["sha256"])
            assert len(raw) == ref["byteLength"]
            frame, _ = oracle["decode"](raw, "UInt16")
            frames.append(frame)
            verified.append(dict(sha256=ref["sha256"], byteLength=len(raw)))
        count = len(frames)
        denom = oracle["MAX_ADU"]
        total = oracle["PIXELS"]
        outputs_paths = {label: directory / f"{series}-{label}.f64le" for label in outputs}
        with ExitStack() as stack:
            handles = {label: stack.enter_context(path.open("xb")) for label, path in outputs_paths.items()}
            for begin in range(0, total, 262144):
                end = min(begin + 262144, total)
                data = np.stack([r[begin:end] for r in frames]).astype(np.int64)
                sums = data.sum(axis=0)
                squares = (data*data).sum(axis=0)
                variance = count*squares - sums*sums
                assert np.all(variance >= 0) and np.all(variance < 2**53)
                estimates = dict(mean=sums/(count*denom),
                                 variance=variance/(count*(count-1)*denom*denom))
                for label in outputs:
                    handles[label].write(estimates[label].astype("<f8", copy=False).tobytes())
        for label, path in outputs_paths.items():
            assert path.stat().st_size == total * 8
            with path.open("rb") as f:
                checksum = file_digest(f,"sha256").hexdigest()
            outputs[label].update(oracleRawFloat64Sha256=checksum, oracleRawFloat64ByteLength=total*8)
        results.append(dict(series=series, originalInputFiles=verified, historicalReviewManifestSha256=pin,
                            outputPins=outputs, nativeMapBytesCompared=False))
    result = dict(schema="BKL051_CAL_00_01_INTEGER_MOMENT_REFERENCE_V1", series=results,
                  totalFrames=20, mathematicalOracleValues=4*oracle["PIXELS"],
                  nativeReplay=False, scientificAcceptance=False)
    with (directory / "riferimenti.json").open("x", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(result, indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
