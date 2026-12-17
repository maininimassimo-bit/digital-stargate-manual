"""Count long-exposure detections in GO-9433 controls fixed by both short poses."""
from collections import Counter, defaultdict
from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path
import sys


HERE=Path(__file__).resolve().parent
BASE=HERE.parent
PAIRED=BASE/"BKL046-GO9433-coppie-saturazione-fisica-20261203"
PARENT="804149208b08aad11c69ceaa4141273c16dab5ef3b75b31c73eb4cc2f180dee8"


def need(ok,message):
    if not ok:
        raise ValueError(message)


def main():
    report=Path(sys.argv[1])
    raw=(PAIRED/"verifica.py").read_bytes()
    need(sha256(raw).hexdigest()==PARENT,"Pinned measurement source changed")
    setup,marker,_=raw.decode().partition("\nrows = []")
    need(marker,"Frozen setup boundary absent")
    ns={"__name__":"negative_control","__file__":str(PAIRED/"verifica.py")}
    original_argv=sys.argv
    try:
        sys.argv=[str(PAIRED/"verifica.py"),str(BASE),str(PAIRED),"O:/BKL046-ACS-WFC-runtime-7.2.0"]
        exec(compile(setup,ns["__file__"],"exec"),ns)
    finally:
        sys.argv=original_argv

    np=ns["np"]
    engine=ns["scope"]
    protocol=ns["p"]
    radius=protocol["footprintRadiusPixels"]
    disk=engine["rsq"]<=radius*radius
    tiny=engine["tiny"]
    by_visit={"visit01":("first","sourceExtension"),"visit95":("second","targetExtension")}
    refs=engine["sources"]
    need(len(refs)==1682,"Control ordinals must use the frozen unflagged catalogue")
    exclusions={i for pair in ns["short_pairs"] for i in pair["sourceOrdinals"]}
    short_wcs={}
    qualified={}
    least_snr=100

    def detect(a,dq,err,position):
        cut,flags,sigma=(engine["stamp"](plane,position) for plane in (a,dq,err))
        if cut is None:
            return None,"EDGE"
        sky=engine["sky"](cut,flags)
        if sky is None or not np.isfinite(cut[tiny]).all() or not np.isfinite(sigma[tiny]).all() or np.any(sigma[tiny]<=0):
            return None,"BACKGROUND"
        flux=float(np.sum(cut[tiny]-sky,dtype=np.float64))
        if flux<=0:
            return None,"FLUX"
        peaks=engine["local_neighbours"](cut,flags,sigma,disk,sky)
        selected=[p for p in peaks if p["dq"]==0 and p["relativeCoreFlux"]>=protocol["minimumRelativeCompanionFlux"]]
        snr=flux/float(np.linalg.norm(sigma[tiny].astype(np.float64)))
        core=int(flags[engine["side"],engine["side"]])
        return (selected,snr,core),None

    for visit,(xy_key,chip_key) in by_visit.items():
        data=engine["read"](protocol["visits"][visit][0],10)
        short_wcs[visit]={i:x[2] for i,x in data.items()}
        accepted=set()
        for i,row in enumerate(refs):
            if i in exclusions or row["firstCoreFlags"] or row["secondCoreFlags"]:
                continue
            sci,dq,_,_,err=data[row[chip_key]]
            value,_=detect(sci,dq,err,row[xy_key])
            if value is not None and not value[0] and value[1]>=least_snr and value[2]==0:
                accepted.add(i)
        qualified[visit]=accepted
        del data

    control=sorted(qualified["visit01"]&qualified["visit95"])
    need(control,"No eligible short-exposure controls")
    measured=[]
    excluded=Counter()
    for visit,(xy_key,chip_key) in by_visit.items():
        _,*longs=protocol["visits"][visit]
        for j,root in enumerate(longs):
            registration=ns["baseline"]["registration"][visit] if j==0 else ns["repeat"]["registration"][root]
            need(max(x["heldOutP90Px"] for x in registration.values())<=.75,"Held-out registration failed")
            long=engine["read"](root,340)
            for ext in (1,2):
                sci,dq,wcs,_,err=long[ext]
                group=[i for i in control if refs[i][chip_key]==ext]
                if not group:
                    continue
                xy=np.array([refs[i][xy_key] for i in group])
                w0=short_wcs[visit][ext]
                shift=np.asarray(registration[str(ext)]["translationPx"])
                positions=wcs.all_world2pix(w0.all_pix2world(xy,0),0,quiet=True,maxiter=30,tolerance=1e-5)+shift
                for index,pos in zip(group,positions,strict=True):
                    if not np.isfinite(pos).all():
                        excluded["WCS"]+=1
                        continue
                    data,error=detect(sci,dq,err,pos)
                    if data is None:
                        excluded[error]+=1
                        continue
                    peaks,_,flag=data
                    relative=[]
                    common_grid=[]
                    if peaks:
                        coords=np.rint(pos)+np.array([p["offsetPixels"] for p in peaks])-shift
                        back=w0.all_world2pix(wcs.all_pix2world(coords,0),0,quiet=True,maxiter=30,tolerance=1e-5)
                        finite=np.isfinite(back).all()
                        need(finite,"Unexpected nonfinite inverse WCS")
                        relative=(back-np.asarray(refs[index][xy_key])).tolist()
                        first=short_wcs["visit01"][refs[index]["sourceExtension"]]
                        world=w0.all_pix2world(back,0)
                        projected=first.all_world2pix(world,0,quiet=True,maxiter=30,tolerance=1e-5)
                        need(np.isfinite(projected).all(),"Unexpected nonfinite cross-visit WCS")
                        common_grid=(projected-np.asarray(refs[index]["first"])).tolist()
                    measured.append(dict(visit=visit,exposure=root,sourceOrdinal=index,
                                         centerDq=flag,selectedPeakOffsetsShortGrid=relative,
                                         selectedPeakOffsetsVisit01Grid=common_grid))
            del long

    reason_counts={}
    for name,predicate in (("primaryCenterFullWell",lambda bits:bits&256),("noDqAtCenter",lambda bits:bits==0),
                           ("otherCenterFlagsWithoutFullWell",lambda bits:bits!=0 and not(bits&256))):
        rows=[row for row in measured if predicate(row["centerDq"])]
        reason_counts[name]=dict(observations=len(rows),sources=len({r["sourceOrdinal"] for r in rows}),
                               observationsWithPeak=sum(bool(r["selectedPeakOffsetsShortGrid"]) for r in rows),
                               sourcesWithPeak=len({r["sourceOrdinal"] for r in rows if r["selectedPeakOffsetsShortGrid"]}))
    collected=defaultdict(list)
    for row in measured:
        if row["selectedPeakOffsetsShortGrid"]:
            collected[(row["visit"],row["sourceOrdinal"])].append(row["selectedPeakOffsetsShortGrid"])
    recurring=[(visit,i) for (visit,i),sets in sorted(collected.items())
               if any(np.linalg.norm(np.asarray(x)-y)<=1 for a,b in combinations(sets,2) for x in a for y in b)]
    common=defaultdict(list)
    for row in measured:
        common[row["sourceOrdinal"]].append((row["visit"],row["selectedPeakOffsetsVisit01Grid"]))
    cross=[]
    for i,entries in sorted(common.items()):
        separations=[float(np.linalg.norm(np.asarray(x)-y)) for (u,a),(v,b) in combinations(entries,2)
                     if u!=v for x in a for y in b]
        if separations:
            cross.append(dict(sourceOrdinal=i,minimumSeparationPixels=min(separations),matchesAtOnePixel=min(separations)<=1))
    result=dict(schema="BKL046_GO9433_TWO_SHORT_REFERENCE_QUIET_CONTROL_V1",parentCodeSha256=PARENT,
                minimumCoreSignalToDiagonalError=least_snr,shortReferenceControls=len(control),
                excludedKnownPairOrdinals=len(exclusions),controlOrdinals=control,
                measuredLongObservations=len(measured),excludedLong=dict(excluded),summary=reason_counts,
                recurringPeakSourceVisits=[dict(visit=v,sourceOrdinal=i) for v,i in recurring],crossVisitPeakChecks=cross,
                rows=[r for r in measured if r["selectedPeakOffsetsShortGrid"]],
                isolatedTruthQualified=False,falseSplitRateQualified=False,nativeExecutions=0,scientificClosures=0)
    with report.open("x",encoding="utf-8",newline="\n") as out:
        json.dump(result,out,sort_keys=True,indent=2,allow_nan=False)
        out.write("\n")
    print(json.dumps({k:v for k,v in result.items() if k not in ("rows","recurringPeakSourceVisits")}))
    print(f"Recurring source-visits: {len(recurring)}")


if __name__=="__main__":
    main()