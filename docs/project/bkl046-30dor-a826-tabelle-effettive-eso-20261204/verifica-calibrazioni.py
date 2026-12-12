"""Check the exact original names listed for A826 using bounded ESO FITS reads."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys
from urllib.parse import urlsplit
from urllib.request import Request, urlopen
from xml.etree import ElementTree as ET

root, work, runtime, output = map(Path,sys.argv[1:5])
mode = sys.argv[5]
sys.path.insert(0,str(runtime))
from astropy.io import fits

if mode not in ("fetch","replay"):
    raise ValueError("Expected fetch or replay")
source = root/"BKL046-30Dor-A826-grezzi-IFU24-20261204"
raw_manifest = (source/"acquisizione.json").read_bytes()
raw_pin = "3c2f34e1c4465b6d75f3b1ebde34932946fffc910320ba882c8488ee72b19406"
if sha256(raw_manifest).hexdigest()!=raw_pin:
    raise ValueError("Raw manifest changed")
inventory = (work/"riscontro.json").read_bytes()
wanted = {}
for cat, name in json.loads(inventory)["calibrationsWithoutVerifiedLocalNameMatch"]:
    wanted.setdefault(cat,set()).add(name)

def links(path):
    table, = ET.fromstring(path).findall(".//{*}RESOURCE/{*}TABLE")
    fields = [f.attrib["name"] for f in table.findall("{*}FIELD")]
    return [dict(zip(fields,[(v.text or "").strip() for v in node],strict=True))
            for node in table.findall(".//{*}TABLEDATA/{*}TR")]

candidates = {}
for record in json.loads(raw_manifest)["calibrationTables"]:
    doc = (source/record["name"]).read_bytes()
    if sha256(doc).hexdigest()!=record["sha256"]:
        raise ValueError("Association changed")
    for row in links(doc):
        cat, url = row["eso_category"], row["access_url"]
        if cat in wanted:
            size = int(row["content_length"])
            if (cat,url) in candidates and candidates[cat,url]!=size:
                raise ValueError("Association claims inconsistent size")
            candidates[cat,url]=size

def atomic_write(path, data):
    with path.open("xb") as f:
        f.write(data)

def examine(cat_url_size):
    (cat,url), size = cat_url_size
    archive_id = urlsplit(url).path.rsplit("/",1)[-1]
    if urlsplit(url).hostname!="dataportal.eso.org" or not archive_id.startswith("M.MUSE."):
        raise ValueError("Unexpected calibration locator")
    local = work/(archive_id.replace(":","-")+".fits")
    complete = size <= 10_000_000
    if not complete:
        local = local.with_suffix(".hdr")
    limit = size if complete else 460800
    if mode=="fetch" and not local.exists():
        req = Request(url,headers={} if complete else {"Range":f"bytes=0-{limit-1}"})
        with urlopen(req,timeout=45) as f:
            if not complete and f.status==206 and f.headers.get("Content-Range")!=f"bytes 0-{limit-1}/{size}":
                raise ValueError("Wrong served range")
            data = f.read(limit+1 if complete else limit)
    else:
        data = local.read_bytes()
    if len(data)!=limit:
        raise ValueError(f"Truncated or oversized payload: {archive_id}")
    header=fits.Header.fromfile(BytesIO(data),sep="",endcard=True,padding=True)
    name=header["ORIGFILE"]
    exact = name in wanted[cat]
    if mode=="fetch" and not local.exists():
        atomic_write(local,data)
    return dict(category=cat,url=url,archiveID=archive_id,archivedFile=local.name,
                originalName=name,exactRequestedName=exact,fullArtifact=complete,
                availableArchiveBytes=size,verifiedBytes=len(data),sha256=sha256(data).hexdigest())

with ThreadPoolExecutor(max_workers=4) as executor:
    resolved=list(executor.map(examine,sorted(candidates.items())))
matches={(r["category"],r["originalName"]) for r in resolved if r["exactRequestedName"]}
all_names={(k,n) for k,ns in wanted.items() for n in ns}
report=dict(schema="BKL046_30DOR_ORIGINAL_CALIBRATION_RECOVERY_A826_V1",
            rawManifestSha256=raw_pin,inputInventorySha256=sha256(inventory).hexdigest(),
            candidateFiles=resolved,exactNamesLocated=sorted(matches),
            namesStillUnmatched=sorted(all_names-matches),nativeExecutions=0,scientificClosures=0)
with output.open("x", encoding="utf-8",newline="\n") as f:
    print(json.dumps(report,indent=2,sort_keys=True,allow_nan=False),file=f)
