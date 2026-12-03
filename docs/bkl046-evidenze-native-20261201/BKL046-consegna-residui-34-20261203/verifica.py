import argparse
from hashlib import file_digest, sha1, sha256
from io import BytesIO
import json
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo


INVENTORY_PIN = "d92763dd5da346d67c0bda1f4a4bba0a855d7632b0ec92eab400998cdb3f8bb5"
RECOVERED = {
    510: "42efcf952dd12ea55aa4eed5f67e234e0306948b97bb1a7d9bcfdb027baa5cdf",
    647: "460cd86e66ac48573cd7b49624f48fb212638615f2370d284843e2ab5cb1b58b",
}
ARCHIVE = "BKL046-originali-residui-34.zip"
MANIFEST = "inventario-residui.json"


def json_bytes(data):
    return (json.dumps(data, ensure_ascii=True, indent=2, allow_nan=False)+"\n").encode()


def original_hashes(stream, size, target=None):
    sha = sha256()
    git = sha1(f"blob {size}\0".encode())
    seen = 0
    while block := stream.read(1024**2):
        seen += len(block)
        if seen > size:
            raise ValueError("Archived member exceeds declared size")
        sha.update(block)
        git.update(block)
        if target is not None:
            target.write(block)
    return seen, sha.hexdigest(), git.hexdigest()


def expected(entry):
    return entry["bytes"], entry["sha256"], entry["gitBlob"]


def inventory(package):
    raw = package.read("inventory.json")
    if sha256(raw).hexdigest() != INVENTORY_PIN:
        raise ValueError("Frozen inventory differs")
    rows = json.loads(raw)["reports"]
    missing = [row for row in rows if not row["exactPaths"]]
    restored = {row["ordinal"]: row["sha256"] for row in missing if row["ordinal"] in RECOVERED}
    if len(rows) != 708 or len(missing) != 36 or restored != RECOVERED:
        raise ValueError("Unexpected archival delivery split")
    selected = [
        {"ordinal": row["ordinal"], "name": row["name"], "member": f"originali/{row['ordinal']:04d}.json",
         "bytes": row["bytes"], "sha256": row["sha256"], "gitBlob": row["gitBlob"]}
        for row in sorted(missing, key=lambda x: x["ordinal"]) if row["ordinal"] not in RECOVERED
    ]
    if len({r["member"] for r in selected}) != 34 or len({r["sha256"] for r in selected}) != 34:
        raise ValueError("Unexpected archive membership")
    return {
        "schema": "BKL046_EXACT_HISTORICAL_RESIDUALS_V1",
        "sourceInventorySha256": INVENTORY_PIN,
        "originalsAlreadyVerifiedFromGitHub": 674,
        "originalsInThisPackage": len(selected),
        "originals": selected,
    }


def check_package(source, index_raw, index):
    with ZipFile(source) as bundle:
        names = [entry.filename for entry in bundle.infolist()]
        required = [MANIFEST, *(row["member"] for row in index["originals"])]
        if names != required or bundle.read(MANIFEST) != index_raw:
            raise ValueError("Residual archive membership or index differs")
        for row in index["originals"]:
            with bundle.open(row["member"]) as member:
                if original_hashes(member, row["bytes"]) != expected(row):
                    raise ValueError(f"Original member differs: {row['ordinal']}")


def controls():
    original = b'{"ok":true}\n'
    size, content, blob = original_hashes(BytesIO(original), len(original))
    test = {"originals": [{"ordinal": 1, "member": "originali/0001.json", "bytes": size,
                           "sha256": content, "gitBlob": blob}]}
    declared = json_bytes(test)

    def fixture(include, raw):
        stream = BytesIO()
        with ZipFile(stream, "w") as archive:
            archive.writestr(MANIFEST, declared)
            if include:
                archive.writestr("originali/0001.json", raw)
        stream.seek(0)
        return stream

    check_package(fixture(True, original), declared, test)
    for modified in (fixture(False, original), fixture(True, b'{"ok":fals}\n')):
        try:
            check_package(modified, declared, test)
        except ValueError:
            continue
        raise ValueError("Missing or altered original escaped validation")


def deterministic_member(name, size):
    info = ZipInfo(name, date_time=(2026, 12, 3, 0, 0, 0))
    info.compress_type = ZIP_DEFLATED
    info.file_size = size
    return info


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--capsule", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    controls()
    destination = args.output / ARCHIVE
    with ZipFile(args.capsule) as source:
        index = inventory(source)
        raw = json_bytes(index)
        with ZipFile(destination, "x") as archive:
            archive.writestr(deterministic_member(MANIFEST, len(raw)), raw)
            for entry in index["originals"]:
                with source.open(f"objects/{entry['sha256']}.json") as member, archive.open(
                    deterministic_member(entry["member"], entry["bytes"]), "w"
                ) as target:
                    if original_hashes(member, entry["bytes"], target) != expected(entry):
                        raise ValueError(f"Frozen source differs: {entry['ordinal']}")
    check_package(destination, raw, index)
    with destination.open("rb") as file:
        archive_sha = file_digest(file, "sha256").hexdigest()
    result = {
        "schema": "BKL046_HISTORICAL_RESIDUAL_PACKAGE_RECEIPT_V1",
        "inventorySha256": sha256(raw).hexdigest(),
        "archiveName": ARCHIVE,
        "archiveSha256": archive_sha,
        "archiveBytes": destination.stat().st_size,
        "uncompressedOriginalBytes": sum(entry["bytes"] for entry in index["originals"]),
        "recoveredOriginals": index["originalsInThisPackage"],
        "missingAndAlteredMemberControlsPassed": True,
        "archivePublished": False,
        "remoteVerifiedOriginals": index["originalsAlreadyVerifiedFromGitHub"],
        "scientificClosures": 0,
    }
    for name, content in ((MANIFEST, raw), ("riscontro.json", json_bytes(result))):
        with (args.output / name).open("xb") as file:
            file.write(content)


if __name__ == "__main__":
    main()
