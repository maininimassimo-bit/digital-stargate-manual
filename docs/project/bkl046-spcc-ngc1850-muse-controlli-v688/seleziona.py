"""Freeze comparison-star selection without using their synthetic colours."""
import hashlib
import json
from pathlib import Path
import sys
import warnings

TARGET="4661271076597871488"
EXCLUDED={TARGET,"4661271072268077952","4661271076629345152"}
REG="ff505c442b5981c9362d8218764c3b2a662edfbcb20acf4e8aa56160ca4de6cc"
GAIA="83d15dbde6f4db54b5a32072503022eac270dd9856606e9d0ac4b4e2ea6cc3a8"


def checked(path,pin):
    raw=path.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=pin:
        raise ValueError(f"Hash mismatch: {path.name}")
    return raw


def select(root):
    visits_path=root/"BKL046-SPCC-NGC1850-MUSE-epoche-v686"
    report=json.loads(checked(visits_path/"riscontro.json",REG))
    indices=(0,2,3)
    visits=[report["products"][i] for i in indices]
    holdout=[{p["sourceId"]:p for p in v["diagnostic"]["holdoutCorrected"]} for v in visits]
    common=set.intersection(*(set(rows) for rows in holdout))-EXCLUDED
    entries={}
    gaia=checked(root/"BKL046-SPCC-WFC3-conteggi-v667/ngc1850-gaia-asu.tsv",GAIA)
    for line in gaia.decode().splitlines():
        terms=line.split("\t")
        sid=terms[0].strip()
        if not sid.isdecimal():
            continue
        try:
            ra,dec,mag=map(float,(terms[1],terms[2],terms[5]))
        except ValueError:
            continue
        entries[sid]=[ra,dec,mag]
    cand=[]
    ref=np.array(entries[TARGET])
    skies=np.array(list(entries.values()))
    east=np.cos(np.deg2rad(ref[1]))
    for sid in sorted(common):
        x=np.array(entries[sid])
        d=np.hypot((skies[:,0]-x[0])*east,skies[:,1]-x[1])*3600
        nearby=d[(d>0)&(skies[:,2]<x[2]+2)]
        sep=float(np.hypot((x[0]-ref[0])*east,x[1]-ref[1])*3600)
        candidate=dict(id=sid,g=float(x[2]),targetDistanceArcsec=sep,
                       nearestGaiaWithinDeltaG2Arcsec=float(nearby.min()),
                       maxAlignmentResidualArcsec=max(row[sid]["residualArcsec"] for row in holdout))
        candidate["eligible"]=bool(14.5<=x[2]<=18.5 and 2.4<=sep<=36 and nearby.min()>=1.35
                               and candidate["maxAlignmentResidualArcsec"]<=.20)
        cand.append(candidate)
    chosen=sorted((x for x in cand if x["eligible"]),
                  key=lambda x:(abs(x["g"]-ref[2]),x["targetDistanceArcsec"],x["id"]))[:5]
    if len(chosen)<3:
        raise ValueError(f"Insufficient eligible controls: {chosen}")
    epochs=[]
    for i,visit,rows in zip(indices,visits,holdout,strict=True):
        field=checked(visits_path/f"campo-{i+1}.fits",visit["fieldPin"])
        with fits.open(io.BytesIO(field),memmap=False) as image:
            wcs=WCS(image["DATA"].header,naxis=2)
        points=[dict(sourceId=s["id"],xy=rows[s["id"]]["predictedXY"],
                     center=wcs.all_pix2world([rows[s["id"]]["predictedXY"]],0)[0].tolist())
                for s in chosen]
        epochs.append(dict(product=visit["product"],midUtc=visit["midUtc"],centers=points))
    return dict(schema="BKL046-comparison-selection-v688",target=TARGET,
                candidates=cand,selected=chosen,epochs=epochs)


if __name__=="__main__":
    sys.path.insert(0,sys.argv[2])
    import numpy as np
    import io
    from astropy.io import fits
    from astropy.wcs import FITSFixedWarning,WCS
    warnings.filterwarnings("ignore",category=FITSFixedWarning)
    print(json.dumps(select(Path(sys.argv[1])),indent=2,allow_nan=False))
