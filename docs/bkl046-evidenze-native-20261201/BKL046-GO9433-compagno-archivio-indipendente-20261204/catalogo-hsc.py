"""Cross-check the GO-9433 recurring secondary with independent HSCv3 detections."""
from collections import defaultdict
import csv
from hashlib import sha256
import io
import json
from math import asin, cos, radians, sin, sqrt
from pathlib import Path
from statistics import median
import sys


HERE=Path(__file__).resolve().parent
PINS={
    "geometria.json":"5570d6c298d38979bf697e3b54c40cebcc623dd9890858270878a1ef10dea2a1",
    "hsc-summary-locale.csv":"cda4e21acfbbb21bc219c33d5fac1c152d38be97658fb958aa4502885a75ee21",
    "hsc-detail-locale.csv":"8bd31ef8ea59f9321472906a558d45d7083184abd51302760e7b92d2caa8bb06",
}
SERVICE="https://catalogs.mast.stsci.edu/api/v0.1/hsc/v3"
QUERY={"ra":5.623090697419,"dec":-72.085514375841,"radius":.00065,"pagesize":5001}
THRESHOLD=.15


def sep(a,b):
    ra1,dec1=map(radians,a)
    ra2,dec2=map(radians,b)
    h=sin((dec1-dec2)/2)**2+cos(dec1)*cos(dec2)*sin((ra1-ra2)/2)**2
    return 2*asin(sqrt(max(0,min(h,1))))*206264.80624709636


def need(ok,message):
    if not ok:
        raise ValueError(message)


def read(path):
    raw=path.read_bytes()
    need(sha256(raw).hexdigest()==PINS[path.name],f"Input pin changed: {path.name}")
    return raw


def table(leaf):
    return list(csv.DictReader(io.StringIO(read(HERE/"cataloghi"/leaf).decode("utf-8-sig"))))


def positions_for(items):
    return [tuple(map(float,(r["SourceRA"],r["SourceDec"]))) for r in items]


def main():
    report=Path(sys.argv[1])
    target=json.loads(read(HERE/"geometria.json"))
    primary=target["go9433PrimarySkyDegrees"]
    peaks=target["go9433PeakSkyDegrees"]
    summary=table("hsc-summary-locale.csv")
    details=table("hsc-detail-locale.csv")
    need(0<len(summary)<QUERY["pagesize"] and 0<len(details)<QUERY["pagesize"],"Unexpected catalogue pagination")
    ids={int(r["MatchID"]):r for r in summary}
    need(len(ids)==len(summary),"Nonunique summary IDs")
    ranked=sorted((max(sep(point,(float(r["MatchRA"]),float(r["MatchDec"]))) for point in peaks),i)
                   for i,r in ids.items())
    distance,selected=ranked[0]
    need(distance<=THRESHOLD and ranked[1][0]>THRESHOLD,"Ambiguous catalogue source")
    members=[r for r in details if int(r["MatchID"])==selected]
    own=[r for r in members if r["PropID"]=="9433"]
    independent=[r for r in members if r["PropID"] not in ("9433","") and r["Filter"]=="F606W"
                 and r["Detector"]=="ACS/WFC" and r["SourceRA"] and r["SourceDec"]]
    need(len({r["SourceID"] for r in independent})==len(independent),"Duplicate independent detection identifier")
    visits=defaultdict(list)
    for r in independent:
        parts=r["ImageName"].casefold().split("_")
        need(len(parts)>=5 and parts[0]=="hst" and parts[1]==r["PropID"],"Image product provenance")
        visits[(r["PropID"],parts[2])].append(r)
    medians=[]
    for (programme,visit),rows in sorted(visits.items()):
        pos=tuple(median(p[i] for p in positions_for(rows)) for i in range(2))
        magnitudes=[float(r["MagAper2"]) for r in rows if r["MagAper2"]]
        medians.append(dict(programme=programme,visit=visit,products=sorted({r["ImageName"] for r in rows}),
                      skyDegrees=pos,maximumSeparationFromGO9433PeaksArcsec=max(sep(p,pos) for p in peaks),
                      medianMagAper2=median(magnitudes) if magnitudes else None))
    supporting=[r for r in medians if r["maximumSeparationFromGO9433PeaksArcsec"]<=THRESHOLD]
    programmes={r["programme"] for r in supporting}
    need(len(programmes)>=2 and len(supporting)>=4,"Insufficient independent visit support")
    first=[]
    for r in summary:
        pos=(float(r["MatchRA"]),float(r["MatchDec"]))
        first.append((sep(primary,pos),int(r["MatchID"])))
    first.sort()
    result=dict(schema="BKL046_GO9433_HSCV3_INDEPENDENT_COMPANION_SCREEN_V1",pins=PINS,
                service=SERVICE,query=QUERY,summaryRows=len(summary),detailedRows=len(details),
                sourceOrdinal=target["sourceOrdinal"],selectedHscMatchId=selected,
                maximumSeparationFromHscSummaryArcsec=distance,nextBySameCriterionArcsec=ranked[1][0],
                matchingRadiusArcsec=THRESHOLD,go9433MemberRowsExcluded=len(own),
                independentF606wAcsMemberRows=len(independent),supportingProgrammeCount=len(programmes),
                supportingVisitCount=len(supporting),allVisitDistances=medians,
                nearestToPrimary=[dict(catalogueId=i,arcsec=d) for d,i in first[:3]],
                independentCatalogueCounterpartSupported=True,physicalBinaryStatusDetermined=False,
                falseSplitRateQualified=False,nativeExecutions=0,scientificClosures=0)
    with report.open("x",encoding="utf-8",newline="\n") as out:
        json.dump(result,out,sort_keys=True,indent=2,allow_nan=False)
        out.write("\n")
    print(json.dumps({k:v for k,v in result.items() if k not in ("allVisitDistances","pins")}))


if __name__=="__main__":
    main()