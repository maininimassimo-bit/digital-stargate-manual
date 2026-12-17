"""Replicate exactly the selected S12 files and replay the DECam flat test."""

import argparse
from hashlib import file_digest, sha256
import json
from pathlib import Path
import re
import shutil
import stat
import subprocess
import sys


HERE = Path(__file__).resolve().parent
ROSTER = re.compile("[a-f0-9]{32}\\.fits")


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def regular(path):
    info = path.lstat()
    if not stat.S_ISREG(info.st_mode) or getattr(info, "st_file_attributes", 0) & 0x400:
        raise ValueError(f"Expected regular file: {path.name}")


def replicate(source, target):
    selection_raw = (HERE / "selezione.json").read_bytes()
    selection = json.loads(selection_raw)["records"]
    receipt_input = source / "acquisizione.json"
    regular(receipt_input)
    receipt_raw = receipt_input.read_bytes()
    receipt = json.loads(receipt_raw)
    if (receipt["selectionSha256"] != sha256(selection_raw).hexdigest()
            or set(receipt["records"]) != {"before", "after"}):
        raise ValueError("Flat receipt does not cover both frozen groups")
    records = {}
    for group in ("before", "after"):
        rows = receipt["records"][group]
        if len(rows) != 4 or [row["archiveMd5"] for row in rows] != [row["md5sum"] for row in selection[group]]:
            raise ValueError("Receipt membership differs")
        for row in rows:
            name = row["file"]
            if not ROSTER.fullmatch(name) or name in records or name != row["archiveMd5"] + ".fits":
                raise ValueError("Unsafe flat receipt member")
            records[name] = row["sha256"]
    target.mkdir()
    for name, pin in records.items():
        local, replica = source/name, target/name
        regular(local)
        if digest(local) != pin:
            raise ValueError("Source flat digest differs")
        with local.open("rb") as first, replica.open("xb") as second:
            shutil.copyfileobj(first, second, 1024 * 1024)
        if digest(replica) != pin:
            raise ValueError("Replica flat digest differs")
    if receipt_input.read_bytes() != receipt_raw:
        raise ValueError("Source receipt changed")
    with (target / "acquisizione.json").open("xb") as out:
        out.write(receipt_raw)
    if (target / "acquisizione.json").read_bytes() != receipt_raw:
        raise ValueError("Replica receipt differs")
    return len(records)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("source", "replica", "sky_h", "zero_h", "sky_k", "zero_k"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    files = replicate(args.source, args.replica)
    output = [HERE / "riscontro.json", HERE / "replica.json"]
    for sky, zero, flat, dst in ((args.sky_h, args.zero_h, args.source, output[0]),
                                (args.sky_k, args.zero_k, args.replica, output[1])):
        subprocess.run([sys.executable, "-I", "-S", "-B", HERE/"misura.py", sky, zero, flat, dst], check=True)
    if output[0].read_bytes() != output[1].read_bytes():
        raise ValueError("The two photometric reports differ")
    print(json.dumps({"flatFilesVerifiedOnBothVolumes": files, "photometryReportsIdentical": True,
                      "reportSha256": digest(output[0])}, indent=2))


if __name__ == "__main__":
    main()
