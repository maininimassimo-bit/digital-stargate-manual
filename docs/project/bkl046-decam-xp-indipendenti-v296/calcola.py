from collections import Counter
from hashlib import sha256
from io import BytesIO
import json
import math
from pathlib import Path
import statistics
import sys
import xml.etree.ElementTree as ET

ROOT = Path(__file__).parent
sys.path.insert(0, "O:/BKL046-ACS-WFC-runtime-7.2.0")
import numpy as np
from astropy.io.votable import parse_single_table

def pinned(path, digest):
    data = Path(path).read_bytes()
    if sha256(data).hexdigest() != digest:
        raise ValueError(f"Pin differs: {path}")
    return data

def cut(code, start, end):
    return code.split(start,1)[1].split(end,1)[0]

def execute(code, path, ns):
    ns.update(__file__=str(path), __name__="pinned_helper")
    exec(compile(code, str(path), "exec"), ns)
    return ns

def table(name, query_hash, data_hash):
    query = pinned(ROOT/(name+".adql"), query_hash)
    raw = pinned(ROOT/(name+".vot"), data_hash)
    if b"<!DOCTYPE" in raw:
        raise ValueError("DOCTYPE")
    info = [(e.get("name"),e.get("value")) for e in ET.fromstring(raw).iter() if e.tag.rsplit("}",1)[-1]=="INFO"]
    if [v for k,v in info if k=="QUERY_STATUS"] != ["OK"] or [v for k,v in info if k=="QUERY"] != [query.decode()]:
        raise ValueError("Query response differs")
    t = parse_single_table(BytesIO(raw)).to_table(use_names_over_ids=True)
    ids = {int(row["source_id"]) for row in t}
    if len(t) != len(ids):
        raise ValueError("Duplicate catalogue record")
    return t,ids

plan = json.loads(pinned(ROOT/"protocollo.json","df302fdc012463cdd6d95e170f093051947a3e182b492ec1b635d90308f60ca4"))
prior = Path("O:/BKL046-DECam-controlli-indipendenti-v1")
frozen = json.loads(pinned(prior/"coppie-congelate.json",plan["pairSha256"]))
all_ids = {row[col] for f in frozen["fields"].values() for row in f["pairs"] for col in ("blue","red")}
rows, coeff_ids = table("coefficienti","5dce5744815f28f9d84ec843129485fc971bdfe9be11b47c9f4468857d07328c",
                       "a209ac781a102bbbf59220d8eeda65609e054c0ef00b3cfe8d568101ef7fb3e8")
flags, flag_ids = table("flag","b35c9dd5c2ed7a19b8d708465972a325a78584184143ed8f0aa68cc189a50b48",
                        "07a2dd5e56b2183008eeaa92f6f84c60bb504d24ccff97cea5506ce96855a9c4")
if not (len(all_ids)==30 and flag_ids==all_ids and coeff_ids=={int(r["source_id"]) for r in flags if r["has_xp_continuous"]}):
    raise ValueError("Frozen cohort differs")

p = Path("O:/BKL046-DECam-XP-sintesi-v295/calcola.py")
code = pinned(p,"a4c24dc7c30e28b017fca9f76f4a47d9c73fad958b6092104595542408e456f2").decode()
synthesis = execute(code.split("plan = parse",1)[0],p,{})
synthesis["plan"] = synthesis["parse"](p.with_name("protocollo.json"),"0de74d9d332b4d130fc6b0ff18918b14202f788fe7a5f47e4d9af4787d9b9077")
synthesis["rows"] = rows
execute("runner_path = "+cut(code,"runner_path = ","\nassociation,"),p,synthesis)

p = prior/"misura-v3.py"
code = pinned(p,"2803d0e80166f278dbfbefc24b328e5fe1b4268df8293f9681cbabbfefecbffa").decode()
code = code.split("\ndef candidate_set",1)[0].replace('gaia_sha=sys.argv[1]', 'gaia_sha=gaia_sha_fixed').replace('MODE=sys.argv[3]', "MODE='measure'")
images = execute(code,p,{"gaia_sha_fixed":frozen["gaiaSha256"]})
p = Path("O:/BKL046-DECam-aperture-pilota-v1/analizza.py")
code = pinned(p,"4d889f06b929f6007879f2ec9faec44dc97edc71d1009f3bc82a14769326836e").decode()
aperture = execute(code.split("\ndef distribution",1)[0],p,{})

def metrics(values):
    if len(values)<5:
        return None
    ids = sorted(values)
    delta = [values[sid] for sid in ids]
    residual = [x-statistics.median(delta[:j]+delta[j+1:]) for j,x in enumerate(delta)]
    return {"medianAbsoluteResidualMag":statistics.median(map(abs,residual)),
            "maxAbsoluteResidualMag":max(map(abs,residual)),
            "residualsMag":dict(zip(map(str,ids),residual,strict=True))}

fields = {}
for field, group in frozen["fields"].items():
    cat = images["catalog"](field)
    sky_index = {int(k):i for i,k in enumerate(cat["source_id"])}
    selected = {row[col]:row["ccd"] for row in group["pairs"] for col in ("blue","red") if row[col] in coeff_ids}
    measurements = {}
    for visit in group["visits"]:
        m = {}
        with images["opened"](visit,"sci") as sci,images["opened"](visit,"dq") as dq:
            if sci[0].header["EXPNUM"] != dq[0].header["EXPNUM"]:
                raise ValueError("SCI/DQ mismatch")
            _,world = images["skies"](cat,sci[0].header)
            for sid,chip in selected.items():
                image,quality = sci[chip].data,dq[chip].data
                if image.shape!=quality.shape:
                    raise ValueError("SCI/DQ shape mismatch")
                xy = np.array(images["wcs"](sci[chip].header).world_to_pixel(world[sky_index[sid]]))
                phot,reason = aperture["measure"](image,quality,xy)
                if phot is not None:
                    x,y = np.rint(xy).astype(int)
                    stamp=image[y-6:y+7,x-6:x+7]
                    gx,gy = np.meshgrid(np.arange(x-6,x+7),np.arange(y-6,y+7))
                    dx,dy = np.maximum(abs(gx-xy[0])-.5,0),np.maximum(abs(gy-xy[1])-.5,0)
                    in_aperture = dx**2+dy**2<25
                    sat = min(sci[chip].header[k] for k in ("SATURATA","SATURATB"))
                    if np.any(stamp[in_aperture]>=sat):
                        phot,reason=None,"saturation"
                m[sid] = {"flux":None if phot is None else phot["largeFluxDetectorUnits"],"status":reason or "OK"}
        measurements[visit]=m
    complete = {sid for sid in selected if all(m[sid]["status"]=="OK" for m in measurements.values())}
    visits = {}
    for visit,m in measurements.items():
        methods = {}
        for name in synthesis["weights"]:
            values = {sid:-2.5*math.log10(m[sid]["flux"]/synthesis["results"][str(sid)][name]["syntheticPhotonFlux"]) for sid in complete}
            methods[name] = {"pooled":metrics(values), "byCCD":{chip:metrics({sid:x for sid,x in values.items() if selected[sid]==chip})
                            for chip in sorted(set(selected.values()))}}
        visits[visit] = {"status":dict(Counter(x["status"] for x in m.values())), "measurements":m,"methods":methods}
    fields[field] = {"pairs":len(group["pairs"]),"xpAvailable":len(selected),"complete":len(complete),"visits":visits}
report = {"schema":plan["schema"], "fields":fields,"scientificClosures":0,"absoluteZeroPoint":False}
with Path(sys.argv[1]).open("x",encoding="utf-8",newline="\n") as out:
    out.write(json.dumps(report,indent=2,sort_keys=True,allow_nan=False)+"\n")
