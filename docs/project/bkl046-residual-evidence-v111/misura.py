"""Apply the frozen v109 aperture and held-out CCD estimator to all eight pairs."""
from collections import Counter
from hashlib import sha256
import json
from math import comb, exp, isfinite, log
from pathlib import Path
from statistics import median
import sys

PLAN="3fa3f5f7f68cb4c898f827acda24917694f81b6ba5fa6f077ffe9c7545949684"


def read(path, pin):
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=pin:
        raise ValueError(f"Unexpected SHA256 for {path}")
    return raw


def obj(path,pin):
    return json.loads(read(path,pin))


def module(path,pin):
    scope={"__name__":"locked_module"}
    exec(compile(read(path,pin),str(path),"exec"),scope)
    return scope


def write(path,value):
    raw=(json.dumps(value,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
    with path.open("xb") as output:
        output.write(raw)
    assert path.read_bytes()==raw
    return sha256(raw).hexdigest()


def group(rows):
    return dict(n=len(rows),negative=sum(row["fractional"]<0 for row in rows),
                medianSignedFractionalDifference=median(row["fractional"] for row in rows) if rows else None,
                withinOneSigma=sum(row["z2"]<=1 for row in rows),
                withinTwoSigma=sum(row["z2"]<=4 for row in rows))


def measure(field,acq,science,dep,program,mask,rows,raw,plan):
    left,right=field["runs"]
    a,b=([dep["load"](science/"frames",row,acq["confidence"])
          for row in acq["frames"] if row["run"]==run] for run in (left,right))
    assert len(a)==len(b)==4
    date,={row["utc"] for row in field["files"] if row["run"]==left}
    tiles,audit=mask["angular_mask"](rows,raw,date,plan["backgroundGaiaMaskArcsec"])
    np=dep["np"]
    epoch=dep["Time"](date,format="isot",scale="utc").jyear
    cat,ra,dec,mag,proper=program["catalogue"](raw,epoch,np)
    coords=program["vector"](ra,dec,np)
    sky=dep["SkyCoord"](ra,dec,unit="deg")
    geometry=program["vector"](*np.array([row["sky"] for row in tiles]).reshape(-1,2).T,np)
    dy,dx=np.mgrid[-12:13,-12:13]
    design=np.stack([np.ones_like(dx),dx,dy],axis=-1)
    ring=(dx*dx+dy*dy>=8**2)&(dx*dx+dy*dy<=12**2)
    aperture=(abs(dx)<=3)&(abs(dy)<=3)
    assert aperture.sum()==49 and ring.sum()==248
    pinv=np.linalg.pinv(design[ring])
    check=4+dx*.5+dy*.25+aperture*11
    assert abs(program["sky_plane_flux"](check,design,pinv,ring,aperture,np)-539)<1e-8
    isolation=np.cos(np.deg2rad(plan["candidateIsolationArcsec"]/3600))
    counts=Counter()
    by_ccd=Counter()
    output=[]
    for i,star in enumerate(cat):
        bucket=next((j for j,(lo,hi) in enumerate(plan["brightnessBins"]) if lo<=mag[i]<hi),None)
        if bucket is None:
            counts["MAGNITUDE"]+=1
            continue
        if not proper[i]:
            counts["PROPER_MOTION"]+=1
            continue
        if len(program["project_near"](i,coords,isolation,np))!=1:
            counts["CATALOGUE_NEIGHBOR"]+=1
            continue
        reason,obs=program["photometry"](a,b,sky[i],dep,dx,dy)
        if reason:
            counts[reason]+=1
            continue
        ccd,x,y,p,q=obs
        by_ccd[ccd]+=1
        samples=program["local_tiles"](coords[i],y,tiles,geometry,plan,np)
        if len(samples)!=plan["calibrationTiles"]:
            counts["LOCAL_CALIBRATORS"]+=1
            continue
        left_flux,right_flux=(program["sky_plane_flux"](patch,design,pinv,ring,aperture,np)
                             for patch in (p,q))
        assert isfinite(left_flux) and isfinite(right_flux)
        counts["ACCEPTED_APERTURE"]+=1
        output.append(dict(sourceId=star["source_id"],ccd=ccd,x=x,y=y,bin=bucket,
                           fluxA=left_flux,fluxB=right_flux,
                           tiles=[(t["ccd"],*t["center"]) for t in samples]))
    assert sum(counts.values())==len(cat)
    return output,tiles,dict(counts=counts,geometryAndQualityByCCD=by_ccd,mask=audit)


def score(stars,tiles,plan,floor):
    index={(t["ccd"],*t["center"]):t["apertures"]["7"] for t in tiles}
    positive=[row for row in stars if min(row["fluxA"],row["fluxB"])>0]
    scored=[]
    folds=[]
    for ccd in (1,2,3,4):
        test=[row for row in positive if row["ccd"]==ccd]
        train=[row for row in positive if row["ccd"]!=ccd]
        detectors=sorted({row["ccd"] for row in train})
        summary=dict(ccd=ccd,positiveTest=len(test),trainingStars=len(train),trainingCCDs=detectors)
        if not test or len(train)<plan["minPhotometricTrainingStars"] or len(detectors)<plan["minNonemptyTrainingCCDs"]:
            folds.append(dict(summary,scored=0))
            continue
        scale=exp(median(log(row["fluxA"]/row["fluxB"]) for row in train))
        for row in test:
            a,b=row["fluxA"],scale*row["fluxB"]
            average=(a+b)/2
            d2=(a-b)**2/2
            covariance=[index[key] for key in row["tiles"]]
            background=median((c["varA"]+scale**2*c["varB"]-2*scale*c["cross"])/2 for c in covariance)
            assert background>0
            scored.append(dict(row,scale=scale,fractional=(a-b)/average,
                               z2=d2/(background+(average*floor)**2),backgroundZ2=d2/background))
        folds.append(dict(summary,scored=len(test),scale=scale))
    assert len(scored)==sum(row["scored"] for row in folds)
    return scored,folds,len(stars)-len(positive)


def main(root,survey,deps,base,tiles_pin,catalog_pin):
    plan=obj(root/"protocollo-misura.json",PLAN)
    design=obj(survey/"protocollo.json",plan["prospectivePlanSha256"])
    assert design["minCCD2Stars"]==12 and design["noReplacementAfterFreeze"]
    fields=obj(survey/"coorte.json",plan["cohortSha256"])["fields"]
    acquisition=obj(survey/"acquisizione.json",plan["acquisitionSha256"])
    historical=base/"BKL046-IGAPS-fotometria-trasferita-2003-v1"
    protocol=obj(historical/"protocollo.json",plan["historicMeasurementPlanSha256"])
    historic=obj(historical/"riepilogo.json",plan["trainingSummarySha256"])
    floor=historic["frozenFloor2013"]
    assert floor==median(historic["priorFloors2013"].values()) and not historic["transferredTermRefitOn2003"]
    sys.path.insert(0,str(deps))
    from astropy.utils import iers
    iers.conf.auto_download=False
    program=module(base/"BKL046-IGAPS-applicazione-fotometria-v1"/"misura.py",plan["photometryProgramSha256"])
    mask=module(base/"BKL046-IGAPS-sensibilita-Gaia-v1"/"misura.py",plan["maskProgramSha256"])
    helper=program["load_helpers"](base,plan["pairMeasureSha256"],deps)
    helper["MAP"]=survey
    backgrounds=obj(root/"finestre.json",tiles_pin)["fieldMeasurements"]
    catalogues={row["field"]:row for row in obj(root/"cataloghi.json",catalog_pin)}
    assert set(backgrounds)==set(catalogues)=={field["family"] for field in fields}
    aggregates=[]
    detail={}
    for field in fields:
        name=field["family"]
        row=catalogues[name]
        raw=read(root/(name+".csv"),row["sha256"])
        read(root/(name+".vot"),row["votableSha256"])
        read(root/(name+".adql"),row["querySha256"])
        stars,tiles,selection=measure(field,acquisition,survey,helper,program,mask,
                                       backgrounds[name],raw,protocol)
        final,folds,nonpositive=score(stars,tiles,protocol,floor)
        by_ccd=[dict(ccd=ccd,**group([s for s in final if s["ccd"]==ccd])) for ccd in (1,2,3,4)]
        by_mag=[dict(bin=i,**group([s for s in final if s["bin"]==i])) for i in (0,1)]
        aggregates.append(dict(field=name,runs=field["runs"],night=field["night"],selection=selection,
                              byCCD=by_ccd,byMagnitude=by_mag,overall=group(final),
                              folds=folds,nonpositive=nonpositive))
        detail[name]={"apertures":stars,"scored":final}
        print(name,by_ccd[1],flush=True)
    assert len(aggregates)==8 and len({row["night"] for row in aggregates})==8
    ccd2=[row["byCCD"][1] for row in aggregates]
    evaluable=all(row["n"]>=12 for row in ccd2)
    negatives=sum(row["n"]>=12 and row["medianSignedFractionalDifference"]<0 for row in ccd2)
    p_value=sum(comb(8,k) for k in range(negatives,9))/256 if evaluable else None
    detail_pin=write(root/"misure.json",detail)
    result=dict(schema=plan["schema"],axis="NOISE_FLUX/3",designSha256=plan["prospectivePlanSha256"],
                measurementPlanSha256=PLAN,cohortSha256=plan["cohortSha256"],catalogueSha256=catalog_pin,
                windowsSha256=tiles_pin,detailsSha256=detail_pin,frozenFloor2013=floor,
                fields=aggregates,evaluable=evaluable,negativeEligiblePairs=negatives,
                eligiblePairs=sum(row["n"]>=12 for row in ccd2),oneSidedExactP=p_value,
                directionalReplication=evaluable and negatives>=7,scientificClosure=False,pixInsightStarted=False)
    print(write(root/"riepilogo.json",result))


if __name__=="__main__":
    *paths,windows,catalog=sys.argv[1:]
    main(*map(Path,paths),windows,catalog)
