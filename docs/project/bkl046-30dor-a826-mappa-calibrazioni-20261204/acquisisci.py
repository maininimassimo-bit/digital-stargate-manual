"""Resolve the calibration names in the A826 log against ESO archive objects."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import re
import sys
import tarfile
from urllib.parse import urlsplit
from urllib.request import urlopen
from xml.etree import ElementTree

root,work,runtime=map(Path,sys.argv[1:])
sys.path.insert(0,str(runtime))
from astropy.io import fits

raw_dir=root/"BKL046-30Dor-A826-grezzi-IFU24-20261204"
log_file=root/"BKL046-30Dor-A826-origine-e-archivio-20261204"/"pipeline-A826.log"
pins={"log":"c2caec4efa2dd221b70891f1b3b0bd3e234b4c96b74d2f5f64e62d29a75a1b39",
      "rawManifest":"3c2f34e1c4465b6d75f3b1ebde34932946fffc910320ba882c8488ee72b19406"}
categories=("GEOMETRY_TABLE","ASTROMETRY_WCS","TRACE_TABLE","WAVECAL_TABLE")
def checked(path,pin):
    data=path.read_bytes()
    if sha256(data).hexdigest()!=pin:
        raise ValueError(f"Pin differs: {path.name}")
    return data

historic={key:set() for key in categories}
log=checked(log_file,pins["log"]).decode()
for leaf,key in re.findall(r"SOF_CONTENT\s+\S*/([^/\s]+\.fits)\s+([A-Z_]+)\s+CALIB",log):
    if key in historic:
        historic[key].add(leaf)
if any(len(v)!=1 for v in historic.values()):
    raise ValueError("Historical calibration categories were not unique")
historic={key:next(iter(value)) for key,value in historic.items()}
manifest=json.loads(checked(raw_dir/"acquisizione.json",pins["rawManifest"]))
associations={}
for tab in manifest["calibrationTables"]:
    doc=ElementTree.fromstring(checked(raw_dir/tab["name"],tab["sha256"]))
    fields=[x.get("name") for x in doc.findall(".//{*}FIELD")]
    rows=[dict(zip(fields,[cell.text for cell in x],strict=True)) for x in doc.findall(".//{*}TR")]
    selected=[(x["eso_category"],x["access_url"],int(x["content_length"])) for x in rows
              if x["semantics"]=="#calibration" and x["eso_category"] in categories]
    if len(selected)!=len(categories) or set(x[0] for x in selected)!=set(categories):
        raise ValueError("Calibration categories were not unique for a raw input")
    associations[tab["id"]]=sorted(selected)
groups=list(associations.values())
if any(x!=groups[0] for x in groups):
    raise ValueError("CalSelector returns different inputs for the four raws")

def download(row):
    name,url,size=row
    host=urlsplit(url)
    if host.scheme!="https" or host.hostname!="dataportal.eso.org" or not 1<=size<=4_000_000:
        raise ValueError("Unexpected calibration product")
    with urlopen(url,timeout=40) as response:
        payload=response.read(size+1)
    if len(payload)!=size or not payload.startswith(b"SIMPLE  ="):
        raise ValueError("Incomplete calibration FITS")
    with (work/(name+"-calselector.fits")).open("xb") as f:
        f.write(payload)
    return name,describe(payload,url,name,historic[name])

def describe(payload,source,key,original):
    with fits.open(BytesIO(payload),memmap=False) as file:
        h=file[0].header
        tag=h.get("ESO PRO CATG")
        if tag!=key:
            raise ValueError(f"Wrong calibration type {tag!r} for {key}")
        orig=h.get("ORIGFILE")
        ext=[dict(name=x.name,rows=int(x.header.get("NAXIS2",0)),columns=x.columns.names)
             for x in file[1:] if hasattr(x,"columns")]
        return dict(source=source,sha256=sha256(payload).hexdigest(),archiveName=h.get("ARCFILE"),
                    originalName=orig,date=h.get("DATE"),dateObs=h.get("DATE-OBS"),expectedLogName=original,
                    originalNameMatches=orig==original,extensions=ext)

url="https://ftp.eso.org/pub/dfs/pipelines/muse/muse-calib-legacy-2016-03-15.tar.gz"
with ThreadPoolExecutor(max_workers=4) as pool:
    suggested=dict(pool.map(download,groups[0]))
with urlopen(url,timeout=45) as response:
    payload=response.read(12_000_001)
if len(payload)>12_000_000:
    raise ValueError("Legacy calibration bundle exceeds scope")
with (work/"muse-calib-legacy-2016-03-15.tar.gz").open("xb") as f:
    f.write(payload)
legacy={}
members={"GEOMETRY_TABLE":"geometry_table_wfm_comm2b.fits","ASTROMETRY_WCS":"astrometry_wcs_wfm_comm2b.fits"}
with tarfile.open(fileobj=BytesIO(payload),mode="r:gz") as bundle:
    for key,leaf in members.items():
        candidates=[m for m in bundle.getmembers() if m.isfile() and Path(m.name).name==leaf]
        if len(candidates)!=1 or candidates[0].size>1_000_000:
            raise ValueError("Historical calibration member is missing or ambiguous")
        with bundle.extractfile(candidates[0]) as member:
            data=member.read()
        legacy[key]=describe(data,url,key,historic[key])
        with (work/(key+"-legacy.fits")).open("xb") as f:
            f.write(data)
report=dict(schema="BKL046_30DOR_IFU24_CALIBRATION_RESOLUTION_V1",pins=pins,originalCategories=historic,
            archiveSuggested=suggested,legacyBundle=dict(url=url,sha256=sha256(payload).hexdigest(),members=legacy),
            sameSuggestedProductsAcrossExposures=True,coordinateMappingVerified=False,
            nativeExecutions=0,scientificClosures=0)
with (work/"riscontro.json").open("x",encoding="utf-8",newline="\n") as f:
    print(json.dumps(report,indent=2,sort_keys=True,allow_nan=False),file=f)
