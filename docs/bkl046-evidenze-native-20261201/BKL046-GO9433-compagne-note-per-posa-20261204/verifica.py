"""Audit the fixed detector at independently catalogued companion positions."""
from collections import Counter
import json
from pathlib import Path
import runpy
import sys
import warnings

HERE=Path(__file__).parent
BASE=HERE.parent
PAIRED=BASE/"BKL046-GO9433-coppie-saturazione-fisica-20261203"
PRIOR=BASE/"BKL046-GO9433-compagne-note-controlli-20261204"
DEEP=Path("O:/BKL046-ACS11677-DEEP47TUC-v1")
SOURCE_HASH="239f3c5bf0c4350d5c95f6bf8019e578aedb8baca28ef29b642c3ea841532d11"
REPORT_HASH="c067956503529da8e5255e7f7e8d2a344a1de175e24d09a6090c653f8b9451db"

def stage(engine, protocol, sci, dq, err, primary, neighbour, support, np):
    cut, flags, noise = (engine["stamp"](plane, primary) for plane in (sci,dq,err))
    if cut is None:
        return "PRIMARY_STAMP_OUTSIDE", {}
    sky=engine["sky"](cut, flags)
    tiny=engine["tiny"]
    if sky is None or not np.isfinite(cut[tiny]).all() or not np.isfinite(noise[tiny]).all() or np.any(noise[tiny]<=0):
        return "PRIMARY_BACKGROUND_INVALID", {}
    main=float(np.sum(cut[tiny]-sky,dtype=np.float64))
    if main<=0:
        return "PRIMARY_FLUX_NONPOSITIVE", {}
    side=engine["side"]
    point=neighbour-np.rint(primary)+side
    yy,xx=np.indices(cut.shape)
    distances=np.hypot(xx-point[0],yy-point[1])
    permitted=support & (distances<=protocol["companionTolerancePixels"])
    indices=np.argwhere(permitted)
    detail=dict(primaryCenterDq=int(flags[side,side]), targetOffsetLongPixels=(point-side).tolist(),
                geometricallyPossibleCenters=len(indices))
    if not len(indices):
        return "NO_CANDIDATE_CENTER_IN_FOOTPRINT",detail
    candidates=[]
    for y,x in indices:
        if np.isfinite(cut[y,x]) and np.isfinite(noise[y,x]) and noise[y,x]>0:
            limit=max(35.,5*noise[y,x])
            signal=float(cut[y,x]-sky)
            candidates.append((y,x,signal,limit))
    if not candidates:
        return "NO_FINITE_PIXEL_WITH_ERROR", detail
    passing=[(y,x) for y,x,signal,limit in candidates if signal>=limit]
    detail["maximumCentralSignalToThreshold"]=float(max(signal/limit for _,_,signal,limit in candidates))
    if not passing:
        return "CENTRAL_SIGNAL_BELOW_THRESHOLD",detail
    shape=engine["rsq"]<=protocol["footprintRadiusPixels"]**2
    nearby=[row for row in engine["local_neighbours"](cut,flags,noise,shape,sky)
            if np.linalg.norm(np.asarray(row["offsetPixels"])-(point-side))<=protocol["companionTolerancePixels"]]
    detail["localMaximaNearProjection"]=nearby
    if not nearby:
        return "NO_STRICT_LOCAL_MAXIMUM_WITH_FINITE_CORE",detail
    unflagged=[row for row in nearby if row["dq"]==0]
    if not unflagged:
        return "LOCAL_MAXIMA_ALL_FLAGGED",detail
    if not any(row["relativeCoreFlux"]>=protocol["minimumRelativeCompanionFlux"] for row in unflagged):
        return "RELATIVE_CORE_FLUX_BELOW_THRESHOLD",detail
    return "SELECTED",detail

def main():
    from hashlib import sha256
    target=Path(sys.argv[1])
    src=PRIOR/"verifica-estesa.py"
    if sha256(src.read_bytes()).hexdigest()!=SOURCE_HASH:
        raise ValueError("Coverage source changed")
    prior=runpy.run_path(str(src))
    previous=(PRIOR/"riscontro-esteso.json").read_bytes()
    if sha256(previous).hexdigest()!=REPORT_HASH:
        raise ValueError("Catalogue comparison changed")
    previous=json.loads(previous)
    raw=prior["read"](PAIRED/"verifica.py","parent")
    setup,boundary,_=raw.decode().partition("\nrows = []")
    if not boundary:
        raise ValueError("Pinned setup boundary absent")
    ns={"__name__":"fixed_engine","__file__":str(PAIRED/"verifica.py")}
    sys.argv=[ns["__file__"],str(BASE),str(PAIRED),"O:/BKL046-ACS-WFC-runtime-7.2.0"]
    exec(compile(setup,ns["__file__"],"exec"),ns)
    np,engine,p=ns["np"],ns["scope"],ns["p"]
    from astropy.io.fits import Header
    from astropy.wcs import WCS,FITSFixedWarning
    header=Header.fromstring(prior["read"](DEEP/"drz-primary-header.fits","mosaicHeader").decode("ascii"),sep="")
    with warnings.catch_warnings():
        warnings.filterwarnings("ignore",category=FITSFixedWarning)
        mosaic=WCS(header)
    astrometry=json.loads(prior["read"](BASE/"BKL046-GO9433-picchi-HSC-astrometria-locale-20261204"/"riscontro-fit-locale.json","localAstrometry"))
    c=np.array([3600*np.cos(np.deg2rad(-72.07365)),3600])
    shift=np.asarray(astrometry["registration"]["visit01"]["translationArcsec"])/c
    import io
    catalogue=np.loadtxt(io.BytesIO(prior["read"](DEEP/"catalog.txt","catalogue")),comments="#")
    slopes, intercepts=[],[]
    for name,origin,file in prior["REGIONS"]:
        fit=json.loads(prior["read"](file,name))["registration"]
        if not fit["qualified"] or fit["reflected"]:
            raise ValueError("Registration no longer qualified")
        zero=complex(*origin)
        slope=complex(*fit["complexSlope"])
        slopes.append(slope)
        intercepts.append(complex(*fit["intercept"])+zero-slope*zero)
    slope,intercept=sum(slopes)/2,sum(intercepts)/2
    source_rows=[]
    for row in previous["entries"]:
        for case in row["cases"]:
            [source]=catalogue[catalogue[:,0]==case["deepId"],1:3]-1
            z=(complex(*source)-intercept)/slope
            world=mosaic.all_pix2world([[z.real,z.imag]],0)[0]-shift
            source_rows.append((row["source"], case, world))
    support=engine["rsq"]<=p["footprintRadiusPixels"]**2
    for _ in range(2):
        grown=support.copy()
        grown[1:,:]|=support[:-1,:]
        grown[:-1,:]|=support[1:,:]
        grown[:,1:]|=support[:,:-1]
        grown[:,:-1]|=support[:,1:]
        support=grown
    support &= engine["rsq"]>=9
    support[:2,:]=support[-2:,:]=False
    support[:,:2]=support[:,-2:]=False
    visits={"visit01":("first","sourceExtension"),"visit95":("second","targetExtension")}
    outcomes=[]
    for visit,(xy_key,chip_key) in visits.items():
        ref_root,*longs=p["visits"][visit]
        short=engine["read"](ref_root,10)
        short_wcs={chip:record[2] for chip,record in short.items()}
        del short
        for number,root in enumerate(longs):
            registration=ns["baseline"]["registration"][visit] if number==0 else ns["repeat"]["registration"][root]
            if max(row["heldOutP90Px"] for row in registration.values())>.75:
                raise ValueError("Frozen short to long registration unqualified")
            image=engine["read"](root,340)
            for ordinal,case,world in source_rows:
                reference=engine["sources"][ordinal]
                ext=reference[chip_key]
                sci,dq,wcs,_,err=image[ext]
                coord=short_wcs[ext].all_pix2world([reference[xy_key]],0)[0]
                mapped=wcs.all_world2pix([coord,world],0,quiet=True,maxiter=30,tolerance=1e-5)
                mapped+=np.asarray(registration[str(ext)]["translationPx"])
                if not np.isfinite(mapped).all():
                    raise ValueError("Nonfinite target registration")
                result,detail=stage(engine,p,sci,dq,err,*mapped,support,np)
                outcomes.append(dict(sourceOrdinal=ordinal,catalogueId=case["deepId"],visit=visit,exposure=root,
                                     expectedFromControlScreen=root in case["matchedScreeningFrames"],state=result,details=detail))
            del image
    if len(outcomes)!=54:
        raise ValueError("Expected nine catalogue candidates in six pose windows")
    mismatch=[row for row in outcomes if (row["state"]=="SELECTED")!=row["expectedFromControlScreen"]]
    if mismatch:
        raise ValueError(f"Fixed-frame selection differs: {mismatch}")
    stats=Counter(row["state"] for row in outcomes)
    payload=dict(schema="BKL046_GO9433_CATALOGUE_NEIGHBOUR_PER_EXPOSURE_V1",priorSha256=REPORT_HASH,
                 sourceSha256=SOURCE_HASH,counts=dict(stats), outcomes=outcomes,
                 falseSplitRateQualified=False,nativeExecutions=0,scientificClosures=0)
    serialized=json.dumps(payload,sort_keys=True,allow_nan=False,indent=2)+"\n"
    with target.open("x", encoding="utf-8", newline="\n") as out:
        out.write(serialized)
    print(json.dumps(stats))

if __name__=="__main__":
    main()
