import hashlib
import json
import re
import sys
import urllib.request
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
from pathlib import Path

here = Path(__file__).parent
sys.path.insert(0, "O:/BKL046-ACS-WFC-runtime-7.2.0")
from astropy.io import fits

root = here.parent / "BKL046-DECam-bordi-holdout-FITS-v519"
receipt = (root / "acquisizione.json").read_bytes()
sha = lambda data: hashlib.sha256(data).hexdigest()
if sha(receipt) != "95be935b891b20aaa8f2c5ed5d400be6490ab5590ea91d4e60620ef389efeafe":
    raise ValueError("Ricevuta InstCal difforme")
rows = []
by_name = defaultdict(list)
for visit, products in json.loads(receipt)["visits"].items():
    meta = products["sci"]
    path = root / meta["file"]
    with path.open("rb") as file:
        if hashlib.file_digest(file,"sha256").hexdigest() != meta["sha256"]:
            raise ValueError("FITS InstCal difforme")
    with fits.open(path, lazy_load_hdus=True) as image:
        if image["S12"].header["CCDNUM"] != 23:
            raise ValueError("CCD difforme")
        hdr = image["S12"].header
        record = {"visit": visit, "fitsSha256": meta["sha256"],
                  "flatfil": hdr["FLATFIL"], "starfil": hdr["STARFIL"],
                  "flatNormBThenA": [hdr["FLATMEDB"], hdr["FLATMEDA"]]}
    if not re.fullmatch(r"[A-Za-z0-9_-]+_23\.fits", record["flatfil"]):
        raise ValueError("Nome flat difforme")
    rows.append(record)
    by_name[record["flatfil"]].append(visit)

take = sys.argv[1:] == ["--acquire"]
common = [["instrument","decam"], ["proc_type","mastercal"], ["prod_type","image"], ["obs_type","dome flat"],
          ["ifilter","r DECam SDSS c0002 6415.0 1480.0"]]
fields = ["md5sum","archive_filename","original_filename","dateobs_center","release_date","proposal"]
url = "https://astroarchive.noirlab.edu/api/adv_search/find/?rectype=file&limit=250"


def read_catalogue(label, extra):
    query = {"search": common + extra,"outfields": fields}
    path = here / (label + ".reply.json")
    if take and not path.exists():
        req = urllib.request.Request(url, data=json.dumps(query,sort_keys=True).encode(),
                                     headers={"Content-Type":"application/json"})
        with urllib.request.urlopen(req,timeout=25) as response:
            payload = response.read(2*1024*1024+1)
        if len(payload) > 2*1024*1024:
            raise ValueError("Risposta sopra limite")
        with path.open("xb") as file:
            file.write(payload)
    payload = path.read_bytes()
    result = json.loads(payload)
    if result[0]["PARAMETERS"]["json_payload"] != query or len(result) > 250:
        raise ValueError("Risposta difforme o troncata")
    return sha(payload), result[1:]


def find(item):
    filename, visits = item
    stem = filename.removesuffix("_23.fits")
    matched = re.search(r"2021\d{4}", stem)
    date = datetime.strptime(matched[0], "%Y%m%d")
    dates = [(date + timedelta(days=offset)).isoformat() for offset in (-4, 5)]
    digest, catalog = read_catalogue(stem + "-date", [["dateobs_center", *dates]])
    folded = {name.casefold() for name in (filename, filename+".fz", stem+".fits", stem+".fits.fz")}
    possible = []
    exact = []
    for row in catalog:
        if not row["release_date"] or str(row["release_date"])[:10] > "2026-12-02":
            continue
        brief = {"archiveName": Path(row["archive_filename"]).name,
                 "originalName": Path(row["original_filename"]).name if row["original_filename"] else None,
                 "archiveMd5": row["md5sum"], "date": row["dateobs_center"]}
        possible.append(brief)
        if any(name and name.casefold() in folded for name in (brief["archiveName"],brief["originalName"])):
            exact.append(brief)
    return {"flatfil":filename,"boundVisits":sorted(visits),"dateWindow":dates,"replySha256":digest,
            "publicCandidates":possible,"exactNameMatches":exact}


with ThreadPoolExecutor(max_workers=3) as pool:
    records = list(pool.map(find, sorted(by_name.items())))
print(json.dumps({"schema":"BKL046_DECAM_INSTCAL_FLAT_PROVENANCE_V1","scienceHeaders":rows,
                  "catalogueBindings":records,"scientificClosure":False},indent=2,sort_keys=True))
