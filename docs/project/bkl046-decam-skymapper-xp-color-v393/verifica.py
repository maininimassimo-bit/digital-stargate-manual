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
plan_sha="9eee890927110001de8f4e2a564c84e8bd3b06193d30e38bafaf0bd95abc1bae"
plan=load(root/"protocollo.json",plan_sha)
old=load(prior/"protocollo.json",plan["v327Plan"])
prior_results=load(prior/"riscontro.json",plan["v327Result"])
catalog=load("O:/BKL046-DECam-SkyMapper-doppia-banda-v392/riscontro.json",plan["v392Result"])
ns={"__name__":"pinned_v327","__file__":str(prior/"confronta.py")}
exec(compile(consume(prior/"confronta.py",plan["v327Code"]),str(prior/"confronta.py"),"exec"),ns)
helpers={"__name__":"pinned_helpers"}
hp="O:/BKL046-GaiaXP-ACS-covarianza-standard-v1/verifica.py"
exec(compile(consume(hp,old["runner"]),hp,"exec"),helpers)
xp=ns["parse_single_table"](BytesIO(consume(ns["XP"]/"coefficienti.vot",old["xp"]))).to_table(use_names_over_ids=True)
verify(len(xp)==6,"Unexpected XP sample size")

def sky_response(path,pin,band):
    raw=consume(path,pin)
    xml=ET.fromstring(raw)
    params={e.get("name"):e.get("value") for e in xml.findall(".//{*}PARAM")}
    verify(params["filterID"]=="SkyMapper/SkyMapper."+band and params["DetectorType"]=="1" and
           params["WavelengthUnit"]=="Angstrom" and params["PhotSystem"]=="SkyMapper","Filter identity")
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
    verify(denom>0,"Invalid AB denominator")
    return helpers["design_weights"]([(wave,curve)],grid,8),denom

sky={
    "g":sky_response(Path("O:/BKL046-DECam-SkyMapper-bande-v340/skymapper-g.vot"),plan["skyMapperG"],"g"),
    "r":sky_response(root/"skymapper-r.vot",plan["skyMapperR"],"r"),
}
decam=ns["response"](old,helpers)
weights={name+"_DECam":bands for name,bands in decam.items()}
weights.update({name+"_"+band:{"g":bands[band],"r":sky[band]}
                for name,bands in decam.items() for band in "gr"})
solution,phot=ns["synthesize"](old,xp,helpers,weights)
verify(set(phot)==set(prior_results["synthetic"]),"Prior sample differs")
synthetic={}
for sid,row in phot.items():
    synthetic[sid]={}
    for model in decam:
        verify(all(abs(row[model+"_DECam"]["ab"][band]-prior_results["synthetic"][sid][model]["ab"][band])<1e-10
                   for band in "gr"),"DECam rerun differs")
        g,r=(row[model+"_"+band] for band in "gr")
        synthetic[sid][model]=dict(g=g["color"],r=r["color"],color=g["color"]-r["color"],
            xpCoefficientSigmaUpper=g["xpColorSigmaUpperUnknownCross"]+r["xpColorSigmaUpperUnknownCross"])

out={}
for field in catalog["fields"]:
    wanted=set(field["matches"])
    common=sorted(wanted&synthetic.keys())
    visits=[]
    for exposure,visit in sorted(field["exposures"].items()):
        for sid in common:
            v=visit["stars"][sid]
            verify(abs(v["pairedColor"]-(v["g"]-v["r"]))<1e-12,"Paired color differs")
            variants={method:{"syntheticDifference":s["color"],"residual":v["pairedColor"]-s["color"]}
                      for method,s in synthetic[sid].items()}
            visits.append(dict(exposure=exposure,sourceId=sid,rawColor=v["pairedColor"],variants=variants))
    out[field["field"]]=dict(inputMatched=len(wanted),spectraMatched=len(common),visits=visits,
        rawMedian=median(v["rawColor"] for v in visits) if visits else None,
        correctedMedian={model:median(v["variants"][model]["residual"] for v in visits)
                         for model in decam} if visits else {})
summary={model:max(abs(row[model]["color"]) for row in synthetic.values()) for model in decam}
result=dict(schema="BKL046_DECAM_XP_PAIRED_COLOR_CONTROL_RESULT_V1",planSha256=plan_sha,
            xpSolutionId=int(solution),legacySkyMapperProfiles=True,synthetic=synthetic,
            maxAbsSyntheticColorDifference=summary,fields=out,zeroPointFit=False,nativeStarted=False,
            scientificClosures=0)
raw=(json.dumps(result,indent=2,sort_keys=True,allow_nan=False)+"\n").encode()
with Path(sys.argv[1]).open("xb") as file:
    file.write(raw)
print(sha256(raw).hexdigest())
