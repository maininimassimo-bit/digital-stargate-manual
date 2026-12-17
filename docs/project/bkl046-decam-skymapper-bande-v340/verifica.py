from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from statistics import median
import sys
import xml.etree.ElementTree as ET

root=Path(__file__).parent
sys.path.insert(0,"O:/BKL046-ACS-WFC-runtime-7.2.0")
import numpy as np
from astropy.io.votable import parse_single_table

def verify(ok,reason):
    if not ok:
        raise ValueError(reason)

def consume(path,pin):
    raw=Path(path).read_bytes()
    verify(sha256(raw).hexdigest()==pin,"Pin differs: "+str(path))
    return raw

def load(path,pin):
    return json.loads(consume(path,pin))

prior=Path("O:/BKL046-DECam-XP-g-r-v327")
plan_sha="8083a0ed247613ad7f799035b9308577cef9afeaf5436d94cf3de02776f9f1f1"
plan=load(root/"protocollo.json",plan_sha)
old=load(prior/"protocollo.json",plan["v327Plan"])
prior_results=load(prior/"riscontro.json",plan["v327Result"])
catalog=load("O:/BKL046-DECam-SkyMapper-v339/riscontro.json",plan["v339Result"])
ns={"__name__":"pinned_v327","__file__":str(prior/"confronta.py")}
exec(compile(consume(prior/"confronta.py",plan["v327Code"]),str(prior/"confronta.py"),"exec"),ns)
helpers={"__name__":"pinned_helpers"}
hp="O:/BKL046-GaiaXP-ACS-covarianza-standard-v1/verifica.py"
exec(compile(consume(hp,old["runner"]),hp,"exec"),helpers)
xp=ns["parse_single_table"](BytesIO(consume(ns["XP"]/"coefficienti.vot",old["xp"]))).to_table(use_names_over_ids=True)
verify(len(xp)==6,"Unexpected XP sample size")

raw=consume(root/"skymapper-g.vot",plan["skyMapperBand"])
xml=ET.fromstring(raw)
params={e.get("name"):e.get("value") for e in xml.findall(".//{*}PARAM")}
verify(params["DetectorType"]=="1" and params["WavelengthUnit"]=="Angstrom" and
       params["PhotSystem"]=="SkyMapper" and "SkyMapper g " in params["Description"],"Filter identity")
tab=parse_single_table(BytesIO(raw)).to_table(use_names_over_ids=True)
wave=np.asarray(tab["Wavelength"],dtype=float)/10
curve=np.asarray(tab["Transmission"],dtype=float)
grid=ns["GRID"]
verify(np.all(np.diff(wave)>0) and np.all(np.isfinite(curve)) and np.all(curve>=0),"Invalid passband")
verify(wave[0]>=grid[0] and wave[-1]<=grid[-1],"XP coverage incomplete")
nodes,gauss=np.polynomial.legendre.leggauss(8)
width=np.diff(wave)[:,None]/2
x=wave[:-1,None]+width*(1+nodes)
response=np.interp(x,wave,curve)
ab=3631e-26 * 299792458. * 1e9 / x**2
denom=float(np.sum(width*gauss*x*response*ab))
weight=helpers["design_weights"]([(wave,curve)],grid,8)
verify(denom>0,"Invalid AB denominator")
decam=ns["response"](old,helpers)
paired={name:{"g":bands["g"],"r":(weight,denom)} for name,bands in decam.items()}
solution,phot=ns["synthesize"](old,xp,helpers,paired)
verify(set(phot)==set(prior_results["synthetic"]),"Prior sample differs")
for sid,rows in phot.items():
    for name,row in rows.items():
        verify(abs(row["ab"]["g"]-prior_results["synthetic"][sid][name]["ab"]["g"])<1e-10,"DECam rerun differs")
stars={f["field"]:f["matches"] for f in catalog["fields"]}
applied=[]
for pair in prior_results["pairs"]:
    field=pair["field"]
    for sid,star in pair["stars"].items():
        if sid not in stars[field]:
            continue
        direct=star["measured"]["g"]-stars[field][sid]["smG"]
        delta=phot[sid]["reference"]["color"]
        applied.append({"field":field,"exposure":pair["header"]["g"]["EXPNUM"],
                        "gaiaId":sid,"raw":direct,"bandpassDifference":delta,"adjusted":direct-delta})
summary={}
for field in stars:
    group=[r for r in applied if r["field"]==field]
    summary[field]={"stars":len({r["gaiaId"] for r in group}),"visits":len(group),
                    "rawMedian":median(r["raw"] for r in group) if group else None,
                    "adjustedMedian":median(r["adjusted"] for r in group) if group else None}
result={"schema":"BKL046_DECAM_SKYMAPPER_G_PASSBAND_RESULT_V1","planSha256":plan_sha,"xpSolutionId":int(solution),
        "usedPublishedProfile":True,"profileEndpointsTransmission":[float(curve[0]),float(curve[-1])],
        "maxAbsPredictedBandpassDifference":{m:max(abs(v[m]["color"]) for v in phot.values()) for m in paired},
        "synthetic":phot,"matched":applied,"fields":summary,"targetZeroPointFit":False,"scientificClosures":0}
raw=(json.dumps(result,indent=2,sort_keys=True,allow_nan=False)+"\n").encode()
with Path(sys.argv[1]).open("xb") as f:
    f.write(raw)
print(sha256(raw).hexdigest())