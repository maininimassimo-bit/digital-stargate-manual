from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from io import BytesIO
from math import isclose,isfinite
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

pin="e1581f72a379bf5d5777ff8d6b04082cd7b96873e561e8f243c34481f1ddffaf"
plan=read(root/"protocollo.json",pin)
gaia=read("O:/BKL046-DECam-Gaia-astrometria-v1/riscontro.json",plan["gaia"])
v336=read("O:/BKL046-DECam-controllo-campo-v336/riscontro.json",plan["v336"])
old_sky=read("O:/BKL046-DECam-SkyMapper-v339/riscontro.json",plan["v339"])
photometry=read("O:/BKL046-DECam-cromatico-g-r-v325/riscontro.json",plan["photometry"])
headers=read("O:/BKL046-DECam-XP-g-r-v327/riscontro.json",plan["headers"])
include=("object_id,raj2000,dej2000,gaia_dr3_id1,g_psf,e_g_psf,g_flags,g_nimaflags,g_ngood,"
         "r_psf,e_r_psf,r_flags,r_nimaflags,r_ngood,flags_psf,class_star")
mode,out=sys.argv[1:]
require(mode in ("capture","replay"),"Mode")

def fetch(field):
    prior=v336["train" if field=="NGC1291" else "test"]
    ids={r["gaiaId"] for r in prior}
    stars={s["sourceId"]:s["worldDeg"] for f in gaia["fields"] if f["field"]==field for s in f["matches"]
           if s.get("strictSubset") and s["sourceId"] in ids}
    require(set(stars)==ids and len(ids)==9,"Frozen target mismatch")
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
    previous=next(item["matches"] for item in old_sky["fields"] if item["field"]==field)
    require(set(previous)==set(used),"G match regression")
    require(all(row["objectId"]==previous[sid]["objectId"] and
                isclose(row["smG"],previous[sid]["smG"],abs_tol=1e-8)
                for sid,row in used.items()),"G magnitude regression")
    paired={sid:row for sid,row in used.items() if "smR" in row}
    exposures={}
    for pair in (p for p in photometry["pairs"] if p["field"]==field):
        hdr=next(item["header"] for item in headers["pairs"] if (item["field"],item["ccd"])==(field,pair["ccd"]))
        stars={star["sourceId"]:star for star in pair["stars"]}
        rows={}
        for sid,match in paired.items():
            require(sid in stars,"Missing frozen photometry")
            star=stars[sid]
            resid={band:star["estimators"][band]["fixed-0"]["instrumentalMag5"]+hdr[band]["MAGZERO"]-
                        match["sm"+band.upper()] for band in "gr"}
            require(all(map(isfinite,resid.values())),"Residual value")
            old=next(r for r in prior if r["gaiaId"]==sid and r["testExp"]==hdr["g"]["EXPNUM"])
            require(isclose(resid["g"],old["raw"]["fixed-0"]+previous[sid]["delveG"]-match["smG"],abs_tol=1e-10),
                    "G residual regression")
            rows[sid]={**resid,"pairedColor":resid["g"]-resid["r"]}
        exposures[str(hdr["g"]["EXPNUM"])]=dict(rExposure=hdr["r"]["EXPNUM"],n=len(rows),
            medians={k:median(r[k] for r in rows.values()) for k in ("g","r","pairedColor")} if rows else {},
            stars=rows)
    return dict(field=field,returned=len(tab),gOnlyMatchCount=len(used),pairedMatchCount=len(paired),matches=paired,
                rejects=rejects,exposures=exposures,querySha256=digest(qfile.read_bytes()),replySha256=digest(transport))

with ThreadPoolExecutor(max_workers=2) as pool:
    records=list(pool.map(fetch,("NGC1291","NGC253")))
a,b=records
require(set(a["matches"]).isdisjoint(b["matches"]),"Fields overlap")
target_exposure,target=next(iter(b["exposures"].items()))
comparisons=[]
for exp,row in a["exposures"].items():
    enough=min(row["n"],target["n"])>=3
    comparisons.append(dict(ngc1291G=exp,ngc253G=target_exposure,
        status="DESCRIPTIVE" if enough else "TOO_FEW_PAIRED_STARS",
        gaps={key:target["medians"][key]-row["medians"][key] for key in target["medians"]} if enough else {}))
result=dict(schema="BKL046_DECAM_SKYMAPPER_GR_REFERENCE_RESULT_V1",planSha256=pin,fields=records,
            comparisons=comparisons,nativeStarted=False,scientificClosures=0)
output=(json.dumps(result,indent=2,sort_keys=True,allow_nan=False)+"\n").encode()
save(Path(out),output)
print(json.dumps({"pairedMatches":{row["field"]:row["pairedMatchCount"] for row in records},
                  "comparisons":comparisons},sort_keys=True))
