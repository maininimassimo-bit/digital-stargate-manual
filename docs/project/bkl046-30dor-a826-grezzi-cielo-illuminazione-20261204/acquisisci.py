"""Acquire only the sky and lamp exposure assigned in the archived A826 SOF."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import file_digest,sha256
import json
from pathlib import Path
import re
import sys
from urllib.parse import urlencode,urlsplit
from urllib.request import Request,urlopen
from xml.etree import ElementTree as ET

root, work, runtime, output = map(Path,sys.argv[1:5])
mode = sys.argv[5]
sys.path.insert(0,str(runtime))
from astropy.io import fits

log_pin="c2caec4efa2dd221b70891f1b3b0bd3e234b4c96b74d2f5f64e62d29a75a1b39"
log_path=root/"BKL046-30Dor-A826-origine-e-archivio-20261204"/"pipeline-A826.log"
log_data=log_path.read_bytes()
if sha256(log_data).hexdigest()!=log_pin or mode not in ("fetch","replay"):
    raise ValueError("Pinned log or mode changed")
log=log_data.decode()
identifier_pattern=r"MUSE\.\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d\.\d{3}"
sofs=re.findall(r"^\[([^]]+)\] SOF_CONTENT\s+\S+/("+identifier_pattern+r")\.fits\s+(SKY|ILLUM)\s+RAW\s*$",log,re.M)
requests=sorted({(kind, ident) for _,ident,kind in sofs})
if len(sofs)!=6 or len(requests)!=2 or {kind for kind,_ in requests}!={"ILLUM","SKY"}:
    raise ValueError("Unexpected raw sky or lamp assignments")
sky_id,=[ident for _,ident,role in sofs if role=="SKY"]
sky_products=re.findall(r"^\[([^]]+)\] SOF_CONTENT\s+\S+/(r\."+sky_id+r"_sky_000[12]\.fits)\s+(SKY_LINES|SKY_CONTINUUM)\s+CALIB\s*$",log,re.M)
if len(sky_products)!=16:
    raise ValueError("Unexpected derived sky references")

def inspect_item(pair):
    kind, ident = pair
    leaf=ident.replace(":","-")
    query="https://archive.eso.org/datalink/links?"+urlencode({"ID":"ivo://eso.org/ID?"+ident})
    link_file=work/(leaf+".xml")
    if mode=="fetch" and not link_file.exists():
        with urlopen(query,timeout=30) as reply:
            doc=reply.read(500001)
        if len(doc)>500000:
            raise ValueError("DataLink response exceeds limit")
        with link_file.open("xb") as f:
            f.write(doc)
    else:
        doc=link_file.read_bytes()
    table,=[n for n in ET.fromstring(doc).findall(".//{*}RESOURCE/{*}TABLE")
            if n.find(".//{*}TABLEDATA") is not None]
    fields=[node.attrib["name"] for node in table.findall("{*}FIELD")]
    rows=[dict(zip(fields,[(e.text or "").strip() for e in row],strict=True))
          for row in table.findall(".//{*}TABLEDATA/{*}TR")]
    item,=[r for r in rows if r["semantics"]=="#this"]
    uri=item["access_url"]
    parsed=urlsplit(uri)
    if (item["ID"]!="ivo://eso.org/ID?"+ident or parsed.hostname!="dataportal.eso.org"
            or parsed.path.rsplit("/",1)[-1]!=ident):
        raise ValueError("DataLink source identity differs")
    expected=int(item["content_length"])
    if not 100_000_000 < expected < 900_000_000:
        raise ValueError("Unexpected raw file size")
    file=work/(leaf+".fits.fz")
    if mode=="fetch" and not file.exists():
        stage=file.with_suffix(".part")
        req=Request(uri,headers={"Accept-Encoding":"identity"})
        with urlopen(req,timeout=60) as reply, stage.open("xb") as target:
            if reply.status!=200 or int(reply.headers.get("Content-Length",0))!=expected:
                raise ValueError("Raw download size differs")
            size=0
            next_mark=100*1024*1024
            while block:=reply.read(4*1024*1024):
                size+=len(block)
                if size>expected:
                    raise ValueError("Raw download exceeded expected length")
                target.write(block)
                if size>=next_mark:
                    print(f"{kind} {size}/{expected}",flush=True)
                    next_mark+=100*1024*1024
        if stage.stat().st_size!=expected:
            raise ValueError("Truncated raw")
        stage.rename(file)
    if file.stat().st_size!=expected:
        raise ValueError("Archived raw size differs")
    with file.open("rb") as f:
        digest=file_digest(f,"sha256").hexdigest()
    with fits.open(file,memmap=True) as hdus:
        h=hdus[0].header
        raw_identity=h["ARCFILE"]
        if not raw_identity.startswith(ident+".fits") or h["INSTRUME"]!="MUSE":
            raise ValueError("Unexpected raw FITS identity")
        detectors=[hdu for hdu in hdus[1:] if re.fullmatch(r"CHAN\d\d",hdu.name)]
        shape=[list(hdu.shape) for hdu in detectors]
        if sorted(hdu.name for hdu in detectors)!=[f"CHAN{k:02}" for k in range(1,25)] or any(s!=[4240,4224] for s in shape):
            raise ValueError("Unexpected geometry of raw extensions")
        auxiliary=sorted(hdu.name for hdu in hdus[1:] if hdu not in detectors)
        if auxiliary!=(["SGS_CUBE","SGS_DATA","SGS_IMG"] if kind=="SKY" else []):
            raise ValueError("Unexpected auxiliary raw data")
        header={key:h[key] for key in ("DATE-OBS","EXPTIME","ESO DPR CATG","ESO DPR TYPE","ESO DPR TECH","ESO INS MODE")}
        role_expected=("SKY",300.0,"WFM-NOAO-E") if kind=="SKY" else ("FLAT,LAMP,ILLUM",.4,"WFM-NOAO-N")
        if (header["ESO DPR TYPE"],header["EXPTIME"],header["ESO INS MODE"])!=role_expected:
            raise ValueError("Unexpected exposure mode")
    return dict(raw=ident,role=kind,arcfile=raw_identity,file=file.name,sha256=digest,bytes=expected,
                archiveUrl=uri,dataLinkSha256=sha256(doc).hexdigest(),detectors=24,rawShape=shape[0],
                header=header,auxiliaryExtensions=auxiliary,sofBlocks=[block for block,this,role in sofs if (this,role)==(ident,kind)])

with ThreadPoolExecutor(max_workers=2) as pool:
    records=list(pool.map(inspect_item,requests))
report=dict(schema="BKL046_A826_EXACT_SKY_ILLUM_RAW_V1",pipelineLogSha256=log_pin,
            records=records,derivedSkyReferences=sky_products,
            derivedSkyRecovered=False,nativeExecutions=0,scientificClosures=0)
with output.open("x", encoding="utf-8",newline="\n") as f:
    print(json.dumps(report,indent=2,sort_keys=True,allow_nan=False),file=f)
