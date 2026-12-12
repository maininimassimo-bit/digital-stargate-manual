import hashlib
import io
import json
import re
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

here = Path(__file__).parent
sys.path.insert(0,"O:/BKL046-ACS-WFC-runtime-7.2.0")
from astropy.io import fits

seed = (here / "riscontro.json").read_bytes()
if hashlib.sha256(seed).hexdigest() != "e71e109d129f74cf30413291dc212e40528102c1e41daabda313be09f1ce4fec":
    raise ValueError("Riscontro di catalogo difforme")
rows = json.loads(seed)["catalogueBindings"]
lookup = {}
for row in rows:
    for item in row["publicCandidates"]:
        lookup[item["archiveMd5"]] = item["archiveName"]
take = sys.argv[1:] == ["--acquire"]


def get(item):
    md5, archive_name = item
    if not re.fullmatch(r"[a-f0-9]{32}",md5):
        raise ValueError("MD5 difforme")
    path = here / ("primary-" + md5 + ".fits")
    if take and not path.exists():
        url = f"https://astroarchive.noirlab.edu/api/retrieve/{md5}/?hdus=0"
        with urllib.request.urlopen(url,timeout=30) as reply:
            data = reply.read(1024*1024+1)
        if len(data) > 1024*1024 or not data.startswith(b"SIMPLE  =") or len(data)%2880:
            raise ValueError("Header FITS difforme")
        with path.open("xb") as file:
            file.write(data)
    raw = path.read_bytes()
    with fits.open(io.BytesIO(raw),lazy_load_hdus=False) as image:
        if len(image)!=1 or image[0].header["NAXIS"] != 0:
            raise ValueError("L'estratto non contiene solo l'intestazione primaria")
        primary = image[0].header
        values = {key:primary[key] for key in ("FILENAME","DATE-OBS","PROCTYPE","OBSTYPE","FILTER") if key in primary}
    return md5, {"archiveName":archive_name,"primarySha256":hashlib.sha256(raw).hexdigest(),
                 "primaryHeader":values}


with ThreadPoolExecutor(max_workers=4) as pool:
    headers = dict(pool.map(get,sorted(lookup.items())))
bindings = []
for row in rows:
    stem = row["flatfil"].removesuffix("_23.fits")
    signature = stem.rsplit("_",1)[-1]
    matches, signature_only = [], []
    expected = {stem, stem+"_ci", stem+"_ci.fits", stem+"_ci.fits.fz"}
    for record in row["publicCandidates"]:
        md5 = record["archiveMd5"]
        name = headers[md5]["primaryHeader"].get("FILENAME","")
        if name in expected:
            matches.append(md5)
        elif signature in name:
            signature_only.append(md5)
    bindings.append({"flatfil":row["flatfil"],"visits":row["boundVisits"],
                     "exactPrimaryNameMatches":matches,"signatureOnly":signature_only})
print(json.dumps({"schema":"BKL046_DECAM_INSTCAL_MASTER_HEADER_BINDINGS_V1",
                  "uniqueArchiveProductsChecked":len(headers),"bindings":bindings,"headers":headers,
                  "sciencePixelsRead":False,"scientificClosure":False},indent=2,sort_keys=True))
