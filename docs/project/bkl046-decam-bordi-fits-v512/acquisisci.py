"""Acquire only primary headers and CCD S12 for the four frozen visits."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import file_digest,sha256
import json
from pathlib import Path
import re
import sys
from urllib.request import Request,urlopen

sys.path.insert(0,"O:/BKL046-ACS-WFC-runtime-7.2.0")
from astropy.io import fits

here=Path(__file__).parent
prior=here.parent/"BKL046-DECam-bordi-archivio-v511"
seal=(prior/"selezione.json").read_bytes()
assert sha256(seal).hexdigest()=="4c80945672038fd5ae229e83d6307f0f7f159ada70693eec132218a52fca8ed9"
plan=json.loads(seal)
rows_raw=(prior/"s12.reply.json").read_bytes()
assert sha256(rows_raw).hexdigest()==plan["hduReplySha256"]
history={x["md5sum"]:x for x in json.loads(rows_raw)[1:]}
base="https://astroarchive.noirlab.edu"
finding=base+"/api/adv_search/find/?rectype=hdu&limit=5"
identity=("DATE-OBS","EXPNUM","EXPTIME","FILTER","OBSID","PLVER","PROCTYPE")
header={"Content-Type":"application/json","User-Agent":"DigitalStarGate/BKL046"}
digest=lambda raw:sha256(raw).hexdigest()
encode=lambda row:(json.dumps(row,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()

def hashed(path):
    with path.open("rb") as f:
        return file_digest(f,"sha256").hexdigest()

def keep(path,raw):
    if path.exists():
        assert path.read_bytes()==raw
    else:
        with path.open("xb") as f:
            f.write(raw)

def product(visit,selected,mode):
    img=history[selected]
    source_filename=Path(img["archive_filename"]).name
    assert re.fullmatch(visit+r"_ooi_r_v[0-9]+\.fits\.fz",source_filename)
    filename=source_filename.replace("_ooi_","_ood_")
    q={"outfields":["archive_filename","md5sum","hdu:hdu_idx","hdu:EXTNAME","hdu:CCDNUM",
                    "hdu:NAXIS1","hdu:NAXIS2","prod_type","exposure","dateobs_center","release_date"],
       "search":[["instrument","decam"],["proc_type","instcal"],["prod_type","dqmask"],
                 ["archive_filename",filename,"icontains"],["hdu:EXTNAME","S12"]]}
    raw=encode(q)
    keep(here/(visit+"-dq.request.json"),raw)
    reply=here/(visit+"-dq.reply.json")
    if mode=="capture" and not reply.exists():
        req=Request(finding,data=raw,headers=header)
        with urlopen(req,timeout=40) as f:
            keep(reply,f.read(200000))
    match=[r for r in json.loads(reply.read_bytes())[1:] if Path(r["archive_filename"]).name==filename]
    assert len(match)==1
    dq=match[0]
    assert dq["prod_type"]=="dqmask" and dq["dateobs_center"]==img["dateobs_center"]
    assert dq["release_date"]<="2026-12-02" and dq["exposure"]==55
    return {"sci":img,"dq":dq}

def read_product(visit,role,row,mode):
    md5=row["md5sum"]
    idx=1+int(row["hdu:hdu_idx"])
    assert re.fullmatch(r"[a-f0-9]{32}",md5)
    assert row["hdu:EXTNAME"]=="S12" and int(row["hdu:CCDNUM"])==23
    url=base+f"/api/retrieve/{md5}/?hdus=0,{idx}"
    target=here/f"{visit}-{role}.fits"
    if mode=="capture" and not target.exists():
        part=target.with_suffix(".partial")
        with urlopen(Request(url,headers={"User-Agent":header["User-Agent"]}),timeout=60) as source, part.open("xb") as out:
            count=0
            while chunk:=source.read(1024**2):
                if not count:
                    assert chunk.startswith(b"SIMPLE  =")
                count+=len(chunk)
                assert count<=32*1024**2
                out.write(chunk)
        assert count>0 and count%2880==0
        part.rename(target)
    with fits.open(target,memmap=True) as f:
        assert len(f)==2 and f[1].name=="S12"
        chip=f[1].header
        assert int(chip["CCDNUM"])==23 and (chip["NAXIS1"],chip["NAXIS2"])==(2046,4094)
        head=f[0].header
        assert head["FILTER"].split()[0]=="r" and head["EXPTIME"]==55 and head["PROCTYPE"]=="InstCal"
        ident={k:head[k] for k in identity}
    return {"file":target.name,"bytes":target.stat().st_size,"sha256":hashed(target),
            "sourceArchiveMd5":md5,"requestedHdus":[0,idx],"identity":ident}

def capture(item):
    visit,known=item
    meta=product(visit,known,mode)
    parts={role:read_product(visit,role,row,mode) for role,row in meta.items()}
    assert parts["sci"]["identity"]==parts["dq"]["identity"]
    return visit,parts

mode,output=sys.argv[1:]
assert mode in ("capture","replay")
visits=sorted((pair[f"{key}Visit"],pair[f"{key}ScienceMd5"]) for pair in plan["selectedPairs"]
              for key in ("reference","target"))
assert len({visit for visit,_ in visits})==4
with ThreadPoolExecutor(max_workers=2) as pool:
    records=dict(pool.map(capture,visits))
r={"schema":"BKL046_DECAM_S12_ARCHIVE_EDGE_ACQUISITION_V1","selectionSha256":digest(seal),"visits":records,
   "nativeStarted":False,"scientificClosure":False}
keep(here/output,encode(r))
print(json.dumps({"visits":len(records),"extracts":sum(len(v) for v in records.values()),
                  "bytes":sum(p["bytes"] for v in records.values() for p in v.values())}))