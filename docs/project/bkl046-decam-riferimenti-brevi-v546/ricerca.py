import hashlib
import json
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

here = Path(__file__).parent
endpoint = "https://astroarchive.noirlab.edu/api/adv_search/find/?rectype=file&limit=1000"
boxes = {"short-primary":[[284.5,289.5],[-66.2,-62.2],[1,40]],
         "short-neighbour":[[282,292],[-67,-61],[1,40]],
         "intermediate":[[284.5,289.5],[-66.2,-62.2],[40.001,60]]}
take = sys.argv[1:] == ["--acquire"]


def read(item):
    label,(ra,dec,exptime)=item
    query={"search":[["instrument","decam"],["proc_type","instcal"],["prod_type","image"],
                     ["ifilter","r DECam SDSS c0002 6415.0 1480.0"],
                     ["caldat","2012-01-01","2026-12-01"],
                     ["ra_center",*ra],["dec_center",*dec],["exposure",*exptime]],
           "outfields":["md5sum","archive_filename","proposal","dateobs_center","exposure",
                        "ra_center","dec_center","release_date"]}
    path=here / f"{label}.reply.json"
    if take and not path.exists():
        req=urllib.request.Request(endpoint,data=json.dumps(query,sort_keys=True).encode(),
                                   headers={"Content-Type":"application/json"})
        with urllib.request.urlopen(req,timeout=30) as reply:
            raw=reply.read(4*1024*1024+1)
        if len(raw)>4*1024*1024:
            raise ValueError("Risposta sopra limite")
        with path.open("xb") as file:
            file.write(raw)
    raw=path.read_bytes()
    result=json.loads(raw)
    if result[0]["PARAMETERS"]["json_payload"]!=query or len(result)>1000:
        raise ValueError("Risposta difforme o troncata")
    public=[]
    for row in result[1:]:
        if not (ra[0]<=row["ra_center"]<=ra[1] and dec[0]<=row["dec_center"]<=dec[1]
                and exptime[0]<=row["exposure"]<=exptime[1]):
            raise ValueError("Prodotto fuori ricerca")
        if row["release_date"] and str(row["release_date"])[:10]<="2026-12-02":
            public.append({"archiveName":Path(row["archive_filename"]).name,
                           **{key:row[key] for key in ("md5sum","proposal","dateobs_center","exposure","ra_center","dec_center")}})
    return {"scope":label,"boxRA":ra,"boxDec":dec,"exposureRangeSeconds":exptime,
            "replySha256":hashlib.sha256(raw).hexdigest(),"rows":len(result)-1,"publicCandidates":public}


with ThreadPoolExecutor(max_workers=3) as pool:
    records=list(pool.map(read,boxes.items()))
print(json.dumps({"schema":"BKL046_DECAM_SHORT_R_ARCHIVE_DISCOVERY_V1",
                  "axis":"SATURATION_BLEND/3","catalogues":records,
                  "sciencePixelsRead":False,"scientificClosure":False},indent=2,sort_keys=True))
