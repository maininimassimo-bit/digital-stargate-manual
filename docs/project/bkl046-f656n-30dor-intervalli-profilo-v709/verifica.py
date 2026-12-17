"""Calibrate v707-profile intervals and transfer to new exposures and Gaia IDs."""
import hashlib
import json
import math
from pathlib import Path
import runpy
import sys
import warnings

sys.path.insert(0,sys.argv[2])
from astropy.io import fits
from astropy.time import Time
from astropy.wcs import FITSFixedWarning,WCS
import numpy as np
from scipy.optimize import least_squares
from scipy.spatial import cKDTree

PINS = {
    "protocollo.md": "f3d2ee5d02800167eeb15744a456f7315f8bddc4b72a21bbb7e155d78c00efce",
    "profili.py": "5add902b24675ee4077a90ba379e4436c70b2df4be1fc136f5f0a01f490e9659",
    "reservedManifest": "84881cbc0167e8b2daf0e0843bd4d43a2c984c4e8a7ff2d6d81c91de799e4ec0",
    "reservedProtocol": "9569f46c4f6ca9939f87819694738f62985ebf90f45f564265162cfd8c48ea2a",
}

def pinned(path,key):
    raw=path.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=PINS[key]:
        raise ValueError(f"Digest mismatch: {path.name}")
    return raw

def residuals(left,right,p):
    modes=p["MODELS"]
    ids=sorted(sid for sid in left.keys() & right.keys()
               if all("stamp" in cat[sid][3] for cat in (left,right)))
    block={sid:p["split"](right[sid][3]["xy"]) for sid in ids}
    training=[sid for sid in ids if block[sid]==1
              and all(cat[sid][3]["rate"]/np.sqrt(cat[sid][3]["variance"])>=20
                      for cat in (left,right))]
    if len(training)<20:
        raise ValueError("Insufficient profile-training support")
    profiles=[{m:p["shape"]([cat[sid][3]["stamp"] for sid in training],m) for m in modes}
              for cat in (left,right)]
    grouped={0:{},2:{}}
    for sid in ids:
        if block[sid]==1:
            continue
        a,b=[{m:p["measure"](cat[sid][3]["stamp"],profile[m],m) for m in modes}
             for cat,profile in zip((left,right),profiles,strict=True)]
        if not all(a[m] and b[m] for m in modes):
            continue
        grouped[block[sid]][sid]={m:(
            float(np.log(a[m]["rate"]/b[m]["rate"])),
            float(np.sqrt(a[m]["variance"]/a[m]["rate"]**2+b[m]["variance"]/b[m]["rate"]**2)),
        ) for m in modes}
    train,test=grouped[0],grouped[2]
    if min(len(train),len(test))<20:
        raise ValueError("Insufficient zero-point or residual support")
    zero={m:float(np.median([row[m][0] for row in train.values()])) for m in modes}
    centred={sid:{m:(row[m][0]-zero[m],row[m][1]) for m in modes} for sid,row in test.items()}
    return centred,dict(profile=len(training),zeroPoint=len(train),residuals=len(test))

def calibrate(rows,modes):
    ids=set().union(*(pool for pool in rows))
    rank=math.ceil(.95*(len(ids)+1))
    if rank>len(ids):
        raise ValueError("Insufficient calibration IDs")
    fit={}
    for m in modes:
        by_star=[[pool[sid][m] for pool in rows if sid in pool] for sid in ids]
        ratios=sorted(max(abs(e)/s for e,s in star) for star in by_star)
        floors=sorted(max(math.sqrt(max(0,(abs(e)/1.96)**2-s*s)) for e,s in star)
                      for star in by_star)
        fit[m]=dict(scale=ratios[rank-1],floor=floors[rank-1])
    return fit,ids,rank

def evaluate(rows,params):
    results={}
    for m,q in params.items():
        errors,sigmas=np.array([row[m] for row in rows.values()]).T
        for model,width in (("diagonal",1.96*sigmas),("scalar",q["scale"]*sigmas),
                            ("floor",1.96*np.hypot(sigmas,q["floor"]))):
            excess=np.maximum(0,np.abs(errors)-width)
            results.setdefault(m,{})[model]=dict(
                covered=int((excess==0).sum()),medianHalfWidth=float(np.median(width)),
                meanIntervalScore=float(np.mean(2*width+40*excess)))
    return results

def main(root,folder):
    pinned(folder/"protocollo.md","protocollo.md")
    v707=root/"BKL046-F656N-30Dor-profilo-stellare-v707/profili.py"
    pinned(v707,"profili.py")
    p=runpy.run_path(str(v707),init_globals=dict(np=np,fits=fits,WCS=WCS,Time=Time,cKDTree=cKDTree,
                                                 least_squares=least_squares))
    namespace,pin=p["namespace"],p["pinned"]
    base=namespace(root/"BKL046-F656N-30Dor-apertura-frazionaria-v704/apertura.py",p["APERTURE"])
    vis=root/"BKL046-F656N-verifica-visite-30Dor-v702"
    new=root/"BKL046-F656N-30Dor-visite-riservate-v708"
    verify=namespace(vis/"verifica.py",base["ANALYSIS"])
    select=namespace(vis/"seleziona.py",verify["SELECTION"])
    ids,tracks=select["catalogue"](vis/"gaia-mast-response.json")
    engine=namespace(root/"BKL046-NGC1850-F656N-flussi-ripetuti-v699/misura-flussi.py",p["ENGINE"])
    pam=fits.getdata(engine["checked"](root/"BKL046-SPCC-NGC1850-fotometria-v669/UVIS2wfc3_map.fits",p["PAM"]))
    engine["photometry"]=p["aperture"](base["photocall"](engine["photometry"]),base["fractions"])
    old_rows=json.loads(pin(vis/"ingressi.json",base["MANIFEST"]))
    new_rows=json.loads(pinned(new/"ingressi.json","reservedManifest"))
    old_pairs=[(r["input"],r["reference"]) for r in
               json.loads(pin(vis/"protocollo.json",verify["PROTOCOL"]))["verificationPairs"]]
    new_pairs=json.loads(pinned(new/"protocollo.json","reservedProtocol"))["pairs"]
    if {r["root"] for r in old_rows} & {r["root"] for r in new_rows}:
        raise ValueError("Calibration and verification share exposures")

    def get_pairs(base_path,rows,pairs):
        engine["FITS"]={row["root"]:(row["file"],row["sha256"]) for row in rows}
        photos={key:engine["load"](base_path,key,ids,tracks,pam)[1] for key in engine["FITS"]}
        return [residuals(photos[a],photos[b],p) for a,b in pairs]

    calibration=get_pairs(root,old_rows,old_pairs)
    params,excluded,rank=calibrate([rows for rows,_ in calibration],p["MODELS"])
    results=[]
    verification_ids=[]
    for pair,(rows,counts) in zip(new_pairs,get_pairs(new,new_rows,new_pairs),strict=True):
        kept={sid:row for sid,row in rows.items() if sid not in excluded}
        n=len(kept)
        result=dict(exposures=pair,counts=counts,excluded=len(rows)-n,retained=n)
        if n<20:
            result["status"]="insufficient_disjoint_sources"
        else:
            result.update(status="evaluated",models=evaluate(kept,params))
        results.append(result)
        verification_ids.append(set(kept))
    output=dict(schema="BKL046_F656N_PSF_INTERVAL_TRANSFER_V709",pins=PINS,
                calibrationUniqueStars=len(excluded),calibrationRank=rank,
                calibrationPairs=[dict(exposures=p,counts=c) for p,(_,c) in zip(old_pairs,calibration)],
                parameters=params,verification=results,
                sharedVerificationStars=len(verification_ids[0]&verification_ids[1]),
                scientificClosures=0)
    print(json.dumps(output,indent=2,allow_nan=False))

if __name__=="__main__":
    warnings.filterwarnings("ignore",category=FITSFixedWarning)
    main(Path(sys.argv[1]),Path(__file__).parent)