import hashlib
import json
import re
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

here = Path(__file__).parent
sys.path.insert(0, "O:/BKL046-ACS-WFC-runtime-7.2.0")
from astropy.io import fits

prior = here.parent / "BKL046-DECam-S12-geometria-bias-v535"
raw = (prior / "ingressi.json").read_bytes()
selection_sha = hashlib.sha256(raw).hexdigest()
if selection_sha != "52658867814e7a51e453b653a1093e1a62bbf7a46da0d1cc45566890f811129f":
    raise ValueError("Selezione difforme")
plan = json.loads(raw)
base = "https://astroarchive.noirlab.edu"
take = sys.argv[1:] == ["--acquire"]


def get(item):
    label, row = item
    md5 = row["archiveMd5"]
    stem = here / f"{label}-{md5}"
    query = {"search": [["instrument", "decam"], ["proc_type", "raw"], ["md5sum", md5]],
             "outfields": ["md5sum", "archive_filename", "hdu:hdu_idx", "hdu:EXTNAME",
                           "hdu:CCDNUM", "hdu:NAXIS1", "hdu:NAXIS2"]}
    response_file = stem.with_suffix(".hdu.json")
    if take and not response_file.exists():
        req = urllib.request.Request(base + "/api/adv_search/find/?rectype=hdu&limit=100",
                                     data=json.dumps(query, sort_keys=True).encode(),
                                     headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=30) as reply:
            data = reply.read(128 * 1024 + 1)
        if len(data) > 128 * 1024:
            raise ValueError("Metadati troppo grandi")
        with response_file.open("xb") as file:
            file.write(data)
    hdu_data = response_file.read_bytes()
    response = json.loads(hdu_data)
    if response[0]["PARAMETERS"]["json_payload"] != query:
        raise ValueError("Identita ricerca HDU difforme")
    chip, = (r for r in response[1:] if r["hdu:EXTNAME"] == "S12")
    if chip["md5sum"] != md5 or not Path(chip["archive_filename"]).name.startswith(row["visit"] + "_") or chip["hdu:CCDNUM"] != 23:
        raise ValueError("Identita S12 difforme")
    hdu = int(chip["hdu:hdu_idx"]) + 1
    path = stem.with_suffix(".fits")
    if take and not path.exists():
        part = path.with_suffix(".part")
        url = base + f"/api/retrieve/{md5}/?hdus=0,{hdu}"
        with urllib.request.urlopen(url, timeout=45) as reply, part.open("xb") as file:
            size = 0
            while chunk := reply.read(1024 * 1024):
                if not size and not chunk.startswith(b"SIMPLE  ="):
                    raise ValueError("Il prodotto non e FITS")
                size += len(chunk)
                if size > 32 * 1024 * 1024:
                    raise ValueError("Il prodotto supera il limite")
                file.write(chunk)
        if size == 0 or size % 2880:
            raise ValueError("Lunghezza FITS difforme")
        part.rename(path)
    with path.open("rb") as file:
        sha = hashlib.file_digest(file, "sha256").hexdigest()
    with fits.open(path, memmap=False, disable_image_compression=True) as stored:
        checksums = [{"datasum": entry.verify_datasum(), "checksum": entry.verify_checksum()}
                     for entry in stored]
        if any(result["datasum"] == 0 for result in checksums) or checksums[-1]["datasum"] != 1:
            raise ValueError("DATASUM scientifico assente o difforme")
    with fits.open(path, memmap=False) as image:
        if len(image) != 2 or image[1].name != "S12":
            raise ValueError("Numero o nome HDU difforme")
        head, ext = image[0].header, image[1].header
        if not (head["OBSTYPE"] == "zero"
                and ext["CCDNUM"] == 23 and head["EXPTIME"] == 0
                and (ext["NAXIS1"], ext["NAXIS2"]) == (chip["hdu:NAXIS1"], chip["hdu:NAXIS2"])
                and head["DATE-OBS"][:10] == "20" + row["visit"][4:6] + "-" + row["visit"][6:8] + "-" + row["visit"][8:10]):
            raise ValueError("Intestazione FITS difforme")
        geometry = {key: ext[key] for key in ("DATASEC", "DATASECA", "DATASECB", "BIASSECA", "BIASSECB", "DETSEC")}
        exptime = head["EXPTIME"]
    return {"window": label, "archiveMd5": md5, "file": path.name, "sha256": sha,
            "hduReplySha256": hashlib.sha256(hdu_data).hexdigest(), "checksums": checksums,
            "exposureSeconds": exptime, "geometry": geometry}


items = [(group["masterMd5"], group["matchedInputs"][i * (len(group["matchedInputs"]) - 1) // 9])
         for group in plan["masters"] for i in range(10)]
if len(items) != 30 or len({row["archiveMd5"] for _, row in items}) != 30:
    raise ValueError("Copertura selezione difforme")
with ThreadPoolExecutor(max_workers=4) as pool:
    records = list(pool.map(get, items))
print(json.dumps({"schema": "BKL046_DECAM_RAW_ZERO_S12_ACQUISITION_30_V1", "selectionSha256": selection_sha,
                  "records": records, "scientificClosure": False}, indent=2, sort_keys=True))
