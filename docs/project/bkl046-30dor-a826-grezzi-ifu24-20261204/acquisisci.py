"""Archive the four raw exposures and their calibration association tables."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import sys
from urllib.parse import urlencode, urlsplit
from urllib.request import urlopen
from xml.etree import ElementTree

root, work=map(Path,sys.argv[1:])
links=root/"BKL046-30Dor-A826-origine-e-archivio-20261204"/"datalink-A826.xml"
pin="e8444d7515d87d28f3a6d21bddb81699a6c6eb56a3005c1d38bea7ab7a92822b"
raw=links.read_bytes()
if sha256(raw).hexdigest()!=pin:
    raise ValueError("Pinned ESO DataLink differs")
doc=ElementTree.fromstring(raw)
fields=[x.get("name") for x in doc.findall(".//{*}FIELD")]
rows=[dict(zip(fields,[cell.text for cell in x],strict=True)) for x in doc.findall(".//{*}TR")]
inputs=[]
for row in rows:
    if row["semantics"]!="#progenitor":
        continue
    url=urlsplit(row["access_url"])
    if (url.scheme,url.hostname)!=("https","dataportal.eso.org") or not url.path.startswith("/dataPortal/file/MUSE."):
        raise ValueError("Unrecognized detector input link")
    size=int(row["content_length"])
    if not 250_000_000<size<450_000_000 or size%2880:
        raise ValueError("Unexpected raw FITS size")
    inputs.append(dict(id=url.path.rsplit("/",1)[-1],url=url.geturl(),bytes=size))
if len(inputs)!=4 or len({r["id"] for r in inputs})!=4:
    raise ValueError("Exactly four distinct raw detector objects required")

def acquire(row):
    name=row["id"].replace(":","-")+".fits.fz"
    staging=work/(name+".part")
    finished=work/name
    digest=sha256()
    size=0
    with urlopen(row["url"],timeout=75) as response, staging.open("xb") as target:
        block=response.read(4*1024*1024)
        if not block.startswith(b"SIMPLE  ="):
            raise ValueError(f"{name} is not FITS")
        while block:
            size+=len(block)
            if size>row["bytes"]:
                raise ValueError("Raw exposure exceeds DataLink size")
            digest.update(block)
            target.write(block)
            block=response.read(4*1024*1024)
    if size!=row["bytes"] or finished.exists():
        raise ValueError("Raw exposure truncated or unexpected target")
    staging.rename(finished)
    print(f"{row['id']} archived ({size} bytes)",flush=True)
    return dict(row,name=name,sha256=digest.hexdigest())

def calibrations(row):
    name=row["id"].replace(":","-")+"-calibrations.xml"
    url="https://archive.eso.org/calselector/v1/associations?"+urlencode(
        dict(dp_id=row["id"],mode="Raw2Master",responseformat="votable"))
    with urlopen(url,timeout=45) as response:
        payload=response.read(3_000_001)
    if len(payload)>3_000_000:
        raise ValueError("Calibration association exceeds limit")
    tbl=ElementTree.fromstring(payload)
    if not tbl.tag.endswith("VOTABLE"):
        raise ValueError("Not a calibration association VOTable")
    with (work/name).open("xb") as output:
        output.write(payload)
    return dict(id=row["id"],name=name,url=url,bytes=len(payload),sha256=sha256(payload).hexdigest(),
                rows=len(tbl.findall(".//{*}TR")))

with ThreadPoolExecutor(max_workers=4) as pool:
    cal_futures=[pool.submit(calibrations,r) for r in inputs]
    data_futures=[pool.submit(acquire,r) for r in inputs]
    data=[f.result() for f in data_futures]
    tables=[]
    for row,f in zip(inputs,cal_futures,strict=True):
        try:
            tables.append(f.result())
        except (OSError,ValueError,ElementTree.ParseError) as error:
            tables.append(dict(id=row["id"],error=str(error)))
with (work/"acquisizione.json").open("x",encoding="utf-8",newline="\n") as out:
    print(json.dumps(dict(parentDataLinkSha256=pin,detectorFiles=data,calibrationTables=tables),
                     indent=2,sort_keys=True),file=out)

