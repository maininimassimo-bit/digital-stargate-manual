from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from hashlib import file_digest, sha256
from io import BytesIO
import json
from math import isfinite, log10
from pathlib import Path, PurePosixPath
import re
import sys
from urllib.parse import urlsplit
from urllib.request import Request, urlopen


HERE = Path(__file__).parent
PLAN = "31b33b39f4582c1539c6c8a489175c4f79d555cd48c52e4f4ac2556e29e3d12a"
FITS = Path(r"U:\coordinatore-r4-bkl046\BKL046-DECam-NGC2207-FITS-v442")
INDEX = ("EXPNUM", "MAGZERO", "MAGZPT", "PHOTREF", "PHOTFLAG", "PLVER", "NPHTMTCH", "MAGZUNC", "BUNIT")
IDENTITY = ("EXPNUM", "OBSID", "DATE-OBS", "EXPTIME", "FILTER")
sys.path.insert(0, str(HERE.parent / "BKL046-ACS-WFC-runtime-7.2.0"))
from astropy.io import fits


def encode(value):
    return (json.dumps(value, indent=2, sort_keys=True, allow_nan=False)+"\n").encode()


def save(path, raw):
    if path.exists():
        assert path.read_bytes() == raw
    else:
        with path.open("xb") as file:
            file.write(raw)


def fetch(path, uri, cap, mode, payload=None):
    if mode == "capture" and not path.exists():
        headers = {"User-Agent": "DigitalStarGate/BKL046"}
        if payload is not None:
            headers["Content-Type"] = "application/json"
        with urlopen(Request(uri, headers=headers, data=payload), timeout=30) as reply:
            loc = urlsplit(reply.url)
            assert reply.status == 200 and loc.scheme == "https" and loc.hostname == "astroarchive.noirlab.edu"
            raw = reply.read(cap+1)
        assert 0 < len(raw) <= cap
        save(path, raw)
    return path.read_bytes()


def has_zero(record):
    keys = ("MAGZERO", "MAGZPT")
    if not all(isinstance(record[k], (int, float)) and isfinite(record[k]) for k in keys):
        return False
    return (isinstance(record["PHOTREF"], str) and bool(record["PHOTREF"].strip())
            and abs(record["MAGZERO"]-record["MAGZPT"]-2.5*log10(record["EXPTIME"])) < .002)


def survey(job, plan, mode):
    day, band, frozen = job
    path = FITS / frozen["file"]
    with path.open("rb") as file:
        assert file_digest(file, "sha256").hexdigest() == frozen["sha256"]
    with fits.open(path, memmap=True) as images:
        exact = {key: images[0].header[key] for key in IDENTITY}
        assert exact == {key: frozen["identity"][key] for key in IDENTITY}
        local = {"primary": {key: images[0].header.get(key) for key in INDEX},
                 "detectors": {ext.name: {key: ext.header.get(key) for key in INDEX} for ext in images[1:]}}
    exp = exact["EXPNUM"]
    target = f"DECam_{exp:08d}"
    columns = ["md5sum","archive_filename","original_filename","instrument","proc_type","prod_type",
               "ifilter","exposure","release_date"]
    search = {"outfields": columns,
              "search": [["instrument", "decam"], ["original_filename", target, "contains"]]}
    request = encode(search)
    save(HERE / f"{exp}.request.json", request)
    result = fetch(HERE / f"{exp}.reply.json", plan["archive"]+"adv_search/find/?rectype=file&limit=250",
                   2000000, mode, request)
    payload = json.loads(result)
    assert 1 <= len(payload) < 250 and payload[0]["PARAMETERS"]["json_payload"] == search
    rows = [row for row in payload[1:] if row["original_filename"] and
            re.search(rf"{target}(?!\d)", row["original_filename"], re.I)]
    counts = dict(Counter(f"{row['proc_type']}/{row['prod_type']}" for row in rows))
    images = [row for row in rows if row["proc_type"] in ("instcal", "skysub", "resampled") and row["prod_type"] == "image"
              and row["release_date"] and row["release_date"][:10] <= "2026-12-01"]
    assert sum(row["md5sum"] == frozen["archiveProductMd5"] for row in images) == 1
    findings = []
    for row in images:
        md5 = row["md5sum"]
        assert re.fullmatch(r"[a-f0-9]{32}", md5)
        name = PurePosixPath(row["archive_filename"]).name
        data = fetch(HERE / f"{exp}-{md5}-hdu0.fits", plan["archive"]+f"retrieve/{md5}/?hdus=0",
                     524288, mode)
        with fits.open(BytesIO(data), memmap=False) as image:
            assert len(image) == 1 and image[0].data is None
            header = image[0].header
            identity = {key: header[key] for key in IDENTITY}
            assert identity == exact, (name, identity)
            assert image[0].verify_checksum() != 0 and image[0].verify_datasum() != 0
            values = {key: header.get(key) for key in INDEX}
        current = md5 == frozen["archiveProductMd5"]
        if current:
            assert values == local["primary"]
        findings.append({"archiveProduct": name, "archiveMd5": md5, "processingStage": row["proc_type"], "originalPinnedProduct": current,
                         "fitsPrimarySha256": sha256(data).hexdigest(), "identity": identity,
                         "header": values,
                         "usablePrimaryZeroPoint": has_zero({**values, "EXPTIME": exact["EXPTIME"]})})
    findings.sort(key=lambda row: row["archiveProduct"])
    return {"night": day, "band": band, "exposure": exp, "archiveProducts": counts,
            "requestSha256": sha256(request).hexdigest(), "replySha256": sha256(result).hexdigest(),
            "primaryOnDisk": local, "scienceReductions": findings,
            "usableCandidates": sum(row["usablePrimaryZeroPoint"] and row["processingStage"] == "instcal" for row in findings)}


def run(mode, path):
    assert mode in ("capture", "replay")
    raw = (HERE / "protocollo.json").read_bytes()
    assert sha256(raw).hexdigest() == PLAN
    plan = json.loads(raw)
    source = (HERE.parent / "BKL046-DECam-NGC2207-FITS-v442/riscontro.json").read_bytes()
    assert sha256(source).hexdigest() == plan["sourceSha256"]
    daily = json.loads(source)["filesByNight"]
    jobs = [(day, band, daily[day][band+"-sci"]) for day in (plan["targetNight"], plan["controlNight"])
            for band in ("g", "r")]
    with ThreadPoolExecutor(max_workers=2) as pool:
        evidence = list(pool.map(lambda job: survey(job, plan, mode), jobs))
    output = {"schema": "BKL046_DECAM_NGC2207_ARCHIVE_ZEROPOINT_RESULT_V1", "protocolSha256": PLAN,
              "targetNight": plan["targetNight"], "controlNight": plan["controlNight"], "exposures": evidence,
              "controlPassed": all(item["usableCandidates"] > 0 for item in evidence if item["night"] == plan["controlNight"]),
              "instcalCalibrationCandidateBothBands": all(item["usableCandidates"] > 0 for item in evidence
                                                          if item["night"] == plan["targetNight"]),
              "relatedCalibratedProductsBothBands": all(any(row["usablePrimaryZeroPoint"] for row in item["scienceReductions"]
                                                        if row["processingStage"] != "instcal")
                                                      for item in evidence if item["night"] == plan["targetNight"]),
              "zeroPointApplied": False, "nativeStarted": False, "scientificClosures": 0}
    save(Path(path), encode(output))


if __name__ == "__main__":
    run(*sys.argv[1:])

