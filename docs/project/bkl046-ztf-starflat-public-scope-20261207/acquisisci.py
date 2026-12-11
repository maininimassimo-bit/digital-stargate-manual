"""Read public IRSA metadata and exact-name starflat candidates without assuming availability."""
from concurrent.futures import ThreadPoolExecutor
import csv
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
import re
import sys
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urlsplit
from urllib.request import Request, urlopen

HOST = "https://irsa.ipac.caltech.edu"
SEARCH = HOST + "/ibe/search/ztf/products/cal"
FILES = HOST + "/ibe/data/ztf/products"
ROSTER = Path("U:/coordinatore-r4-bkl046/BKL046-MARS-ZTF-notti-indipendenti-20261206/acquisizione-v3.json")
PINS = {
    "roster": "89d7b856c9d2c24017503382e4aa2102ae81da54da2e4b3d4f5131100e70254a",
    "m20": "a78de61a34678697c24a137efabecd73bc91f32c968528c1a595a9265cb5a6e7",
    "biasFlat": "462d8ebe3d123436ca3d15dfe3d33f9713b692470fc1eb5a1092a096fcc8a821",
}
EXPECTED_MAP = "ztf_20170101_zr_c08_q1_lownuflat.fits"
LIMITS = {"metadata": 2_000_000, "log": 1_000_000, "fitsHeader": 2880}


def pinned(path, expected):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != expected:
        raise ValueError(f"Unexpected source: {path.name}")
    return json.loads(raw)


def query(condition):
    return SEARCH + "?" + urlencode({"WHERE": condition, "ct": "csv"})


def request(item, directory):
    name, kind, url = item
    maximum = LIMITS[kind]
    req = Request(url, headers={"User-Agent": "DigitalStarGate-ZTF-public-metadata/1"})
    if kind == "fitsHeader":
        req.add_header("Range", "bytes=0-2879")
    try:
        try:
            response = urlopen(req, timeout=20)
        except HTTPError as exc:
            response = exc
        with response:
            if urlsplit(response.url).hostname != "irsa.ipac.caltech.edu":
                raise ValueError("Unexpected response host")
            body = response.read(maximum if kind == "fitsHeader" else maximum + 1)
            if len(body) > maximum:
                raise ValueError(f"IRSA response exceeds the study limit: {name}")
            code = response.code
            content_type = response.headers.get("Content-Type", "").split(";")[0].strip()
    except (TimeoutError, URLError) as exc:
        return dict(probe=name, kind=kind, url=url, transportError=type(exc).__name__)
    with (directory / f"{name}.bin").open("xb") as writer:
        writer.write(body)
    result = dict(probe=name, kind=kind, url=url, status=code, contentType=content_type,
                  readBytes=len(body), sha256=sha256(body).hexdigest())
    if kind == "metadata" and code == 200:
        reader = csv.DictReader(StringIO(body.decode("utf-8-sig")))
        if not {"caltype", "cid"}.issubset(reader.fieldnames or ()):
            result["unexpectedMetadataFormat"] = True
        else:
            rows = list(reader)
            result.update(rows=len(rows), calTypes=sorted({r["caltype"] for r in rows}),
                          containsExactCid28025=any(r["cid"] == "28025" for r in rows))
    if kind == "fitsHeader":
        result["fitsSignature"] = body.startswith(b"SIMPLE  =")
    if kind == "log" and code == 200:
        stem = urlsplit(url).path.split("/")[-1].removesuffix("_sciimlog.txt")
        if f"/{stem}.fits".encode() not in body or b"inpquadimg" not in body:
            raise ValueError("Log provenance differs")
        matches = re.findall(rb"(?m)^inploflat\s*=\s*(\S+)$", body)
        if len(matches) != 1:
            raise ValueError("Missing or repeated low-frequency flat entry")
        result["starflatBasename"] = matches[0].decode("ascii").split("/")[-1]
    return result


def main(directory):
    roster = pinned(ROSTER, PINS["roster"])
    m20 = pinned(Path("O:/BKL046-ZTF-M20-Log-Pipeline-20261207/riscontro.json"), PINS["m20"])
    prior = pinned(Path("O:/BKL046-ZTF-Bias-Flat-Congiunti-20261207/riscontro.json"), PINS["biasFlat"])
    if {r["originalStarflatId"] for r in prior["fields"].values()} != {28025}:
        raise ValueError("Unexpected starflat header ID")
    names = {row["starflatFile"] for row in m20["logStatistics"]["8"].values()}
    if names != {EXPECTED_MAP}:
        raise ValueError(f"Unexpected M20 log roster {names}")
    probes = [
        ("cid-28025", "metadata", query("cid=28025")),
        ("positive-cid", "metadata", query("cid=53428024")),
        ("low-frequency-roster", "metadata", query("ccdid=8 AND qid=1 AND caltype='lownuflat'")),
        ("ccd8-q1-2018-june", "metadata", query("ccdid=8 AND qid=1 AND nightdate>=20180619 AND nightdate<=20180623")),
        ("starflat-fits", "fitsHeader", FILES + "/cal/2017/0101/lownuflat/zr/ccd08/q1/" + EXPECTED_MAP),
        ("positive-fits", "fitsHeader", FILES + "/cal/2018/0619/hifreqflat/zr/ccd08/q1/ztf_20180619_zr_c08_q1_hifreqflat.fits"),
    ]
    for row in roster["inputs"]:
        if row["field"] == "Orion" and row["role"] == "science":
            ref = row["referenceId"]
            leaf = row["path"].replace("_sciimg.fits", "_sciimlog.txt")
            probes.append((f"orion-{ref}", "log", f"{FILES}/sci/{ref[:4]}/{ref[4:8]}/{ref[8:]}/{leaf}"))
    if len(probes) != 10:
        raise ValueError("Unexpected observing scope")
    directory.mkdir()
    with ThreadPoolExecutor(max_workers=3) as pool:
        results = list(pool.map(lambda item: request(item, directory), probes))
    lookup = {row["probe"]: row for row in results}
    if not lookup["positive-cid"].get("rows") or not lookup["positive-fits"].get("fitsSignature"):
        raise ValueError("Positive controls did not pass")
    result = dict(schema="BKL046_ZTF_STARFLAT_ARCHIVE_SCREEN_V1", pins=PINS, cidFromHeaders=28025,
                  expectedCcd08Q1Basename=EXPECTED_MAP, probes=results,
                  exactIndependentFitsRetrieved=False, nativeExecutions=0, scientificClosures=0)
    with (directory / "riscontro.json").open("x", encoding="utf-8", newline="\n") as writer:
        json.dump(result, writer, sort_keys=True, indent=2)
        writer.write("\n")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
