"""Decode the successful fit and bind it to the active SCI headers."""
from datetime import datetime
from hashlib import file_digest, sha256
import json
from pathlib import Path
import re
from urllib.parse import parse_qs


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def read(path, pin):
    raw = path.read_bytes()
    assert sha256(raw).hexdigest() == pin, path
    return raw


def fit_record(path, exposure, fits):
    with fits.open(path) as data:
        lines = [line.strip() for line in data["TRL"].data["TEXT_FILE"]]
    request, = (i for i, line in enumerate(lines) if "CatalogSearch.aspx" in line)
    success, = (i for i, line in enumerate(lines) if
                f"Successfully aligned {exposure}_flc.fits to GAIAeDR3" in line)
    assert request < success
    body = lines[request:success]
    counts = {}
    for key, expression, convert in (
        ("matches", r"XMATCHES:\s*(\d+)$", int),
        ("fitRms", r"FIT_RMS\s*:\s*([\d.]+)$", float),
        ("raRms", r"RMS_RA\s*:\s*([\d.]+)\s*mas$", float),
        ("decRms", r"RMS_DEC\s*:\s*([\d.]+)\s*mas$", float),
    ):
        values = [convert(match.group(1)) for line in body if (match := re.search(expression, line))]
        assert len(values) == 2 and values[0] == values[1]
        counts[key] = values[0]
    updates = [int(match.group(1)) for line in body if (match := re.search(
        rf"Updating header for {re.escape(exposure)}_flc\.fits\[(\d+)\]$", line))]
    assert updates == [1, 4]
    date = next(match.group(1) for line in lines[success + 1:] if (match := re.search(
        rf"\((\d{{2}}-[A-Za-z]{{3}}-\d{{4}})\): Processing {re.escape(exposure)}_flt\.fits "
        r"with astrodrizzle Version 3\.11\.0$", line)))
    date = datetime.strptime(date, "%d-%b-%Y").date().isoformat()
    fallback = sum("Problem accessing catalog service" in line for line in body)
    assert lines[request].endswith(("&", "&E"))
    query = {k: v[0] for k, v in parse_qs(lines[request].split("?", 1)[1]).items()}
    assert set(query) == {"RA", "DEC", "SR", "FORMAT", "CAT", "MINDET"}
    assert (query["FORMAT"], query["CAT"], query["MINDET"]) == ("CSV", "GAIAeDR3", "5")
    return dict(**counts, processingDate=date, updateHdu=updates, visibleQuery=query,
                requestLine=request + 1, successLine=success + 1, fallbackWarnings=fallback,
                completeEpochVisible=False)


def open_inputs(root, protocol, fits):
    acquired = json.loads(read(root / "acquisition.json", protocol["trailerReceipt"]))
    for obs, info in acquired.items():
        entry = root / info["file"]
        assert entry.stat().st_size == info["bytes"]
        assert digest(entry) == info["sha256"]
        yield obs, fit_record(entry, obs, fits)


def header_agrees(hdu, name, record):
    if hdu["WCSNAME"] != "IDC_2731450pi-FIT_IMG_GAIAeDR3":
        return False
    if hdu["HDRNAME"] != f"{name}_flc_IDC_2731450pi-FIT_IMG_GAIAeDR3-hlet.fits":
        return False
    return ((hdu["NMATCHES"], hdu["RMS_RA"], hdu["RMS_DEC"]) ==
            (record["matches"], record["raRms"], record["decRms"]))
