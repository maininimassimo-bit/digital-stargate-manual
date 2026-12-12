from collections import Counter
import json
from pathlib import Path
import statistics
import sys


def interval(values):
    if not values:
        return None
    return [min(values),statistics.median(values),max(values)]


def summarize(rows,roles,status,configs,radii):
    eligible=[row for row in rows if row[status]=="ELIGIBLE"]
    seen=set()
    for row in eligible:
        anchor=(row["anchorExtension"],row["x"],row["y"])
        if anchor in seen:
            raise ValueError("Duplicated source anchor")
        seen.add(anchor)
    summary=[]
    for i,radius in enumerate(radii):
        distributions=[]
        for j,config in enumerate(configs):
            pairs=[]
            for row in eligible:
                a,b=(row["exposures"][r]["changePercent"][j][i] for r in roles)
                if a is not None and b is not None:
                    pairs.append((a,b))
            flat=[value for values in pairs for value in values]
            distributions.append(dict(config=config,pairs=len(pairs),rangeMedian=interval(flat),
                                      medianAbsolute=statistics.median(map(abs,flat)) if flat else None,
                                      sameSign=sum(a*b>0 for a,b in pairs),
                                      sameSignAndBothOver1Percent=sum(a*b>0 and min(abs(a),abs(b))>1 for a,b in pairs),
                                      medianAbsoluteBetweenExposures=(statistics.median(abs(a-b) for a,b in pairs)
                                                                      if pairs else None)))
        summary.append(dict(radiusArcsec=radius,configs=distributions))
    return dict(eligibleSources=len(eligible),configurations=summary)


def main():
    source,out=map(Path,sys.argv[1:])
    report=json.loads(source.read_bytes())
    rows,roles=report["rows"],report["roots"]
    summary=dict(candidates=len(rows),
        shortStatuses=dict(Counter(r["shortStatus"] for r in rows)),
        longStatuses=dict(Counter(r["longStatus"] for r in rows)),
        shortPair=summarize(rows,roles[:2],"shortStatus",report["configs"],report["radii"]),
        longPair=summarize(rows,roles[2:],"longStatus",report["configs"],report["radii"]),
        intersectionEligible=sum(r["shortStatus"]==r["longStatus"]=="ELIGIBLE" for r in rows),
        singleExposureExclusions={role:dict(Counter(r["exposures"][role].get("exclusion","OK") for r in rows)) for role in roles})
    encoded=(json.dumps(summary,indent=2,allow_nan=False)+"\n").encode()
    with out.open("xb") as file:
        file.write(encoded)


if __name__=="__main__":
    main()

