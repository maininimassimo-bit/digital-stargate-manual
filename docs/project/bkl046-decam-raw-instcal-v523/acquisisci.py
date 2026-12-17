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

cat = here.parent / "BKL046-DECam-bordi-holdout-NOIRLab-v518/selezione.json"
selection = cat.read_bytes()
pin = "1e6acbb494c92f636b04365e2307c379f98e62ec0fc6d8052760e0437a11c22b"
if hashlib.sha256(selection).hexdigest() != pin:
    raise ValueError("Selezione difforme")
base = "https://astroarchive.noirlab.edu"
take = sys.argv[1:] == ["--acquire"]


def get(pair):
    visit = pair["referenceVisit"]
    filename = visit + "_ori.fits.fz"
    file_query = {"search": [["instrument", "decam"], ["archive_filename", filename, "iendswith"]],
                  "outfields": ["md5sum", "archive_filename", "release_date", "exposure",
                                "dateobs_center", "proc_type", "prod_type"]}
    index_path = here / f"{visit}.file-exact.json"

    if take and not index_path.exists():
        req = urllib.request.Request(base + "/api/adv_search/find/?rectype=file&limit=100",
                                     data=json.dumps(file_query, sort_keys=True).encode(),
                                     headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=30) as reply:
            data = reply.read(128 * 1024 + 1)
        if len(data) > 128 * 1024:
            raise ValueError("Catalogo troppo grande")
        with index_path.open("xb") as file:
            file.write(data)
    index_bytes = index_path.read_bytes()
    catalogue = json.loads(index_bytes)
    if catalogue[0]["PARAMETERS"]["json_payload"] != file_query or len(catalogue) > 100:
        raise ValueError("Identita ricerca file difforme")
    hits = [r for r in catalogue[1:] if Path(r["archive_filename"]).name == filename
            and (r["proc_type"], r["prod_type"]) == ("raw", "image")
            and r["release_date"] and str(r["release_date"])[:10] <= "2026-12-02"
            and r["exposure"] == pair["exposureSeconds"]]
    entry = {"visit": visit, "proposal": pair["proposal"], "eligibleArchiveEntries": len(hits),
             "fileReplySha256": hashlib.sha256(index_bytes).hexdigest()}
    if len(hits) != 1:
        return entry
    record, = hits
    query = {"search": [["instrument", "decam"], ["proc_type", "raw"], ["md5sum", record["md5sum"]]],

             "outfields": ["md5sum", "archive_filename", "hdu:hdu_idx", "hdu:EXTNAME",
                           "hdu:CCDNUM", "hdu:NAXIS1", "hdu:NAXIS2", "release_date", "exposure", "dateobs_center"]}
    response_file = here / f"{visit}.hdu.json"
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
    if response[0]["PARAMETERS"]["json_payload"] != query or len(response) > 100:
        raise ValueError("Ricerca HDU difforme")
    chip, = (r for r in response[1:] if r["hdu:EXTNAME"] == "S12" and r["md5sum"] == record["md5sum"])
    entry["hduReplySha256"] = hashlib.sha256(hdu_data).hexdigest()

    md5 = chip["md5sum"]
    if re.fullmatch(r"[a-f0-9]{32}", md5) is None or chip["hdu:CCDNUM"] != 23:
        raise ValueError("Identita S12 difforme")
    hdu = int(chip["hdu:hdu_idx"]) + 1
    path = here / f"{visit}-raw.fits"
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
        checksums = [{"datasum": ext.verify_datasum(), "checksum": ext.verify_checksum()} for ext in stored]
        if len(checksums) != 2 or any(c["datasum"] == 0 for c in checksums) or checksums[-1]["datasum"] != 1:
            raise ValueError("DATASUM immagine assente o difforme")
    with fits.open(path, memmap=False) as image:
        if len(image) != 2 or image[1].name != "S12":
            raise ValueError("HDU difforme")
        ext = image["S12"].header
        if ext["CCDNUM"] != 23 or (ext["NAXIS1"], ext["NAXIS2"]) != (chip["hdu:NAXIS1"], chip["hdu:NAXIS2"]):
            raise ValueError("Geometria FITS difforme")
    return {**entry, "archiveMd5": md5, "file": path.name, "sha256": sha,
            "checksums": checksums, "requestedHdus": [0, hdu]}


with ThreadPoolExecutor(max_workers=3) as pool:
    records = list(pool.map(get, json.loads(selection)["selected"]))
print(json.dumps({"schema": "BKL046_DECAM_RAW_SCIENCE_BINDINGS_V1", "selectionSha256": pin,
                  "records": records, "scientificClosure": False}, indent=2, sort_keys=True))
