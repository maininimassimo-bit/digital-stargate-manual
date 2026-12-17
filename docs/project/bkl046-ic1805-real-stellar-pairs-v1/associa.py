import csv
from hashlib import sha256
import io
import json
from pathlib import Path
import sys

sys.path.insert(0,sys.argv.pop(1))
import numpy as np
from astropy.coordinates import SkyCoord
from astropy.time import Time

root=Path(sys.argv[1])
raw=(root/"candidati-gaia.json").read_bytes()
receipt=(root/"acquisizione.json").read_bytes()
pairs=json.loads(raw)["pairs"]
stored=json.loads(receipt)
if stored["gaiaCandidatesSha256"]!=sha256(raw).hexdigest():
    raise ValueError("Candidate links differ")
criteria=dict(associationArcsec=.4,maxSeparationChangeArcsec=.2,minRMeasurements=4,
              goodObjectBit=4,excludeExtendedBit=1,magInterval=[13.5,20],
              maxFormalMagError=.03,maxMagScatter=.1)
rejected=[]
accepted=[]
for i,pair in enumerate(pairs):
    pin=stored["records"][i]
    source=(root/"mast"/pin["file"]).read_bytes()
    if pin["candidate"]!=i or sha256(source).hexdigest()!=pin["sha256"]:
        raise ValueError("Unexpected raw catalog entry")
    rows=[r for r in csv.DictReader(io.StringIO(source.decode("utf-8-sig"))) if float(r["epochMean"])>49000]
    pos=SkyCoord([float(r["raMean"]) for r in rows],[float(r["decMean"]) for r in rows],unit="deg")
    epoch=Time([float(r["epochMean"]) for r in rows],format="mjd").jyear
    before=dict(candidate=i,separationArcsec=pair["separationArcsec"])
    matched=[]
    for star in pair["stars"]:
        dt=epoch-star["epoch"]
        ra=star["ra"]+star["pmra"]*dt/(3.6e6*np.cos(np.deg2rad(star["dec"])))
        dec=star["dec"]+star["pmdec"]*dt/3.6e6
        d=pos.separation(SkyCoord(ra,dec,unit="deg")).arcsec
        options=np.flatnonzero(d<=criteria["associationArcsec"])
        matched.append((options,d))
    if any(len(o)!=1 for o,_ in matched):
        rejected.append(dict(before,reason="NO_UNIQUE_POSITION",matches=[len(o) for o,_ in matched]))
        continue
    idx=[int(x[0][0]) for x in matched]
    objects=[rows[x] for x in idx]
    if len({r["objID"] for r in objects})!=2:
        rejected.append(dict(before,reason="SAME_PANSTARRS_OBJECT"))
        continue
    if abs(pos[idx[0]].separation(pos[idx[1]]).arcsec-pair["separationArcsec"])>.2:
        rejected.append(dict(before,reason="SEPARATION_DISAGREES"))
        continue
    def qualifies(r):
        flag=int(r["qualityFlag"])
        return (int(r["nr"])>=4 and (flag & 4) and not(flag & 1)
                and 13.5<=float(r["rMeanPSFMag"])<=20
                and 0<float(r["rMeanPSFMagErr"])<=.03 and 0<=float(r["rMeanPSFMagStd"])<=.1)
    if not all(qualifies(r) for r in objects):
        rejected.append(dict(before,reason="PHOTOMETRY_SELECTION"))
        continue
    a,b=[float(r["rMeanPSFMag"]) for r in objects]
    formal=float(0.4*np.log(10)*np.hypot(*[float(r["rMeanPSFMagErr"]) for r in objects]))
    accepted.append(dict(before,matchArcsec=[float(d[idx[j]]) for j,(_,d) in enumerate(matched)],
        panstarrs=objects,rFluxRatio=float(10**(-.4*(b-a))),formalFractionalRatioError=formal))
report=dict(schema="BKL046_IC1805_GAIA_PS1_R_REFERENCE_V1",criteria=criteria,
            candidateHash=sha256(raw).hexdigest(),acquisitionHash=sha256(receipt).hexdigest(),
            accepted=accepted,rejected=rejected,nativeExecutions=0,scienceClosures=0)
p=root/"riscontro-associazioni.json"
raw=(json.dumps(report,indent=2,sort_keys=True)+"\n").encode()
if p.exists():
    if p.read_bytes()!=raw: raise ValueError("Association replay differs")
else:
    with p.open("xb") as out: out.write(raw)
print(json.dumps(dict(accepted=[(r["candidate"],r["separationArcsec"],r["rFluxRatio"]) for r in accepted],
    rejected={name:sum(r["reason"]==name for r in rejected) for name in {r["reason"] for r in rejected}})))
