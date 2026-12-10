"""Freeze and acquire a two-night DECam S12 exposure ramp from NOIRLab."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import file_digest, sha256
import json
from pathlib import Path
import re
import sys
from urllib.request import Request, urlopen


ORIGIN = "https://astroarchive.noirlab.edu"
CATALOG_SHA = "a5072fb4dc33d013e8101f10f2b51f2953d957d8163bb612220e9d4c9ffdd0fd"
NIGHTS = ("2014-07-13", "2014-07-15")
DURATIONS = (1, 4, 8, 12, 24)


def save(path, value):
    with path.open("x", encoding="utf-8", newline="\n") as out:
        json.dump(value, out, sort_keys=True, indent=2, allow_nan=False)
        out.write("\n")


def select(catalog):
    raw = catalog.read_bytes()
    if sha256(raw).hexdigest() != CATALOG_SHA:
        raise ValueError("Frozen search differs")
    data = json.loads(raw)
    if data["schema"] != "BKL046_DECAM_S12_PUBLIC_DURATION_SEARCH_V1":
        raise ValueError("Search schema differs")
    rows = [item for window in data["windows"] for item in window["rows"]]
    chosen = []
    for night in NIGHTS:
        for duration in DURATIONS:
            hits = [item["row"] for item in rows if item["night"] == night
                    and item["row"]["exposure"] == duration
                    and "/2013A-9999/" in item["row"]["archive_filename"]]
            if len(hits) != 2:
                raise ValueError(f"Unexpected repeated-exposure roster {night} {duration}")
            chosen.extend(dict(row, night=night) for row in sorted(hits, key=lambda row: row["dateobs_center"]))
    if len({row["md5sum"] for row in chosen}) != 20:
        raise ValueError("Repeated archive IDs")
    return {"schema": "BKL046_DECAM_S12_RAW_RAMP_SELECTION_V1", "catalogSha256": CATALOG_SHA,
            "publicDomeFlatsInSearch": data["publicRecords"], "nightsInSearch": data["nightCount"],
            "mixedDurationNights": [item["night"] for item in data["mixedDurationNights"]],
            "selectionFrozenBeforePixels": True, "records": chosen}


def retrieve(row, output, fits):
    oid = row["md5sum"]
    if not re.fullmatch(r"[a-f0-9]{32}", oid):
        raise ValueError("Archive ID differs")
    query = {"search": [["instrument", "decam"], ["proc_type", "raw"], ["md5sum", oid]],
             "outfields": ["md5sum", "archive_filename", "hdu:hdu_idx", "hdu:EXTNAME",
                           "hdu:CCDNUM", "hdu:NAXIS1", "hdu:NAXIS2"]}
    request = Request(ORIGIN + "/api/adv_search/find/?rectype=hdu&limit=100",
                      data=json.dumps(query, sort_keys=True).encode(),
                      headers={"Content-Type": "application/json"})
    with urlopen(request, timeout=30) as reply:
        raw_hdu = reply.read(128 * 1024 + 1)
    if len(raw_hdu) > 128 * 1024:
        raise ValueError("HDU response exceeds the fixture bound")
    result = json.loads(raw_hdu)
    if result[0]["PARAMETERS"]["json_payload"] != query or len(result) > 100:
        raise ValueError("HDU query receipt differs")
    hdu, = (item for item in result[1:] if item["hdu:EXTNAME"] == "S12")
    if (hdu["md5sum"], hdu["archive_filename"], hdu["hdu:CCDNUM"]) != (oid, row["archive_filename"], 23):
        raise ValueError("HDU identity differs")
    save(output / (oid + ".hdu.json"), result)
    index = int(hdu["hdu:hdu_idx"]) + 1
    partial = output / (oid + ".part")
    path = output / (oid + ".fits")
    total = 0
    with urlopen(f"{ORIGIN}/api/retrieve/{oid}/?hdus=0,{index}", timeout=45) as reply, partial.open("xb") as file:
        while chunk := reply.read(1024 * 1024):
            if not total and not chunk.startswith(b"SIMPLE  ="):
                raise ValueError("Response is not FITS")
            total += len(chunk)
            if total > 32 * 1024 * 1024:
                raise ValueError("FITS exceeds the fixture bound")
            file.write(chunk)
    if not total or total % 2880:
        raise ValueError("Incomplete FITS")
    with fits.open(partial, memmap=False, disable_image_compression=True) as stored:
        checksum = stored[1].verify_checksum()
        datasum = stored[1].verify_datasum()
        if len(stored) != 2 or datasum != 1:
            raise ValueError("Invalid S12 DATASUM")
    with fits.open(partial, memmap=False) as image:
        primary, detector = image[0].header, image[1].header
        if (image[1].name != "S12" or detector["CCDNUM"] != 23
                or primary["OBSTYPE"] != "dome flat" or primary["FILTER"] != row["ifilter"]
                or primary["EXPTIME"] != row["exposure"]
                or primary["DATE-OBS"][:10] != row["dateobs_center"][:10]):
            raise ValueError("Extracted FITS differs from the frozen row")
        flags = {key: primary.get(key) for key in ("OBSID", "DETPOS", "DOMEAZ", "DECFIRM",
                                                   "DETSWV", "READMODE", "LAMP", "OBJECT")}
        geometry = {key: detector[key] for key in (
            "DATASEC", "DATASECA", "DATASECB", "BIASSECA", "BIASSECB", "DETSEC")}
    with partial.open("rb") as file:
        digest = file_digest(file, "sha256").hexdigest()
    partial.rename(path)
    return {"archiveMd5": oid, "file": path.name, "night": row["night"], "exposureSeconds": row["exposure"],
            "sha256": digest, "bytes": total, "checksum": checksum, "datasum": datasum,
            "geometry": geometry, "headerFlags": flags, "retrievalHdu": index}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("catalog", type=Path)
    parser.add_argument("selection", type=Path)
    parser.add_argument("--acquire", type=Path)
    args = parser.parse_args()
    result = select(args.catalog)
    if args.acquire is None:
        save(args.selection, result)
        return
    if json.loads(args.selection.read_bytes()) != result:
        raise ValueError("Saved selection differs")
    sys.path.insert(0, "O:/BKL046-ACS-WFC-runtime-7.2.0")
    from astropy.io import fits
    args.acquire.mkdir()
    with ThreadPoolExecutor(max_workers=4) as pool:
        records = list(pool.map(lambda row: retrieve(row, args.acquire, fits), result["records"]))
    saved = {"schema": "BKL046_DECAM_S12_RAMP_ACQUISITION_V1", "records": records,
             "selectionSha256": sha256(args.selection.read_bytes()).hexdigest()}
    save(args.acquire / "acquisizione.json", saved)
    print(json.dumps({"files": len(records), "bytes": sum(r["bytes"] for r in records)}))


if __name__ == "__main__":
    main()
