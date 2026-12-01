from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from io import BytesIO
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

pin="9fdbbc8805509068be4d7751674366ed7fc697c471ec217d20ea7bbfb6c6063a"
plan=read(root/"protocollo.json",pin)
gaia=read("O:/BKL046-DECam-Gaia-astrometria-v1/riscontro.json",plan["gaia"])
v336=read("O:/BKL046-DECam-controllo-campo-v336/riscontro.json",plan["v336"])
v328=read("O:/BKL046-DECam-DELVE-g-r-v328/riscontro.json","4835873bc9cc3ca2d35f194bea84f26fd3754555f9b08b070c6b5f45b8be5cd9")
include="object_id,raj2000,dej2000,gaia_dr3_id1,g_psf,e_g_psf,g_flags,g_nimaflags,g_ngood,flags_psf,class_star"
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
        g,e,flags,mask,ngood,psf,shape=(row[q] for q in include.split(",")[4:])
        if (any(np.ma.is_masked(v) for v in (g,e,flags,mask,ngood,psf,shape)) or not
                (0<flags+1<=4 and mask==0 and ngood>=2 and int(psf)&8==0 and
                 shape>=.9 and 10<float(g)<25 and 0<float(e)<=.05)):
            rejects[sid]="quality"
            continue
        object_id=str(row["object_id"])
        require(object_id not in used_objects,"Duplicate source")
        used_objects.add(object_id)
        delve=v328["fields"][field]["matches"][sid]["row"]["mag_psf_g"]
        used[sid]={"objectId":object_id,"smG":float(g),"delveG":delve,"distanceArcsec":float(distance[ii])}
    exposures={}
    for row in prior:
        sid=row["gaiaId"]
        if sid in used:
            old=row["raw"]["fixed-0"]
            new=old+used[sid]["delveG"]-used[sid]["smG"]
            exposures.setdefault(row["testExp"],[]).append((old,new))
    residuals={str(n):{"n":len(rows),"decamMinusDelveMedian":median(r[0] for r in rows),
                       "decamMinusSkyMapperMedian":median(r[1] for r in rows)} for n,rows in sorted(exposures.items())}
    return dict(field=field,returned=len(tab),accepted=len(used),matches=used,rejects=rejects,
                enoughForPilot=len(used)>=3,residuals=residuals,querySha256=digest(qfile.read_bytes()),replySha256=digest(transport))

with ThreadPoolExecutor(max_workers=2) as pool:
    records=list(pool.map(fetch,("NGC1291","NGC253")))
result=dict(schema="BKL046_COMMON_SKYMAPPER_G_REFERENCE_RESULT_V1",planSha256=pin,fields=records,
            nativeStarted=False,scientificClosures=0)
output=(json.dumps(result,indent=2,sort_keys=True,allow_nan=False)+"\n").encode()
save(Path(out),output)
print(output.decode())