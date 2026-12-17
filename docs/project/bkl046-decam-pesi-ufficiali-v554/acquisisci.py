from concurrent.futures import ThreadPoolExecutor
from hashlib import file_digest, sha256
import json
from pathlib import Path
import re
import sys
from urllib.request import Request, urlopen

sys.path.insert(0, "O:/BKL046-ACS-WFC-runtime-7.2.0")
from astropy.io import fits

HERE = Path(__file__).parent
PRIOR = HERE.parent / "BKL046-DECam-bordi-holdout-FITS-v519"
BASE = "https://astroarchive.noirlab.edu"
USER_AGENT = "DigitalStarGate/BKL046"
PIN = "95be935b891b20aaa8f2c5ed5d400be6490ab5590ea91d4e60620ef389efeafe"


def encode(value):
    return (json.dumps(value, indent=2, sort_keys=True, allow_nan=False) + "\n").encode()


def keep(path, data):
    if path.exists():
        if path.read_bytes() != data:
            raise ValueError(f"Existing evidence differs: {path.name}")
    else:
        with path.open("xb") as file:
            file.write(data)


def acquire(item):
    visit, products = item
    dq_catalogue_path = PRIOR / f"{visit}-dq.reply.json"
    dq_catalogue = json.loads(dq_catalogue_path.read_bytes())[1:]
    dq = [r for r in dq_catalogue if r["md5sum"] == products["dq"]["sourceArchiveMd5"]]
    if len(dq) != 1:
        raise ValueError(f"Expected one DQ match: {visit}")
    dq = dq[0]
    dq_name = Path(dq["archive_filename"]).name
    if not re.fullmatch(visit + r"_ood_r_(v[0-9]+|ls[0-9]+)\.fits\.fz", dq_name):
        raise ValueError(f"Bad DQ product name: {dq_name}")
    name = dq_name.replace("_ood_", "_oow_")
    query = {
        "outfields": ["archive_filename", "md5sum", "hdu:hdu_idx", "hdu:EXTNAME",
                      "hdu:CCDNUM", "hdu:NAXIS1", "hdu:NAXIS2", "prod_type",
                      "exposure", "dateobs_center", "release_date"],
        "search": [["instrument", "decam"], ["proc_type", "instcal"], ["prod_type", "wtmap"],
                   ["archive_filename", name, "icontains"], ["hdu:EXTNAME", "S12"]],
    }
    query_bytes = encode(query)
    keep(HERE / f"{visit}-weight.request.json", query_bytes)
    reply = HERE / f"{visit}-weight.reply.json"
    if MODE == "capture" and not reply.exists():
        request = Request(BASE + "/api/adv_search/find/?rectype=hdu&limit=5",
                          data=query_bytes, headers={"Content-Type": "application/json",
                                                     "User-Agent": USER_AGENT})
        with urlopen(request, timeout=30) as response:
            keep(reply, response.read(200000))
    reply_bytes = reply.read_bytes()
    matches = [r for r in json.loads(reply_bytes)[1:] if Path(r["archive_filename"]).name == name]
    if len(matches) != 1:
        raise ValueError(f"Expected one archive match: {name}, got {len(matches)}")
    row = matches[0]
    archive_id = row["md5sum"]
    idx = int(row["hdu:hdu_idx"]) + 1
    if (row["prod_type"] != "wtmap" or row["hdu:EXTNAME"] != "S12" or int(row["hdu:CCDNUM"]) != 23
            or row["exposure"] != dq["exposure"] or row["dateobs_center"] != dq["dateobs_center"]
            or row["release_date"] > "2026-12-02" or not re.fullmatch(r"[a-f0-9]{32}", archive_id)):
        raise ValueError(f"Unmatched weight map: {name}")
    target = HERE / f"{visit}-weight.fits"
    url = BASE + f"/api/retrieve/{archive_id}/?hdus=0,{idx}"
    if MODE == "capture" and not target.exists():
        part = target.with_suffix(".partial")
        with urlopen(Request(url, headers={"User-Agent": USER_AGENT}), timeout=60) as source, part.open("xb") as out:
            count = 0
            while chunk := source.read(1024**2):
                if not count and not chunk.startswith(b"SIMPLE  ="):
                    raise ValueError(f"Response is not FITS: {name}")
                count += len(chunk)
                if count > 40 * 1024**2:
                    raise ValueError(f"FITS extract exceeds expected bounds: {name}")
                out.write(chunk)
        if count == 0 or count % 2880:
            raise ValueError(f"Truncated FITS extract: {name}")
        part.rename(target)
    identity = products["sci"]["identity"]
    with fits.open(target, memmap=True) as image:
        if len(image) != 2 or image[1].name != "S12":
            raise ValueError(f"Unexpected HDUs: {name}")
        hdr = image[1].header
        if (image[0].header["PRODTYPE"] != "wtmap" or int(hdr["CCDNUM"]) != 23
                or (hdr["NAXIS1"], hdr["NAXIS2"]) != (2046,4094)
                or any(image[0].header[k] != v for k, v in identity.items())):
            raise ValueError(f"FITS identity mismatch: {name}")
        detector_section = hdr.get("DETSEC")
        if detector_section not in (None, "[10245:12284,18437:22524]"):
            raise ValueError(f"Unexpected detector section: {name}")
        checksum, datasum = image[1].verify_checksum(), image[1].verify_datasum()
        if 0 in (checksum, datasum):
            raise ValueError(f"Bad FITS checksum: {name}")
    with target.open("rb") as file:
        extract_sha = file_digest(file, "sha256").hexdigest()
    return visit, {
        "file": target.name, "archiveFilename": name, "archiveMd5": archive_id,
        "retrieveUrl": url, "bytes": target.stat().st_size, "sha256": extract_sha,
        "catalogueReplySha256": sha256(reply_bytes).hexdigest(),
        "catalogueRequestSha256": sha256(query_bytes).hexdigest(),
        "identity": identity, "detsec": detector_section,
        "fitsChecksumStatus": checksum, "fitsDatasumStatus": datasum,
    }


MODE, output = sys.argv[1:]
if MODE not in ("capture", "replay"):
    raise ValueError("Expected capture or replay")
receipt = (PRIOR / "acquisizione.json").read_bytes()
if sha256(receipt).hexdigest() != PIN:
    raise ValueError("Prior receipt differs")
with ThreadPoolExecutor(max_workers=2) as pool:
    records = dict(pool.map(acquire, sorted(json.loads(receipt)["visits"].items())))
if len(records) != 6 or len({r["archiveMd5"] for r in records.values()}) != 6:
    raise ValueError("Incomplete or duplicated weight maps")
keep(HERE / output, encode({"schema": "BKL046_DECAM_S12_ARCHIVE_WEIGHT_ACQUISITION_V1",
                            "upstreamReceiptSha256": PIN, "visits": records,
                            "nativeStarted": False, "scientificClosure": False}))
