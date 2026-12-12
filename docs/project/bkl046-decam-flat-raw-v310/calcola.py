from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import re
import os
import sys
import warnings

ROOT=Path(__file__).parent
os.environ["OPENBLAS_NUM_THREADS"]="1"
sys.path.insert(0,"O:/BKL046-ACS-WFC-runtime-7.2.0")
import numpy as np
from astropy.io import fits

def require(test,reason):
    if not test:
        raise ValueError(reason)

def pinned(path,pin):
    data=path.read_bytes()
    require(sha256(data).hexdigest()==pin,f"Pin differs: {path}")
    return data

def section(value):
    m=re.fullmatch(r"\[(\d+):(\d+),(\d+):(\d+)\]",value)
    require(m is not None,f"Unsupported FITS section {value!r}")
    return tuple(map(int,m.groups()))

def normalized(values):
    v=np.asarray(values,dtype=float).ravel()
    lo,hi=np.percentile(v,[1,99])
    v=np.clip(v,lo,hi)
    v-=np.mean(v)
    norm=np.linalg.norm(v)
    require(norm>0,"Empty feature variance")
    return v/norm

def lap(a):
    return 4*a[1:-1,1:-1]-a[1:-1,:-2]-a[1:-1,2:]-a[:-2,1:-1]-a[2:,1:-1]

def rank(active,margin,regions,patterns):
    candidates=[]
    for flip_x,flip_y in product((False,True),repeat=2):
        orient=active[::-1 if flip_y else 1,::-1 if flip_x else 1]
        filtered=lap(orient)
        templates={}
        for band,patch_list in enumerate(regions):
            for idx,(y,x) in enumerate(patch_list):
                for dy,dx in product(range(margin[0]+1),range(margin[1]+1)):
                    pattern=normalized(filtered[y+dy:y+dy+128,x+dx:x+dx+128])
                    templates.setdefault((dy,dx,band),[]).append(float(np.sum(pattern*patterns[band][idx])))
        for dy,dx in product(range(margin[0]+1),range(margin[1]+1)):
            scores=[float(np.mean(templates[(dy,dx,band)])) for band in range(len(regions))]
            candidates.append({"dx":dx,"dy":dy,"flipX":flip_x,"flipY":flip_y,"scoreByBand":scores})
    ranked=[sorted(candidates,key=lambda r:r["scoreByBand"][i],reverse=True)[:2] for i in range(len(regions))]
    top=[{"best":b,"next":s,"margin":b["scoreByBand"][i]-s["scoreByBand"][i]} for i,(b,s) in enumerate(ranked)]
    return candidates,top

plan=json.loads(pinned(ROOT/"protocollo.json","6f77c900dface176a8ebdafb76f4bd2eeaf2c8945b9afefd0e065d2ffe19155e"))
receipt=json.loads(pinned(ROOT/"acquisizione.json","884380b5cbe8cfe1ffa4c8915740d0f20f3127d9ae55e83c2df4df82a87f9d84"))
ids={"early":"3415d5e1369c418465223678b6a453e0","late":"fe4caed41019ff9c547eb49854222ce4"}
origin=json.loads(pinned(ROOT/"fuente.reply.json",receipt["fuente.reply.json"]))
request=json.loads(pinned(ROOT/"fuente.request.json",receipt["fuente.request.json"]))
require(origin[0]["PARAMETERS"]["json_payload"]==request,"Raw archive query echo differs")
raw_candidates=sorted((r["dateobs_center"],r["md5sum"]) for r in origin[1:] if r["proc_type"]=="raw"
                      and r["obs_type"]=="dome flat" and r["prod_type"]=="image")
require(len(raw_candidates)==4 and (raw_candidates[0][1],raw_candidates[-1][1])==(ids["early"],ids["late"]),"Pinned candidate selection differs")
master_path=Path("O:/BKL046-DECam-flat-provenienza-v308/m83-S12.fits")
pinned(master_path,plan["masterSubsetSha256"])
with fits.open(master_path,memmap=False) as f:
    flat=f["S12"].data.astype(float)
    geometry={key:f["S12"].header[key] for key in ("DETECTOR","DETSEC","CCDNUM")}
require(geometry["CCDNUM"]==23,"Unexpected master CCD")
dh=lap(flat)
regions=[[(y,x) for x in (128,512,1280,1664)] for y in (512,2816)]
patterns=[[normalized(dh[y:y+128,x:x+128]) for y,x in patches] for patches in regions]
results={}
for label,identifier in ids.items():
    hdu_items=json.loads(pinned(ROOT/(label+".hdu.reply.json"),receipt[label+".hdu.reply.json"]))
    hdu,=[a for a in hdu_items[1:] if a["hdu:EXTNAME"]=="S12"]
    require(hdu["md5sum"]==identifier and hdu["hdu:CCDNUM"]==23 and hdu["hdu:hdu_idx"]==20,"HDU metadata differs")
    path=ROOT/(label+"-S12.fits")
    pinned(path,receipt[path.name])
    require(path.stat().st_size%2880==0,"Truncated FITS record")
    with fits.open(path,memmap=False,disable_image_compression=True) as stored:
        checksums=[{"checksum":v.verify_checksum(),"datasum":v.verify_datasum()} for v in stored]
        require(all(v["datasum"]!=0 for v in checksums),"Stored FITS data checksum differs")
    with warnings.catch_warnings():
        warnings.filterwarnings("error",message="File may have been truncated.*")
        with fits.open(path,memmap=False) as f:
            require(len(f)==2 and f[1].name=="S12","Raw FITS HDU differs")
            h=f[1].header
            require({key:h[key] for key in geometry}==geometry,"Detector geometry differs")
            require(f[0].header["OBSTYPE"]=="dome flat" and f[0].header["FILTER"]=="r DECam SDSS c0002 6415.0 1480.0","Wrong raw exposure")
            sec=h["DATASEC"]
            x0,x1,y0,y1=section(sec)
            raw=f[1].data
            require(raw.shape==(hdu["hdu:NAXIS2"],hdu["hdu:NAXIS1"]),"Raw CCD shape differs")
            require(1<=x0<=x1<=raw.shape[1] and 1<=y0<=y1<=raw.shape[0],"Bad DATASEC")
            active=raw[y0-1:y1,x0-1:x1].astype(float)
    margin=(active.shape[0]-flat.shape[0],active.shape[1]-flat.shape[1])
    require(margin==(8,8),f"Unexpected native active shape {active.shape}")
    candidates,top=rank(active,margin,regions,patterns)
    results[label]={"archiveMd5":identifier,"sourceSha256":receipt[path.name],"checksums":checksums,
                    "dataSec":sec,"tests":len(candidates),"topByBand":top,"candidates":candidates}
positions={(v["best"]["dx"],v["best"]["dy"],v["best"]["flipX"],v["best"]["flipY"])
           for r in results.values() for v in r["topByBand"]}
supported=(len(positions)==1 and all(v["margin"]>=.04 and v["best"]["scoreByBand"][i]>=.15
          for r in results.values() for i,v in enumerate(r["topByBand"])))
report={"schema":plan["schema"], "masterToRawPlacementSupported":supported,
        "placementDxDyFlipXFlipY":list(next(iter(positions))) if supported else None,
        "results":results,"instcalFlatApplied":False,"scientificClosures":0}
with (ROOT / sys.argv[1]).open("x", encoding="utf-8", newline="\n") as out:
    out.write(json.dumps(report,indent=2,sort_keys=True,allow_nan=False)+"\n")
