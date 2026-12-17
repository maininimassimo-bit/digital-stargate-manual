"""Independent integer-moment readback of the archived native BLU06 maps."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import struct
import sys
import xml.etree.ElementTree as ET
from zipfile import ZipFile

import numpy as np

MANIFEST = "5a24cb791f79a2086c02a918cec70b1b786a309947cf473f39334a232da02579"
ARCHIVE = "ef668a6098d119d648fd2e86bc9905a737c5fbfa16ada0c201f0c2f8d09fddd5"
SEQUENCE = ("CAL-062", "CAL-063", "CAL-064", "CAL-060", "CAL-061")
OPERATION = "970436b16065937e8d471588c21835c2"
MAPS = {
    "mean": "78dc0804e4776312604cdf4e4ca4ee785dcbc572e9aece97ecd8937ba79bc4da",
    "variance": "753922c1ae0df8a8d4018b7e94a113099ff2e962e8d8403cf347a5ed0d3b8f55",
}
PIXELS = 2752 * 2160
MAX_ADU = 65535
NS = "{http://www.pixinsight.com/xisf}"


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def check(raw, sha):
    if digest(raw) != sha:
        raise ValueError(f"Different source pin: {sha}")
    return raw


def decode(raw, sample_format):
    sig, size, version = struct.unpack_from("<8sII", raw)
    assert sig == b"XISF0100" and version == 0
    assert 0 < size < len(raw)-16
    header = ET.fromstring(raw[16:16+size])
    image, = header.findall(NS + "Image")
    a = image.attrib
    assert a["geometry"] == "2752:2160:1" and a["sampleFormat"] == sample_format
    assert a.get("byteOrder", "little") == "little"
    assert "compression" not in a and a.get("pixelStorage", "Planar") == "Planar"
    tag, offset, length = a["location"].split(":")
    offset, length = int(offset), int(length)
    dtype = np.dtype("<u2" if sample_format == "UInt16" else "<f8")
    assert tag == "attachment" and offset >= 16 + size and length == PIXELS*dtype.itemsize
    assert offset + length <= len(raw)
    return np.frombuffer(raw, dtype=dtype, count=PIXELS, offset=offset), (offset,length)


def read_maps(root):
    path = root / "archives/bkl051-flat06-native-20261115-r1.zip"
    result = {}
    with path.open("rb") as f:
        assert hashlib.file_digest(f, "sha256").hexdigest() == ARCHIVE
        f.seek(0)
        with ZipFile(f) as archive:
            for label, pin in MAPS.items():
                item = f"group-0-{label}.xisf"
                paths = [
                    f"native-bundle/run/native-work/{OPERATION}/{item}",
                    f"native-bundle/run/native-retained/{OPERATION}/work/{item}",
                ]
                primary, mirror = [check(archive.read(p), pin) for p in paths]
                assert primary == mirror
                result[label], _ = decode(primary, "Float64")
    return result


def compare(native, exact, counter):
    assert np.all(np.isfinite(native)) and np.all(native >= 0)
    assert np.all(np.isfinite(exact)) and np.all(exact >= 0)
    nonzero = exact != 0
    assert np.all(native[~nonzero] == 0)
    delta = native.view("<i8")[nonzero] - exact.view("<i8")[nonzero]
    counter["exactBinary64"] += int(np.count_nonzero(native == exact))
    counter["aboveOracle"] += int(np.count_nonzero(delta > 0))
    counter["belowOracle"] += int(np.count_nonzero(delta < 0))
    counter["zeroOraclePixels"] += int(np.count_nonzero(~nonzero))
    counter["maxAbsoluteUlp"] = max(counter["maxAbsoluteUlp"], int(np.max(abs(delta))))
    error = abs(native-exact)
    counter["maxAbsoluteError"] = max(counter["maxAbsoluteError"], float(error.max()))
    counter["maxRelativeError"] = max(counter["maxRelativeError"], float(np.max(error[nonzero]/exact[nonzero])))


def main(root, output):
    path = root / "work/calibration-flat06-completed-evidence-gate-20261115-r1/ARCHIVE-EXTERNAL-DEPENDENCIES.json"
    manifest = json.loads(check(path.read_bytes(), MANIFEST))
    by_id = {r["inputRef"]: r for r in manifest["originalAstronomicalSources"]}
    frames, inputs = [], []
    for name in SEQUENCE:
        item = by_id[name]
        raw = check(Path(item["path"]).read_bytes(), item["sha256"])
        x, attachment = decode(raw, "UInt16")
        assert len(raw) == item["byteLength"]
        assert attachment == (item["attachmentOffset"], item["attachmentByteLength"])
        frames.append(x)
        inputs.append(dict(inputRef=name, sha256=item["sha256"], payloadSha256=digest(x)))
    native = read_maps(root)
    counts = {name: Counter() for name in native}
    welford_matches = Counter()
    direct_hashes = {name: hashlib.sha256() for name in native}
    for lo in range(0, PIXELS, 262144):
        hi = min(lo + 262144, PIXELS)
        code = np.stack([frame[lo:hi] for frame in frames]).astype(np.int64)
        n = len(code)
        total = code.sum(axis=0)
        square = (code*code).sum(axis=0)
        numerator = n*square - total*total
        assert np.all(numerator >= 0) and np.all(numerator < 2**53)
        exact = {
            "mean": total / (n*MAX_ADU),
            "variance": numerator / (n*(n-1)*MAX_ADU**2),
        }
        for method, checkable in (("division", code / MAX_ADU),
                                  ("reciprocalMultiplication", code * (1.0 / MAX_ADU))):
            local_mean = np.zeros(hi-lo)
            m2 = np.zeros(hi-lo)
            for t, frame in enumerate(checkable, 1):
                delta = frame - local_mean
                local_mean += delta/t
                m2 += delta*(frame-local_mean)
            direct = {"mean": local_mean, "variance": m2/(n-1)}
            for name in native:
                welford_matches[name, method] += int(np.count_nonzero(native[name][lo:hi] == direct[name]))
        for name, reference in exact.items():
            nmap = native[name][lo:hi]
            compare(nmap, reference, counts[name])

            direct_hashes[name].update(reference.astype("<f8", copy=False).tobytes())
    assert counts["mean"]["maxAbsoluteError"] <= 1.2e-16
    assert counts["variance"]["maxAbsoluteError"] <= 2.5e-18
    for name in native:
        counts[name]["count"] = PIXELS
        counts[name]["welfordBitEqual"] = {m: welford_matches[name, m] for m in ("division", "reciprocalMultiplication")}
        counts[name]["roundedIntegerMomentPayloadSha256"] = direct_hashes[name].hexdigest()
    result = dict(schema="BKL051_BLU06_ARCHIVED_NATIVE_MAP_INTEGER_ORACLE_V1",
                  archiveSha256=ARCHIVE, astronomicalManifestSha256=MANIFEST,
                  originalInputs=inputs, archivedNativeMapSha256=MAPS,
                  pixelsPerMap=PIXELS, maps=counts, sampleVarianceDenominator="n-1",
                  pixinsightStarted=False, scientificAcceptance=False)
    with output.open("x", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(result, indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
