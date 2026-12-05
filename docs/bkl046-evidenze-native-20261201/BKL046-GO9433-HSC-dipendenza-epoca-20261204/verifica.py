"""Check whether per-visit HSC astrometry alters the unmatched GO-9433 associations."""
from collections import defaultdict
import csv
from hashlib import sha256
import io
from itertools import combinations
import json
from math import cos, dist, isfinite, radians
from pathlib import Path
from statistics import median
import sys


HERE = Path(__file__).resolve().parent
BASE = HERE.parent
DETAIL = BASE / "BKL046-GO9433-picchi-HSC-programmi-indipendenti-20261204"
LOCAL = BASE / "BKL046-GO9433-picchi-HSC-astrometria-locale-20261204"
PINS = {
    "local":"a288d36efb9c8e8013a8a3e75df4e643c3bafd98413efa225211c3e08c1d797c",
    "prior":"aa7d954b8c5ff16fd85ffaa729382de856d19af46c8f68a6bb4dfe00fa152bc5",
}
CENTER = (5.59616,-72.07365)
RADIUS = .15
DAYSPERYEAR = 365.25


def need(ok,reason):
    if not ok:
        raise ValueError(reason)


def pinned(path,pin):
    raw=path.read_bytes()
    need(sha256(raw).hexdigest()==pin,"HSC input hash changed")
    return raw


def local(coords):
    return ((coords[0]-CENTER[0])*3600*cos(radians(CENTER[1])),(coords[1]-CENTER[1])*3600)


def line_at_epoch(detections, epoch):
    """Use annual slopes from pairs at least one year apart."""
    points=[((row["mjd"]-epoch)/DAYSPERYEAR,*row["position"]) for row in detections]
    slopes=[((y[1]-x[1])/(y[0]-x[0]),(y[2]-x[2])/(y[0]-x[0]))
            for x,y in combinations(points,2) if abs(y[0]-x[0])>=1]
    if len(detections)<4 or len({row["programme"] for row in detections})<2 or not slopes:
        return None
    motion=tuple(median(slope[i] for slope in slopes) for i in (0,1))
    at_epoch=tuple(median(row[i+1]-motion[i]*row[0] for row in points) for i in (0,1))
    residuals=[dist(row[1:],tuple(value+t*row[0] for value,t in zip(at_epoch,motion))) for row in points]
    return dict(position=at_epoch, descriptiveSlopeMasPerYear=[1000*value for value in motion],
                medianFitResidualArcsec=median(residuals), earliestMjd=min(row["mjd"] for row in detections),
                latestMjd=max(row["mjd"] for row in detections))


def main():
    report=Path(sys.argv[1])
    local_fit=json.loads(pinned(LOCAL/"riscontro-fit-locale.json",PINS["local"]))
    prior=json.loads(pinned(DETAIL/"riscontro.json",PINS["prior"]))
    sources={row["occurrence"]:row for row in prior["rows"]}
    detectors={}
    for index,row in sources.items():
        path=DETAIL/f"occurrence-{index}-detail.csv"
        raw=pinned(path,row["queryResponses"]["detail"]["sha256"])
        data=list(csv.DictReader(io.StringIO(raw.decode("utf-8-sig"))))
        need(len(data)==row["queryResponses"]["detail"]["rows"],"HSC detailed row count changed")
        for item in data:
            cat_id=int(item["CatID"])
            need(cat_id not in detectors or detectors[cat_id]==item,"Discrepant repeated catalogue row")
            detectors[cat_id]=item

    epochs=defaultdict(set)
    visits=defaultdict(lambda:defaultdict(list))
    for item in detectors.values():
        if item["Filter"]!="F606W" or item["Detector"]!="ACS/WFC" or item["Det"]!="Y" or item["AbsCorr"]!="Y":
            continue
        name=item["ImageName"].casefold().split("_")
        need(len(name)>=5 and name[0]=="hst" and name[1]==item["PropID"],"HSC visit name changed")
        mjd=(float(item["StartMJD"])+float(item["StopMJD"]))/2
        if name[1]=="9433":
            epochs["visit"+name[2]].add(mjd)
            continue
        source_position=local((float(item["SourceRA"]),float(item["SourceDec"])))
        need(all(isfinite(value) for value in (*source_position,mjd)),"Invalid HSC astrometry")
        visits[int(item["MatchID"])][tuple(name[1:3])].append((mjd,*source_position))
    need(all(len(epochs[key])==1 for key in ("visit01","visit95")),"Expected one HSC F606W timestamp per GO-9433 visit")
    output=[]
    for row in local_fit["occurrences"]:
        event=sources[row["occurrence"]]
        epoch=next(iter(epochs[event["visit"]]))
        target=tuple(x+shift for x,shift in zip(local(event["skyDegrees"]),
                                    local_fit["registration"][event["visit"]]["translationArcsec"]))
        candidates=[]
        for candidate in row["correctedRanking"]:
            match_id=candidate["matchId"]
            catalogue=[dict(programme=programme,visit=visit,mjd=median([entry[0] for entry in points]),
                           position=tuple(median([point[i] for point in points]) for i in (1,2)))
                       for (programme,visit),points in sorted(visits[match_id].items())]
            nearest=min(catalogue,key=lambda item:dist(target,item["position"]),default=None)
            near_epoch=min(catalogue,key=lambda item:abs(item["mjd"]-epoch),default=None)
            motion=line_at_epoch(catalogue,epoch)
            without=[]
            if motion is not None:
                for programme in sorted({item["programme"] for item in catalogue}):
                    fit=line_at_epoch([item for item in catalogue if item["programme"]!=programme],epoch)
                    if fit is not None:
                        without.append(dist(target,fit["position"]))
            candidates.append(dict(matchId=match_id, summaryDistanceArcsec=candidate["arcsec"],
                                   visits=len(catalogue), programmes=len({item["programme"] for item in catalogue}),
                                   nearestIndividualVisitDistanceArcsec=dist(target,nearest["position"]) if nearest else None,
                                   nearestToEpochDeltaYears=abs(near_epoch["mjd"]-epoch)/DAYSPERYEAR if near_epoch else None,
                                   nearestToEpochDistanceArcsec=dist(target,near_epoch["position"]) if near_epoch else None,
                                   modeledAtEpochDistanceArcsec=dist(target,motion["position"]) if motion else None,
                                   fit=motion, leaveProgrammeOutDistancesArcsec=without))
        output.append(dict(occurrence=row["occurrence"],visit=event["visit"],go9433MidMjd=epoch,candidates=candidates))
    result=dict(schema="BKL046_GO9433_HSC_EPOCH_SENSITIVITY_V1", pins=PINS, matchRadiusArcsec=RADIUS,
                observationsDeduplicated=len(detectors), unresolvedOccurrences=output,
                observationalFrameMotionQualified=False, nativeExecutions=0, scientificClosures=0)
    with report.open("x", encoding="utf-8") as file:
        json.dump(result,file,sort_keys=True,indent=2,allow_nan=False)
        file.write("\n")
    print(json.dumps(output))


if __name__=="__main__":
    main()
