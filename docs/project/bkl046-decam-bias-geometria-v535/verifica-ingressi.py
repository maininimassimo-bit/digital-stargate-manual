import hashlib
import json
import re
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
from pathlib import Path

here = Path(__file__).parent
sys.path.insert(0,"O:/BKL046-ACS-WFC-runtime-7.2.0")
from astropy.io import fits

upstream = here.parent / "BKL046-DECam-S12-provenienza-bias-v534"
master_pin = "7a8351c3b5f1488553d41bdfdf514988060b87b80bb4f2ae350460db013c7df0"
raw = (upstream / "acquisizione-bias.json").read_bytes()
sha = lambda b: hashlib.sha256(b).hexdigest()
if sha(raw)!=master_pin:
    raise ValueError("Ricevuta master difforme")
take = sys.argv[1:] == ["--acquire"]


def selected(master):
    path = upstream / master["file"]
    with path.open("rb") as file:
        if hashlib.file_digest(file,"sha256").hexdigest()!=master["sha256"] or not master["allChecksumsValid"]:
            raise ValueError("Master bias difforme")
    with fits.open(path,lazy_load_hdus=True) as image:
        h=image["S12"].header
        if h["CCDNUM"]!=23:
            raise ValueError("CCD difforme")
        history=list(h.get("HISTORY",[]))
    markers=[(idx,re.fullmatch(r"DESDM: (\d+) input files",line.strip())) for idx,line in enumerate(history)]
    start, match = next((idx,flag) for idx,flag in markers if flag)
    count=int(match[1])
    prefix=master["biasfil"].removesuffix("_23.fits")
    children=[]
    for line in history[start+1:start+1+count]:
        item=re.fullmatch(re.escape(prefix)+r"-(\d{6})(\d{6})_23\.fits",line.strip())
        if item is None:
            raise ValueError("Nome ingresso master inatteso")
        children.append("c4d_"+item[1]+"_"+item[2])
    if len(set(children))!=count or sum(bool(flag) for _,flag in markers)!=1:
        raise ValueError("Elenco HISTORY ambiguo")
    stamp=datetime.strptime(children[0].removeprefix("c4d_"),"%y%m%d_%H%M%S")
    noon=stamp.replace(hour=12,minute=0,second=0)
    if stamp<noon:
        noon-=timedelta(days=1)
    window=[noon.isoformat(),(noon+timedelta(days=1)).isoformat()]
    query={"search":[["instrument","decam"],["proc_type","raw"],["prod_type","image"],["obs_type","zero"],
                     ["dateobs_center",*window]],
           "outfields":["md5sum","archive_filename","dateobs_center","exposure","release_date"]}
    path=here/(master["archiveMd5"]+".reply.json")
    if take and not path.exists():
        req=urllib.request.Request("https://astroarchive.noirlab.edu/api/adv_search/find/?rectype=file&limit=250",
                                   data=json.dumps(query,sort_keys=True).encode(),
                                   headers={"Content-Type":"application/json"})
        with urllib.request.urlopen(req,timeout=30) as reply:
            payload=reply.read(4*1024*1024+1)
        if len(payload)>4*1024*1024:
            raise ValueError("Risposta sopra limite")
        with path.open("xb") as file:
            file.write(payload)
    payload=path.read_bytes()
    response=json.loads(payload)
    if response[0]["PARAMETERS"]["json_payload"]!=query or len(response)>250:
        raise ValueError("Risposta difforme o troncata")
    by_visit={}
    for row in response[1:]:
        item=re.fullmatch(r"(c4d_\d{6}_\d{6})_[a-z]+\.fits\.fz",Path(row["archive_filename"]).name)
        if item is None or item[1] not in children or row["exposure"]!=0 or not row["release_date"] or str(row["release_date"])[:10]>"2026-12-02":
            continue
        if item[1] in by_visit:
            raise ValueError("Ingresso di catalogo ambiguo")
        by_visit[item[1]]={"visit":item[1],"archiveMd5":row["md5sum"]}
    matched=[by_visit[name] for name in children if name in by_visit]
    selected_pair=[matched[0],matched[-1]] if len(matched)>=2 else []
    return {"biasfil":master["biasfil"],"masterMd5":master["archiveMd5"],"catalogueSha256":sha(payload),
            "declared":children,"matchedInputs":matched,"unresolved":[name for name in children if name not in by_visit],
            "selected":selected_pair}

with ThreadPoolExecutor(max_workers=3) as pool:
    records=list(pool.map(selected,json.loads(raw)["records"]))
print(json.dumps({"schema":"BKL046_DECAM_BIAS_INPUT_PROVENANCE_V1","masterReceiptSha256":master_pin,
                  "masters":records,"scientificClosure":False},indent=2,sort_keys=True))
