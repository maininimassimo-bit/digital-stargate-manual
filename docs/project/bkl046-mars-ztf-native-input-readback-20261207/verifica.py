"""Read and validate the frozen MARS science files before requesting admission."""
from hashlib import sha256
import json
import os
from pathlib import Path
import stat
import sys

DESIGN = "4ed8b8d81306b071e700f0930575e7e0de1830f3b28c3963a3c4a3817c5a2994"
ENCODED = "41ec073f4050587a5e672f06771329ab8434ff9e9b368f9bbb6b0a00c0ebbe4e"
PJSR = "3a24df2759b38dc4b715eb484094f707a67d7ffaa37717290e1884eb5528ea3d"
OPERATION = "BKL046_MARS_ZTF_ORION_M20_PAIR_SPFC_MGC"


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def snapshot(info):
    return info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_birthtime_ns


def manifest_member(root, row):
    member = Path(row["path"])
    require(not member.is_absolute() and not member.drive and ".." not in member.parts, "Unexpected input path")
    path = root / member
    entry = path.lstat()
    require(stat.S_ISREG(entry.st_mode) and not entry.st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT,
            f"Not a regular file: {path.name}")
    digest = sha256()
    with path.open("rb") as stream:
        original = snapshot(os.fstat(stream.fileno()))
        require(original == snapshot(entry) and original[2] == row["byteLength"], f"Wrong size: {path.name}")
        while block := stream.read(8 * 1024**2):
            digest.update(block)
        require(original == snapshot(os.fstat(stream.fileno())) == snapshot(path.lstat()),
                f"File changed while read: {path.name}")
    require(digest.hexdigest() == row["sha256"], f"Digest differs: {path.name}")
    return {"file": member.as_posix(), "bytes": original[2], "sha256": digest.hexdigest()}, original[:2]


def json_pin(path, pin):
    raw = path.read_bytes()
    require(sha256(raw).hexdigest() == pin, f"Unexpected pin: {path.name}")
    return json.loads(raw)


def main(store, coordinator, pixinsight, combined, output):
    require(os.environ["COMPUTERNAME"].upper() == "DSG-SHARED", "Wrong host")
    design_path = store / "BKL046-MARS-ZTF-soggetto-scientifico-20261204/soggetto.json"
    design = json_pin(design_path, DESIGN)
    encoded_root = store / "BKL046-MARS-ZTF-ingressi-codificati-20261204"
    encoded = json_pin(encoded_root / "riscontro.json", ENCODED)
    require(design["operationFamily"] == OPERATION and encoded["subjectSha256"] == DESIGN
            and not design["nativeLaunchAuthority"] and not encoded["nativeOrientationVerified"],
            "Unexpected plan scope")
    encoded_rows = [dict(encoded["fields"][field]["output"], path=encoded["fields"][field]["output"]["name"])
                    for field in ("Orion", "M20")]
    groups = {
        "runtime": (pixinsight, design["runtimePins"]),
        "coordinator": (coordinator, design["currentPolicyPins"]),
        "rawAndDq": (store, design["ztfFrames"]),
        "encodedFits": (encoded_root, encoded_rows),
        "gaiaSpectra": (store, design["gaiaSpectraFiles"]),
        "studyInputs": (store, design["planInputs"]),
        "archivedEvidence": (store, design["archiveEvidence"]),
        "methods": (store, design["studyMethods"]),
        "candidatePjsr": (combined.parent, [{"path": combined.name, "byteLength": combined.stat().st_size, "sha256": PJSR}]),
    }
    result = {}
    seen_identities = set()
    for role, (root, rows) in groups.items():
        evidence = []
        for row in rows:
            item, identity = manifest_member(root, row)
            require(identity not in seen_identities, f"Input aliases another role: {item['file']}")
            seen_identities.add(identity)
            evidence.append(item)
        result[role] = evidence
        print(f"Verified {role}: {len(evidence)}", flush=True)
    total_bytes = sum(item["bytes"] for group in result.values() for item in group)
    report = {"schema": "BKL046_MARS_ZTF_NATIVE_INPUT_READBACK_V1", "operation": OPERATION,
              "designSha256": DESIGN, "encodedReceiptSha256": ENCODED, "files": result,
              "totalBytesRead": total_bytes, "fileCount": len(seen_identities),
              "nativeCatalogProfileObserved": False, "nativeFilterAndQeObserved": False,
              "admissionRequested": False, "pixInsightStarted": False, "scientificClosures": 0}
    with output.open("x", encoding="utf-8", newline="\n") as writer:
        json.dump(report, writer, sort_keys=True, indent=2)
        writer.write("\n")


if __name__ == "__main__":
    main(*(Path(value) for value in sys.argv[1:]))
