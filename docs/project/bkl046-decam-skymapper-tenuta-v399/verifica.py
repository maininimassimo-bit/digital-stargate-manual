from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from io import BytesIO
from math import isfinite,sqrt
import json
from pathlib import Path
from statistics import median
import sys
from urllib.parse import urlencode
from urllib.request import Request,urlopen

root=Path(__file__).parent
sys.path.insert(0,"O:/BKL046-ACS-WFC-runtime-7.2.0")
from astropy.coordinates import SkyCoord
from astropy.io.votable import parse
import numpy as np

def require(ok,msg):
    if not ok:
        raise ValueError(msg)

def digest(raw):
    return sha256(raw).hexdigest()

def read(path,pin):
    raw=Path(path).read_bytes()
    require(digest(raw)==pin,"Pin: "+str(path))
    return json.loads(raw)

def save(path,content):
    with path.open("xb") as f:
        f.write(content)

pin="58816fa30b396b444478d7d3eade90f1a704508f828e004fb17595f92e998ce9"
plan=read(root/"protocollo.json",pin)
gaia=read("O:/BKL046-DECam-Gaia-astrometria-v1/riscontro.json",plan["gaia"])
v336=read("O:/BKL046-DECam-controllo-campo-v336/riscontro.json",plan["v336"])
held=read("O:/BKL046-DECam-SkyMapper-doppia-banda-v392/riscontro.json",plan["v392"])
photometry=read("O:/BKL046-DECam-cromatico-g-r-v325/riscontro.json",plan["photometry"])
headers=read("O:/BKL046-DECam-XP-g-r-v327/riscontro.json",plan["headers"])
include=("object_id,raj2000,dej2000,gaia_dr3_id1,g_psf,e_g_psf,g_flags,g_nimaflags,g_ngood,"
         "r_psf,e_r_psf,r_flags,r_nimaflags,r_ngood,flags_psf,class_star")
mode,out=sys.argv[1:]
require(mode in ("capture","replay"),"Mode")

def fetch(field):
    prior=v336["train" if field=="NGC1291" else "test"]
    excluded={r["gaiaId"] for r in prior}
    pairs=[p for p in photometry["pairs"] if p["field"]==field]
    common=set.intersection(*({s["sourceId"] for s in p["stars"]} for p in pairs))
    ids=common-excluded
    test=next(row for row in held["fields"] if row["field"]==field)
    require(set(test["matches"])<=excluded and set(test["matches"]).isdisjoint(ids),"Calibration and held out overlap")
    stars={s["sourceId"]:s["worldDeg"] for f in gaia["fields"] if f["field"]==field for s in f["matches"]
           if s.get("strictSubset") and s["sourceId"] in ids}
    require(set(stars)==ids and len(ids)>0,"Frozen target mismatch")
    clauses=[f"1=CONTAINS(POINT('ICRS',raj2000,dej2000),CIRCLE('ICRS',{ra:.8f},{dec:.8f},0.00069444444444))"
             for _,(ra,dec) in sorted(stars.items())]
    query=f"SELECT {include} FROM dr4.master WHERE "+" OR ".join(clauses)
    qfile=root/f"{field}.adql"
    rfile=root/f"{field}.vot"
    if mode=="capture":
        save(qfile,(query+"\n").encode())
        data=urlencode({"REQUEST":"doQuery","LANG":"ADQL","FORMAT":"votable","MAXREC":"250","QUERY":query}).encode()
        with urlopen(Request(plan["endpoint"],data=data,headers={"User-Agent":"DigitalStarGate/BKL046"}),timeout=30) as reply:
            response=reply.read(2000001)
        require(len(response)<=2000000,"Response capped")
        save(rfile,response)
    require(qfile.read_bytes()==(query+"\n").encode(),"Query differs")
    transport=rfile.read_bytes()
    vot=parse(BytesIO(transport))
    statuses=[i.value for res in vot.resources for i in res.infos if i.name=="QUERY_STATUS"]
    require(statuses and set(statuses)=={"OK"},"TAP status:"+str(statuses))
    tab=vot.get_first_table().to_table()
    require(set(tab.colnames)==set(include.split(",")) and len(tab)<250,"Schema or limit")
    coord=SkyCoord(tab["raj2000"],tab["dej2000"],unit="deg")
    used={}
    rejects={}
    used_objects=set()
    for sid,(ra,dec) in sorted(stars.items()):
        distance=SkyCoord(ra,dec,unit="deg").separation(coord).arcsec
        nearby=np.flatnonzero(distance<=2.5+1e-8)
        if len(nearby)!=1:
            rejects[sid]="empty" if len(nearby)==0 else "ambiguous"
            continue
        ii=int(nearby[0])
        row=tab[ii]
        if distance[ii]>1 or np.ma.is_masked(row["gaia_dr3_id1"]) or str(row["gaia_dr3_id1"])!=sid:
            rejects[sid]="identity"
            continue
        def quality(band,bit):
            keys=(f"{band}_psf",f"e_{band}_psf",f"{band}_flags",
                  f"{band}_nimaflags",f"{band}_ngood","flags_psf","class_star")
            g,e,flags,mask,ngood,psf,shape=(row[key] for key in keys)
            return (not any(np.ma.is_masked(v) for v in (g,e,flags,mask,ngood,psf,shape)) and
                    0<=flags<=3 and mask==0 and ngood>=2 and int(psf)&bit==0 and
                    shape>=.9 and 10<float(g)<25 and 0<float(e)<=.05)
        if not quality("g",8):
            rejects[sid]="quality-g"
            continue
        object_id=str(row["object_id"])
        require(object_id not in used_objects,"Duplicate source")
        used_objects.add(object_id)
        used[sid]={"objectId":object_id,"smG":float(row["g_psf"]),
                   "distanceArcsec":float(distance[ii])}
        if quality("r",4):
            used[sid]["smR"]=float(row["r_psf"])
        else:
            rejects[sid]="quality-r"
    qualified={sid:row for sid,row in used.items() if "smR" in row}
    held_ids={row["objectId"] for row in test["matches"].values()}
    require(not held_ids&used_objects,"SkyMapper objects overlap")
    exposures={}
    for pair in pairs:
        hdr=next(item["header"] for item in headers["pairs"] if (item["field"],item["ccd"])==(field,pair["ccd"]))
        stars_by_id={star["sourceId"]:star for star in pair["stars"]}
        rows={}
        for sid,match in qualified.items():
            star=stars_by_id[sid]
            resid={band:star["estimators"][band]["fixed-0"]["instrumentalMag5"]+hdr[band]["MAGZERO"]-
                        match["sm"+band.upper()] for band in "gr"}
            require(all(map(isfinite,resid.values())),"Residual value")
            rows[sid]=resid
        exposure=str(hdr["g"]["EXPNUM"])
        observed=test["exposures"][exposure]
        require(observed["rExposure"]==hdr["r"]["EXPNUM"],"Exposure mismatch")
        if len(rows)<3:
            exposures[exposure]=dict(status="INSUFFICIENT_CALIBRATORS",train=len(rows),
                heldOut=len(observed["stars"]),calibrationSources=rows)
            continue
        offsets={band:median(row[band] for row in rows.values()) for band in "gr"}
        results={}
        for key in ("g","r","pairedColor"):
            shift=offsets["g"]-offsets["r"] if key=="pairedColor" else offsets[key]
            before=[v[key] for v in observed["stars"].values()]
            after=[value-shift for value in before]
            def metric(values):
                return dict(median=median(values),rms=sqrt(sum(v*v for v in values)/len(values)))
            results[key]=dict(raw=metric(before),adjusted=metric(after))
        exposures[exposure]=dict(status="DESCRIPTIVE",train=len(rows),heldOut=len(observed["stars"]),
                offsets=offsets,metrics=results,calibrationSources=rows)
    return dict(field=field,candidateCount=len(stars),calibrators=qualified,rejects=rejects,
                exposures=exposures,querySha256=digest(qfile.read_bytes()),replySha256=digest(transport))

with ThreadPoolExecutor(max_workers=2) as pool:
    records=list(pool.map(fetch,("NGC1291","NGC253")))
result=dict(schema="BKL046_DECAM_FROZEN_HELD_OUT_SKYMAPPER_CALIBRATION_RESULT_V1",planSha256=pin,
            fields=records,nativeStarted=False,scientificClosures=0)
output=(json.dumps(result,indent=2,sort_keys=True,allow_nan=False)+"\n").encode()
save(Path(out),output)
print(json.dumps({row["field"]:{"candidateCount":row["candidateCount"],
                  "calibrators":len(row["calibrators"]),"exposures":{k:v["status"] for k,v in row["exposures"].items()}}
                  for row in records},sort_keys=True))
