import hashlib
import json
import re
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

here=Path(__file__).parent
root=here.parent
sys.path.insert(0,"O:/BKL046-ACS-WFC-runtime-7.2.0")
import numpy as np
from astropy.io import fits
from astropy.wcs import FITSFixedWarning,WCS
import warnings

sha=lambda b:hashlib.sha256(b).hexdigest()
prior=root/"BKL046-DECam-S12-riferimenti-brevi-v546"
raw=(prior/"riscontro.json").read_bytes()
if sha(raw)!="24a6d8d1fec1807963102268f066fb799f2b9a5cf793f0e8c82f3cfdf5474beb":
    raise ValueError("Catalogo diverso")
record=json.loads(raw)
sets={r["scope"]:r["publicCandidates"] for r in record["catalogues"]}
candidates=[r for r in sets["intermediate"] if r["exposure"]==52]
if len(candidates)!=45 or len({r["md5sum"] for r in candidates})!=45:
    raise ValueError("Copertura candidati inattesa")
obs=root/"BKL046-DECam-bordi-holdout-FITS-v519"
receipt=(obs/"acquisizione.json").read_bytes()
if sha(receipt)!="95be935b891b20aaa8f2c5ed5d400be6490ab5590ea91d4e60620ef389efeafe":
    raise ValueError("Ricevuta pose lunghe difforme")
sky={}
for visit, products in json.loads(receipt)["visits"].items():
    verified=[]
    for role in ("sci","dq"):
        product=products[role]
        p=obs/product["file"]
        with p.open("rb") as file:
            if hashlib.file_digest(file,"sha256").hexdigest()!=product["sha256"]:
                raise ValueError("FITS lungo difforme")
        verified.append(p)
    with fits.open(verified[0],memmap=False) as image,fits.open(verified[1],memmap=False) as mask:
        dq=mask["S12"].data
        y,x=np.nonzero(dq==3)
        rows,cols=dq.shape
        dx=np.minimum(x,cols-1-x)
        dy=np.minimum(y,rows-1-y)
        dist=np.minimum(dx,dy)
        eligible=(dist>=256)|((dist>=16)&(dist<64)&~((dx<96)&(dy<96)))
        with warnings.catch_warnings():
            warnings.filterwarnings("ignore",category=FITSFixedWarning)
            wcs=WCS(image["S12"].header,naxis=2)
        sky[visit]=(products["sci"]["identity"]["EXPTIME"],
                    wcs.pixel_to_world_values(x[eligible],y[eligible]))

take=sys.argv[1:]==["--acquire"]
fields=["md5sum","hdu:hdu_idx","hdu:EXTNAME","hdu:NAXIS1","hdu:NAXIS2",
        "hdu:CRVAL1","hdu:CRVAL2","hdu:CRPIX1","hdu:CRPIX2","hdu:CD1_1",
        "hdu:CD1_2","hdu:CD2_1","hdu:CD2_2","hdu:CTYPE1","hdu:CTYPE2"]


def get(product):
    ident=product["md5sum"]
    if re.fullmatch(r"[a-f0-9]{32}",ident) is None:
        raise ValueError("MD5 inatteso")
    query={"search":[["instrument","decam"],["proc_type","instcal"],["md5sum",ident]],
           "outfields":fields}
    p=here/(ident+".hdu.json")
    if take and not p.exists():
        req=urllib.request.Request("https://astroarchive.noirlab.edu/api/adv_search/find/?rectype=hdu&limit=100",
             data=json.dumps(query,sort_keys=True).encode(),headers={"Content-Type":"application/json"})
        with urllib.request.urlopen(req,timeout=25) as src:
            response=src.read(1024*1024+1)
        if len(response)>1024*1024:
            raise ValueError("Risposta sopra limite")
        with p.open("xb") as file:
            file.write(response)
    response=p.read_bytes()
    parsed=json.loads(response)
    if parsed[0]["PARAMETERS"]["json_payload"]!=query or len(parsed)>100:
        raise ValueError("Risposta difforme o troncata")
    covered=[]
    comparable=[(visit,world) for visit,(seconds,world) in sorted(sky.items()) if product["exposure"]<seconds]
    using=0
    for row in parsed[1:]:
        if (row["md5sum"]!=ident or row["hdu:CTYPE1"] not in {"RA---TPV","RA---TAN"}
                or row["hdu:CTYPE2"] not in {"DEC--TPV","DEC--TAN"}):
            continue
        if not all(row[f"hdu:{key}"] is not None for key in ("CRVAL1","CRVAL2","CRPIX1","CRPIX2","CD1_1","CD1_2","CD2_1","CD2_2","NAXIS1","NAXIS2")):
            continue
        w=WCS(naxis=2)
        w.wcs.ctype=["RA---TAN","DEC--TAN"]
        w.wcs.crval=[row["hdu:CRVAL1"],row["hdu:CRVAL2"]]
        w.wcs.crpix=[row["hdu:CRPIX1"],row["hdu:CRPIX2"]]
        w.wcs.cd=[[row[f"hdu:CD{x}_{y}"] for y in (1,2)] for x in (1,2)]
        using+=1
        for visit,world in comparable:
            x,y=w.world_to_pixel_values(*world)
            valid=np.isfinite(x)&np.isfinite(y)
            inside=valid&(x>=32)&(y>=32)&(x<row["hdu:NAXIS1"]-32)&(y<row["hdu:NAXIS2"]-32)
            if inside.any():
                covered.append({"longVisit":visit,"shortHdu":row["hdu:hdu_idx"],"chip":row["hdu:EXTNAME"],
                                "potentialOverlap":int(inside.sum())})
    return {"archiveMd5":ident,"archiveName":product["archiveName"],"proposal":product["proposal"],"seconds":product["exposure"],
            "usableHdus":using,"replySha256":sha(response),"candidateOverlap":covered}


with ThreadPoolExecutor(max_workers=6) as pool:
    examined=list(pool.map(get,candidates))
ranked=[]
for product in examined:
    by_chip={}
    for overlap in product["candidateOverlap"]:
        by_chip.setdefault((overlap["chip"],overlap["shortHdu"]),[]).append(overlap)
    for (chip,index), overlap in by_chip.items():
        ranked.append({"archiveMd5":product["archiveMd5"],"archiveName":product["archiveName"],
                       "proposal":product["proposal"],"chip":chip,"shortHdu":index,
                       "overlap":overlap,"approxPoints":sum(row["potentialOverlap"] for row in overlap)})
ranked.sort(key=lambda row:(-row["approxPoints"],row["archiveName"],row["chip"]))
selected=[]
for row in ranked:
    if any(row["proposal"]==x["proposal"] for x in selected):
        continue
    selected.append(row)
    if len(selected)==3:
        break
print(json.dumps({"schema":"BKL046_DECAM_52S_HDR_GEOMETRY_SCREEN_V1","selected":selected,
                  "method":"TAN approximate candidate metadata, 32-pixel margin, long DQ3 sites in verified strata",
                  "acuteQualification":False,"longDq3Counts":{k:len(v[1][0]) for k,v in sky.items()},
                  "candidates":examined,"shortSciencePixelsRead":False,"scientificClosure":False},
                 indent=2,sort_keys=True))
