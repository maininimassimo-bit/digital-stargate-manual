from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys

PHOTOMETRY="d882a44a1895be9cbbeae824fa0fb2b9f1ab6b82005f2ca0aebd2a3da582d7f7"
PHYSICAL="70c78295e1a24d59b1a6011ae05613e84f50eb32dc969516dbe388ef021a4246"


def checked(path,pin):
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=pin:
        raise ValueError(f"Pin differs: {path.name}")
    return json.loads(raw)


def grouped(rows,val):
    groups={}
    for row in rows:
        groups.setdefault(row["pair"],[]).append(row[val])
    return groups


def summarize(rows,field,np):
    values=np.asarray([r[field] for r in rows])
    grouped_values=grouped(rows,field)
    pair_medians={"/".join(map(str,pair)):float(np.expm1(np.median(xs)))
                  for pair,xs in grouped_values.items()}
    offsets=np.expm1(values)
    medians=list(pair_medians.values())
    return {"observations":len(values),"distinctPairGroups":len(pair_medians),
            "signedObservationMedian":float(np.median(offsets)),
            "p90AbsObservation":float(np.percentile(abs(offsets),90)),
            "observationsWithin10Percent":int((abs(offsets)<=.1).sum()),
            "p90AbsPairMedians":float(np.percentile(np.abs(medians),90)),
            "pairMedianOffsets":pair_medians}


def compute(targets,donors,np):
    results=[]
    for row in targets:
        same=[d["contrast"] for d in donors if d["exposure"]==row["exposure"]]
        other=[d for d in donors if d["visit"]!=row["visit"]]
        opposite=[np.median(x) for x in grouped(other,"contrast").values()]
        if min(len(same),len(opposite))<3:
            raise ValueError("Insufficient independent calibration donors")
        if row["pair"] in {d["pair"] for d in donors}:
            raise ValueError("Scored pair leaked into donor set")
        results.append(dict(row,sameExposure=row["contrast"]-float(np.median(same)),
                            oppositeVisit=row["contrast"]-float(np.median(opposite)),
                            sameExposureDonors=len(same),oppositeVisitDonorPairs=len(opposite)))
    return {f:summarize(results,f,np) for f in ("contrast","sameExposure","oppositeVisit")},results


def main(photometry,physical,deps,protocol,out):
    sys.path.insert(0,str(deps))
    import numpy as np
    pairs=checked(photometry,PHOTOMETRY)["rows"]
    physical_rows=checked(physical,PHYSICAL)["rows"]
    indexed={(r["exposure"],tuple(r["pair"])):r for r in physical_rows}
    had_saturation={key[1] for key,r in indexed.items() if r.get("state")=="MEASURED" and
                    (r["primaryCoreDq"]["centerPixelBits"]|r["companionCoreDq"]["centerPixelBits"])&256}
    records=[]
    for m in pairs:
        uid=tuple(m["pair"])
        r=indexed[m["exposure"],uid]
        exposed=m["primaryCenterFullWell"]
        if exposed!=bool(r["primaryCoreDq"]["centerPixelBits"]&256):
            raise ValueError("Saturation cohort differs")
        fit=m["measurements"]["maskedUnion"]
        if fit["short"]["state"]!=fit["long"]["state"] or fit["long"]["state"]!="MEASURED":
            raise ValueError("Unexpected missing fit in the common support")
        raw=fit["longVsShortFluxRatioOfCompanionToPrimary"]
        if not np.isfinite(raw) or raw<=-1:
            raise ValueError("Invalid measured contrast")
        records.append(dict(pair=uid,visit=r["visit"],exposure=m["exposure"],
                            contrast=float(np.log1p(raw)),saturated=exposed,
                            eligible=(uid not in had_saturation and
                                r["primaryCoreDq"]["centerPixelBits"]==0 and
                                r["companionCoreDq"]["centerPixelBits"]==0)))
    targets=[r for r in records if r["saturated"]]
    donors=[r for r in records if r["eligible"]]
    if len(targets)!=15 or len({r["pair"] for r in targets})!=4:
        raise ValueError("Frozen cohort differs")
    central, details=compute(targets,donors,np)
    sensitivity={}
    for pair in sorted({r["pair"] for r in donors}):
        reduced=[row for row in donors if row["pair"]!=pair]
        sample,_=compute(targets,reduced,np)
        sensitivity["/".join(map(str,pair))]=sample
    result={"central":central,"leaveOneDonorPairOut":sensitivity,"scoreDetails":details,
            "donorObservations":len(donors),"donorPairs":len(sensitivity),
            "targetVisits":Counter(row["visit"] for row in targets),
            "protocolSha256":sha256(protocol.read_bytes()).hexdigest(),
            "scientificClosures":0,"nativeExecutions":0}
    with out.open("x",encoding="utf-8",newline="\n") as f:
        json.dump(result,f,indent=2,sort_keys=True,allow_nan=False)
        f.write("\n")


if __name__=="__main__":
    main(*(Path(value) for value in sys.argv[1:]))
