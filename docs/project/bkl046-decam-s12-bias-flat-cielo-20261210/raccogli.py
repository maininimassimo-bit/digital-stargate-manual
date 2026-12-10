"""Assemble the frozen DECam flat batch from successfully transferred HDUs."""

import argparse
from hashlib import file_digest, sha256
import json
from pathlib import Path
import shutil
import sys


HERE = Path(__file__).resolve().parent


def capture(path, row, fits):
    oid = row["md5sum"]
    metadata = json.loads(path.with_suffix(".hdu.json").read_bytes())
    match, = (item for item in metadata[1:] if item["hdu:EXTNAME"] == "S12")
    expected = (oid, row["archive_filename"], 23)
    if (match["md5sum"], match["archive_filename"], match["hdu:CCDNUM"]) != expected:
        raise ValueError("Saved S12 catalogue identity differs")
    before = path.stat()
    if not 0 < before.st_size <= 32 * 1024 * 1024 or before.st_size % 2880:
        raise ValueError("Saved S12 size differs")
    with fits.open(path, memmap=False, disable_image_compression=True) as stored:
        if len(stored) != 2 or stored[1].verify_datasum() != 1:
            raise ValueError("Saved S12 DATASUM differs")
        check = stored[1].verify_checksum()
    with fits.open(path, memmap=False) as image:
        primary = image[0].header
        if ((image[1].name, image[1].header["CCDNUM"]) != ("S12", 23)
                or (primary["OBSTYPE"], primary["EXPTIME"], primary["FILTER"], primary["DATE-OBS"][:10])
                != ("dome flat", row["exposure"], row["ifilter"], row["dateobs_center"][:10])):
            raise ValueError("Saved S12 image scope differs")
    with path.open("rb") as stream:
        digest = file_digest(stream, "sha256").hexdigest()
    after = path.stat()
    if (before.st_size, before.st_mtime_ns, before.st_ino) != (after.st_size, after.st_mtime_ns, after.st_ino):
        raise ValueError("Saved S12 image changed during verification")
    return {"archiveMd5": oid, "file": path.name, "sha256": digest, "datasum": 1, "checksum": check,
            "bytes": before.st_size, "retrievalHdu": int(match["hdu:hdu_idx"]) + 1}


def build(destination, sources):
    sys.path.insert(0, "O:/BKL046-ACS-WFC-runtime-7.2.0")
    from astropy.io import fits
    chosen_raw = (HERE / "selezione.json").read_bytes()
    selection = json.loads(chosen_raw)["records"]
    roster, missing = {}, []
    for group, rows in selection.items():
        roster[group] = []
        for row in rows:
            oid = row["md5sum"]
            file = next((leaf for source in sources
                         if (leaf := source / (oid + ".fits")).is_file()
                         and leaf.with_suffix(".hdu.json").is_file()), None)
            if file is None:
                missing.append(oid)
                continue
            roster[group].append((file, capture(file, row, fits)))
    if missing:
        print(json.dumps({"complete": False, "available": sum(map(len, roster.values())), "missingArchiveIds": missing}))
        return
    if destination:
        destination.mkdir()
        for files in roster.values():
            for source, code in files:
                target = destination / code["file"]
                with source.open("rb") as reader, target.open("xb") as writer:
                    shutil.copyfileobj(reader, writer, 1024 * 1024)
                with target.open("rb") as stream:
                    if file_digest(stream, "sha256").hexdigest() != code["sha256"]:
                        raise ValueError("Verified HDU differs after copying")
        with (destination/"acquisizione.json").open("x", encoding="utf-8", newline="\n") as out:
            json.dump({"selectionSha256": sha256(chosen_raw).hexdigest(),
                       "records": {group: [row for _, row in entries] for group, entries in roster.items()},
                       "originalFileMd5Verified": False, "reconstructedFromVerifiedHdus": True}, out,
                      indent=2, sort_keys=True, allow_nan=False)
            out.write("\n")
    print(json.dumps({"complete": True, "available": sum(map(len, roster.values())), "assembled": bool(destination)}))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("sources", nargs="+", type=Path)
    cli.add_argument("--assemble", type=Path)
    args = cli.parse_args()
    build(args.assemble, args.sources)
