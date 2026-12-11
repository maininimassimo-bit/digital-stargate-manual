"""Evaluate the catalogued PS1 pair in the four fixed ZTF exposures."""
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys
import warnings

from astropy.wcs import FITSFixedWarning
import numpy as np


HERE=Path(__file__).resolve().parent
BASE=HERE.parent
SEARCH=BASE/"BKL046-ZTF-Trifida-Ricerca-Compagna-20261209"/"verifica.py"
SEARCH_PIN="889a8c83ae6a82d12dadb863d5741fb421780659c0f9596e03a7fbedaf7f4378"


def pinned(path,expected):
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=expected:
        raise ValueError(f"Unexpected frozen input: {path.name}")
    return raw


def candidate(scene,entry,roster,reference,parent,search,core,centre):
    image,dq,wcs,hdr=scene
    primary,secondary=entry["primary"],entry["secondary"]
    ids=set(primary["gaiaCandidates"]+secondary["gaiaCandidates"])
    psy=reference.world_to_pixel_values(primary["ra"],primary["dec"])
    xp=(primary["ra"]-centre[0])*3600*np.cos(np.deg2rad(centre[1]))
    yp=(primary["dec"]-centre[1])*3600
    sector=[int((xp+450)//225),int((yp+450)//225)]
    groups=sum(sector)%2
    train=[]
    for row in roster:
        if row["gaiaSource"] in ids or sum(row["sector"])%2==groups:
            continue
        stamp=parent["stamp"](scene,row,reference,core)
        if stamp is not None:
            train.append(stamp)
    facts=dict(exposure=hdr["FILENAME"],primaryPS1=primary["ps1"],secondaryPS1=secondary["ps1"],train=len(train))
    target=parent["stamp"](scene,dict(gaiaSource=primary["gaiaCandidates"][0],peak=psy,sector=sector),reference,core)
    if target is None or len(train)<5:
        return dict(facts,state="NO_FIXED_SUPPORT")
    x0,y0=wcs.world_to_pixel_values(primary["ra"],primary["dec"])
    x1,y1=wcs.world_to_pixel_values(secondary["ra"],secondary["dec"])
    target_offset=np.asarray([y1-y0,x1-x0])
    magnitude=float(np.linalg.norm(target_offset))
    if not 1<=magnitude<=4:
        return dict(facts,state="OUTSIDE_SEARCH_GRID",catalogSeparationPixel=magnitude)
    score=[]
    for index,row in enumerate(train):
        heldout=search["central_model"](train[:index]+train[index+1:])
        scan=search["scanner"](row,heldout,parent)
        score.append(search["winner"](row["pixels"][scan[2]],row["anchorFlux"],scan)["score"])
    threshold=max(0.,float(np.quantile(score,search["NULL_QUANTILE"],method="higher")))
    model=search["central_model"](train)
    scan=search["scanner"](target,model,parent)
    valid=scan[2]
    phot=target["pixels"][valid]
    blind=search["winner"](phot,target["anchorFlux"],scan)
    position_error=float(np.linalg.norm(blind["offset"]-target_offset))
    index=parent["shifted"](model,target_offset)[valid]
    design=np.column_stack([model[valid],index,np.ones(phot.shape)])
    if np.linalg.matrix_rank(design)!=3:
        raise ValueError("Degenerate known-centre control")
    fit=np.linalg.lstsq(design,phot,rcond=None)[0]
    ratio=float(fit[1]/fit[0]) if fit[0]>0 else None
    return dict(facts,state="EVALUATED",threshold=threshold,predictedOffsetYXPixel=target_offset.tolist(),
        bestOffsetYXPixel=blind["offset"],score=blind["score"],detected=blind["score"]>threshold,
        located=blind["score"]>threshold and position_error<=search["LOCALIZATION_TOLERANCE"],
        positionErrorPixel=position_error,forcedFluxRatio=ratio,referencePS1FluxRatio=entry["rFluxRatio"],
        forcedSecondaryDN=float(fit[1]),forcedPrimaryDN=float(fit[0]))


def main(root):
    warnings.filterwarnings("ignore",category=FITSFixedWarning)
    pinned(SEARCH,SEARCH_PIN)
    search=runpy.run_path(str(SEARCH))
    parent_path=search["PARENT"]/"verifica.py"
    pinned(parent_path,search["CODE"])
    parent=runpy.run_path(str(parent_path))
    pinned(parent["PER_EPOCH"],parent["PER_EPOCH_PIN"])
    pinned(parent["PER_EPOCH"].with_name("verifica.py"),parent["HELPER_PIN"])
    api=runpy.run_path(str(parent["PER_EPOCH"]))
    first,initial,later=api["scene_pairs"](root)
    core=api["load_engines"](root)[0]
    reference=initial[0][2]
    plan=json.loads(pinned(HERE/"piano-ps1.json","a3ed1010adec9b8d623a45cb0ee34774bd56cfc0c2e1af50808a75feb6ed3a2b"))
    strict=json.loads(pinned(HERE/"piano.json","e848f35aa733a18ed2ee32e387e779f2bf51d778608e537f8093bd2c7febc266"))
    crowded=json.loads(pinned(HERE/"piano-affollate.json","c3eb638875b73962e2bb53fdfdda159a049ad0c303354c040ac8a49e8581c7b7"))
    roster=first["roster"](root,reference)
    tests=[candidate(scene,entry,roster,reference,parent,search,core,first["CENTRE"])
           for scene in [*initial,*later] for entry in plan["cohort"]]
    return dict(schema="BKL046_TRIFID_RESOLVED_PS1_PAIR_FOUR_EPOCH_TEST_V1",
        dualGaiaPS1Candidates=len(strict["cohort"])+len(crowded["cohort"]),
        ps1PairCandidates=len(plan["cohort"]), secondaryGaiaConfirmed=sum(bool(row["secondary"]["gaiaCandidates"])
            for row in plan["cohort"]), pairReports=tests, useSimulatedCompanions=False,
        notGravitationalAssociationTest=True, nativeExecutions=0, scientificClosure=False)


if __name__=="__main__":
    print(json.dumps(main(Path(sys.argv[1])),sort_keys=True,allow_nan=False))
