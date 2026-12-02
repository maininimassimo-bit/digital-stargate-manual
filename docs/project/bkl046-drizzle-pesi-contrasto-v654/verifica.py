"""Measure frame weights from the historical one-frame perturbations."""
import hashlib
import itertools
import json
import math
import struct
import sys
import zipfile
from fractions import Fraction
from pathlib import Path


ARCHIVE_SHA256 = "1883e1bc88f58ccfcc29c3675ad84615d338318a4ff4a877cc034ee74a6c6c7c"
NATIVE = "drizzle-coupled-native-002-h-v1/"
PROTOCOL = "drizzle-weight-rejection-xnml-factorial-design-h-v1/protocol.json"
SITES = {16 * 64 + 8 + frame: frame for frame in range(4)}
FLAGS = {24 * 64 + 20 + bit: bit % 4 for bit in range(6)}
NO_ESTIMATE = 2 * 64 + 2


def check(condition, message):
    if not condition:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def read_archive(path):
    with path.open("rb") as source:
        check(hashlib.file_digest(source, "sha256").hexdigest() == ARCHIVE_SHA256,
              "Archive SHA-256 mismatch")
        source.seek(0)
        with zipfile.ZipFile(source) as archive:
            names = archive.namelist()
            manifest = json.loads(archive.read("manifest.json"))["files"]
            check(len(names) == len(set(names)) == 247, "Unexpected archive size or duplicates")
            check(set(names) == manifest.keys() | {"manifest.json"}, "Unexpected archive members")
            files = {}
            for name, metadata in manifest.items():
                data = archive.read(name)
                check(len(data) == metadata["bytes"] and sha(data) == metadata["sha256"], name)
                files[name] = data
    return files


def decode_image(case, endpoint):
    image = case[endpoint]
    check(tuple(image[key] for key in ("width", "height", "channels", "bitsPerSample", "isReal"))
          == (64, 64, 1, 32, True), (case["id"], endpoint, "geometry"))
    samples, = image["samples"]
    check(len(samples) == 4096 and all(map(math.isfinite, samples)), (case["id"], endpoint))
    raw = struct.pack("<4096f", *samples)
    check(image["channelRawHashes"] == [sha(raw)], (case["id"], endpoint, "decoded hash"))
    return struct.unpack("<4096f", raw)


def load_case(files, field, weighted, rejection, normalized):
    name = f"case-{field}--w{weighted}r{rejection}n{normalized}"
    case = json.loads(files[NATIVE + name + ".json"])
    check(case["field"] == field and case["status"] == "OBSERVED" and
          case["returnValue"] is True, name)
    for key, value in zip(("enableImageWeighting", "enableRejection", "enableLocalNormalization"),
                          (weighted, rejection, normalized)):
        check(case[key] is bool(value), (name, key))
    return decode_image(case, "integration"), decode_image(case, "weight")


def analyze(files):
    build = json.loads(files[NATIVE + "receipt.json"])["build"]
    check(build == 1706, "Unexpected build")
    protocol = json.loads(files[PROTOCOL])["fields"]
    pairs = [(Fraction(item["a"]), Fraction(item["b"])) for item in protocol["affineCoefficients"]]
    pinned_weights = list(map(Fraction, protocol["weights"]))
    check(len(pairs) == len(pinned_weights) == 4, "Expected four exposures")
    reference = {i: Fraction(1, 8) + Fraction(i % 64, 4096) + Fraction(i // 64, 8192) for i in SITES}

    results = []
    for weighted, rejection, normalized in itertools.product(range(2), repeat=3):
        case_id = f"w{weighted}r{rejection}n{normalized}"
        clean, clean_map = load_case(files, "smooth", weighted, rejection, normalized)
        dirty, dirty_map = load_case(files, "single_pixel_contaminants", weighted, rejection, normalized)
        weights = pinned_weights if weighted else [Fraction(1)] * 4
        total = sum(weights)
        outside = [i for i in range(4096) if i not in SITES]
        check(all((clean[i], clean_map[i]) == (dirty[i], dirty_map[i]) for i in outside),
              (case_id, "perturbation changed a pixel outside the injection sites"))

        map_error = 0.0
        for i in range(4096):
            expected_clean = Fraction(1)
            if rejection and i in FLAGS:
                expected_clean -= weights[FLAGS[i]] / total
            if rejection and i == NO_ESTIMATE:
                expected_clean = Fraction(0)
            expected_dirty = expected_clean
            if rejection and i in SITES:
                expected_dirty -= weights[SITES[i]] / total
            map_error = max(map_error, abs(clean_map[i] - float(expected_clean)),
                            abs(dirty_map[i] - float(expected_dirty)))
        check(map_error <= 2e-7, (case_id, "coverage map", map_error))

        frames = []
        for i, frame in SITES.items():
            share = weights[frame] / total
            delta = dirty[i] - clean[i]
            amp = Fraction(1, 16) * (pairs[frame][0] if normalized else 1)
            row = {"frame": frame, "expectedShare": str(share), "integrationDelta": delta}
            if rejection:
                values = [reference[i] if normalized else (reference[i] - b) / a for a, b in pairs]
                estimate = sum(values[j] * weights[j] for j in range(4) if j != frame) / (total - weights[frame])
                error = abs(dirty[i] - float(estimate))
                check(error <= 2e-7, (case_id, frame, "reduced estimate", error))
                row.update(shareFromMapLoss=clean_map[i] - dirty_map[i], reducedEstimateError=error)
            else:
                inferred = delta / float(amp)
                error = abs(inferred - float(share))
                check(error <= 2e-6, (case_id, frame, "inferred share", error))
                row.update(shareFromPerturbation=inferred, inferredShareError=error)
            frames.append(row)
        results.append({"case": case_id, "unchangedOutsideSites": len(outside),
                        "maxCoverageMapError": map_error, "frames": frames})

    return {"build": build, "archiveSha256": ARCHIVE_SHA256, "archiveMembersVerified": len(files) + 1,
            "nativeSamplesVerified": 16 * 2 * 4096, "pairedCases": results,
            "nativeRunsAdded": 0, "scientificClosures": 0}


if __name__ == "__main__":
    print(json.dumps(analyze(read_archive(Path(sys.argv[1]))), indent=2))