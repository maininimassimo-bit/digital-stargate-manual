import hashlib
import json
import sys
import urllib.request
from pathlib import Path

here=Path(__file__).parent
root=here.parent
sys.path.insert(0,"O:/BKL046-ACS-WFC-runtime-7.2.0")
import numpy as np
from astropy.io import fits
from astropy.wcs import FITSFixedWarning,WCS
import warnings

sha=lambda b:hashlib.sha256(b).hexdigest()
raw=(here/"riscontro-geometria.json").read_bytes()
if sha(raw)!="d7f7132e5f40d0062c3037ed89b1b45bae84b3c72945a6105257c7024402a2ec":
    raise ValueError("Selezione geometrica difforme")
rows=json.loads(raw)["selected"]
if len(rows)!=3 or len({r["proposal"] for r in rows})!=3:
    raise ValueError("Copertura selezione difforme")
take=sys.argv[1:]==["--acquire"]
base="https://astroarchive.noirlab.edu"
def evaluate(entry):
    chip,short_hdu=entry["chip"],entry["shortHdu"]
    folder=here/entry["archiveMd5"]
    folder.mkdir(exist_ok=True)
    filename=entry["archiveName"].replace("_ooi_","_ood_")
    query={"search":[["instrument","decam"],["proc_type","instcal"],["prod_type","dqmask"],
                     ["archive_filename",filename,"iendswith"],["hdu:EXTNAME",chip]],
           "outfields":["md5sum","hdu:hdu_idx","archive_filename","hdu:EXTNAME","exposure"]}
    def retrieve(path, request, cap):
        if take and not path.exists():
            with urllib.request.urlopen(request,timeout=40) as reply:
                data=reply.read(cap+1)
            if not data or len(data)>cap:
                raise ValueError("Risposta assente o sopra limite")
            with path.open("xb") as file:
                file.write(data)
        return path.read_bytes()
    req=urllib.request.Request(base+"/api/adv_search/find/?rectype=hdu&limit=5",
        data=json.dumps(query,sort_keys=True).encode(),headers={"Content-Type":"application/json"})
    dq_meta=retrieve(folder/"short-dq.reply.json",req,256*1024)
    answer=json.loads(dq_meta)
    if answer[0]["PARAMETERS"]["json_payload"]!=query:
        raise ValueError("Richiesta maschera difforme")
    dq,=(row for row in answer[1:] if Path(row["archive_filename"]).name==filename
         and row["hdu:EXTNAME"]==chip and row["exposure"]==52)
    short_paths={}
    details={}
    for role,md5,index in (("sci",entry["archiveMd5"],short_hdu),("dq",dq["md5sum"],dq["hdu:hdu_idx"])):
        path=folder/f"short-{chip}-{role}.fits"
        raw=retrieve(path,f"{base}/api/retrieve/{md5}/?hdus=0,{1+int(index)}",32*1024*1024)
        if not raw.startswith(b"SIMPLE  =") or len(raw)%2880:
            raise ValueError("FITS incompleto")
        short_paths[role]=path
        details[role]={"sha256":sha(raw),"bytes":len(raw),"sourceArchiveMd5":md5}
    def wcs(header):
        with warnings.catch_warnings():
            warnings.filterwarnings("ignore",category=FITSFixedWarning)
            return WCS(header,naxis=2)
    identity=("DATE-OBS","EXPNUM","EXPTIME","OBSID","FILTER")
    with fits.open(short_paths["sci"],memmap=False) as image,fits.open(short_paths["dq"],memmap=False) as mask:
        if any(image[0].header[k]!=mask[0].header[k] for k in identity) or image[0].header["EXPTIME"]!=52:
            raise ValueError("Identita posa breve difforme")
        target=wcs(image[chip].header)
        shortdq=np.array(mask[chip].data)
        if image[chip].data.shape!=shortdq.shape:
            raise ValueError("Geometria SCI/DQ difforme")
    obs=root/"BKL046-DECam-bordi-holdout-FITS-v519"
    receipt=(obs/"acquisizione.json").read_bytes()
    if sha(receipt)!="95be935b891b20aaa8f2c5ed5d400be6490ab5590ea91d4e60620ef389efeafe":
        raise ValueError("Ricevuta pose lunghe difforme")
    longs=json.loads(receipt)["visits"]
    scores=[]
    for candidate in entry["overlap"]:
        visit=candidate["longVisit"]
        paths=[]
        for role in ("sci","dq"):
            record=longs[visit][role]
            p=obs/record["file"]
            if sha(p.read_bytes())!=record["sha256"]:
                raise ValueError("FITS lungo difforme")
            paths.append(p)
        with fits.open(paths[0],memmap=False) as image,fits.open(paths[1],memmap=False) as mask:
            y,x=np.nonzero(mask["S12"].data==3)
            height,width=mask["S12"].data.shape
            dx=np.minimum(x,width-1-x)
            dy=np.minimum(y,height-1-y)
            dist=np.minimum(dx,dy)
            allowed=(dist>=256)|((dist>=16)&(dist<64)&~((dx<96)&(dy<96)))
            coordinates=wcs(image["S12"].header).pixel_to_world_values(x[allowed],y[allowed])
        xx,yy=target.world_to_pixel_values(*coordinates)
        h,w=shortdq.shape
        valid=np.isfinite(xx)&np.isfinite(yy)&(xx>=32)&(yy>=32)&(xx<w-32)&(yy<h-32)
        xx=np.rint(xx[valid]).astype(int)
        yy=np.rint(yy[valid]).astype(int)
        cats,counts=np.unique(shortdq[yy,xx],return_counts=True)
        clean={}
        for radius in (3,8,16):
            a,b=np.indices((2*radius+1,2*radius+1))-radius
            disk=a*a+b*b<=radius*radius
            clean[str(radius)]=sum(bool((shortdq[j+a[disk],i+b[disk]]==0).all())
                                   for i,j in zip(xx,yy,strict=True))

        scores.append({"longVisit":visit,"mappedLongDq3Pixels":int(valid.sum()),
                       "allDqZeroDisks":clean,"shortMatchedPixelDqCounts":{str(int(k)):int(v) for k,v in zip(cats,counts,strict=True)}})

    return {"archiveName":entry["archiveName"],"archiveMd5":entry["archiveMd5"],
            "proposal":entry["proposal"],"chip":chip,"shortProducts":details,"overlap":scores}

from concurrent.futures import ThreadPoolExecutor
with ThreadPoolExecutor(max_workers=3) as pool:
    results=list(pool.map(evaluate,rows))
print(json.dumps({"schema":"BKL046_DECAM_52S_HDR_EXACT_FOOTPRINT_V1",
                  "shortExposureSeconds":52,"results":results,
                  "fluxRecoveryMeasured":False,"scientificClosure":False},indent=2,sort_keys=True))
