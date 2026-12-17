"""Compare recurrence in sky and detector coordinates without changing selection."""
from hashlib import sha256
from pathlib import Path
from itertools import combinations
import json
import math
import sys

HERE=Path(__file__).parent
PRIOR=HERE.parent/"BKL046-GO9433-soglie-compagne-20261204"
PINS={"verifica.py":"0166029f32fae9c052efebf3d9e128bc0cafc6b65c9f0d58afb2e4a7b84b1e00",
      "riscontro.json":"63b9a002852d4260d15a756ad2599754e81420847077238c3d7c4ba4530c79e7"}
RADIUS=1.
ROTATIONS=(30,60,90,120,150,180,210,240,270,300,330)
ALTERNATIVES=(.015,.01,.005)

def pinned(name):
    contents=(PRIOR/name).read_bytes()
    if sha256(contents).hexdigest()!=PINS[name]:
        raise ValueError(f"Original analysis changed: {name}")
    return contents

def calculate_positions(output):
    file=PRIOR/"verifica.py"
    source=pinned("verifica.py").decode("utf-8-sig")
    loop="                    for peak,px in zip(selected,np.column_stack((z.real,z.imag)),strict=True):"
    add="                                          closestDistinctCandidates=catalogue_ids,status=status,"
    if source.count(loop)!=1 or source.count(add)!=1:
        raise ValueError("Pinned coordinate instrumentation anchor changed")
    source=source.replace(loop,
        "                    for peak,px,sky_pos in zip(selected,np.column_stack((z.real,z.imag)),common,strict=True):")
    source=source.replace(add,
        "                                          skyGridOffset=(sky_pos-np.asarray(refs[star]['first'])).tolist(),\n"
        "                                          detectorOffset=peak['offsetPixels'],\n"+add)
    output=output.resolve()
    oldargv=sys.argv
    try:
        sys.argv=[str(file),str(output)]
        exec(compile(source,str(file),"exec"),{"__name__":"__main__","__file__":str(file)})
    finally:
        sys.argv=oldargv
    position=json.loads(output.read_bytes())
    original=json.loads(pinned("riscontro.json"))
    for data in position["peaks"]:
        assert len(data["skyGridOffset"])==len(data["detectorOffset"])==2
    pruned=[{k:v for k,v in row.items() if k not in {"skyGridOffset","detectorOffset"}} for row in position["peaks"]]
    if pruned!=original["peaks"] or position["rows"]!=original["rows"] or position["counts"]!=original["counts"]:
        raise ValueError("Position instrumentation changed peak selection")
    return position["peaks"]

def rotated(point,degrees):
    x,y=point
    rad=math.radians(degrees)
    return (x*math.cos(rad)-y*math.sin(rad), x*math.sin(rad)+y*math.cos(rad))

def describe(a,b):
    return dict(firstExposure=a["exposure"], secondExposure=b["exposure"],
                firstSkyGridOffset=a["skyGridOffset"],secondSkyGridOffset=b["skyGridOffset"],
                skyDistancePixels=math.dist(a["skyGridOffset"],b["skyGridOffset"]),
                detectorOffsetDistancePixels=math.dist(a["detectorOffset"],b["detectorOffset"]))

def evaluate(peaks,threshold,category):
    grouped={}
    for peak in peaks:
        if peak["relativeCoreFlux"]>=threshold and peak["status"]==category:
            grouped.setdefault(peak["source"],[]).append(peak)
    rows=[]
    for star,rows_here in sorted(grouped.items()):
        valid=[(x,y) for x,y in combinations(rows_here,2) if x["exposure"]!=y["exposure"]]
        within=[(x,y) for x,y in valid if x["visit"]==y["visit"]]
        cross=[(x,y) if x["visit"]=="visit01" else (y,x) for x,y in valid if x["visit"]!=y["visit"]]
        details=[describe(a,b) for a,b in cross]
        rows.append(dict(source=star, occurrences=len(rows_here), acrossVisitPairs=len(cross),
                         withinVisitSkyPairs=sum(math.dist(x["skyGridOffset"],y["skyGridOffset"])<=RADIUS for x,y in within),
                         acrossVisitSkyPairs=[row for row in details if row["skyDistancePixels"]<=RADIUS],
                         acrossVisitDetectorOnlyPairs=[row for row in details if row["detectorOffsetDistancePixels"]<=RADIUS
                                                        and row["skyDistancePixels"]>RADIUS],
                         nearestAcrossVisitSkyPair=min(details,key=lambda row:row["skyDistancePixels"]) if details else None,
                         rotationalControl=[sum(math.dist(x["skyGridOffset"],rotated(y["skyGridOffset"],deg))<=RADIUS
                                                for x,y in cross) for deg in ROTATIONS]))
    return dict(selectedOccurrences=sum(row["occurrences"] for row in rows),selectedStars=len(rows),
                starsWithWithinVisitSkyPair=sum(row["withinVisitSkyPairs"]>0 for row in rows),
                starsWithBothVisits=sum(row["acrossVisitPairs"]>0 for row in rows),
                starsWithAcrossVisitSkyPair=sum(bool(row["acrossVisitSkyPairs"]) for row in rows),
                starsWithAcrossVisitDetectorOnlyPair=sum(bool(row["acrossVisitDetectorOnlyPairs"]) for row in rows),
                rotationalControlStars=[sum(row["rotationalControl"][i]>0 for row in rows) for i in range(len(ROTATIONS))],
                perStar=rows)

def main():
    report=Path(sys.argv[1])
    output=Path(sys.argv[2])
    peaks=calculate_positions(output)
    reference=evaluate(peaks,.02,"uniqueDistinctCatalogueSource")
    if reference["selectedOccurrences"]!=3 or reference["starsWithAcrossVisitSkyPair"]!=1:
        raise ValueError("The fixed threshold failed the known companion recurrence control")
    results={str(t):evaluate(peaks,t,"noDistinctCatalogueSource") for t in ALTERNATIVES}
    result=dict(schema="BKL046_GO9433_UNASSOCIATED_PEAK_RECURRENCE_V1",pins=PINS,radiusPixels=RADIUS,
                skyGrid="GO9433 visit01 short exposure", rotationControlDegrees=ROTATIONS,
                fixedThresholdCatalogueControl=reference,unassociated=results,
                falseSplitRateQualified=False,nativeExecutions=0,scientificClosures=0)
    encoded=json.dumps(result,sort_keys=True,allow_nan=False,indent=2)+"\n"
    with report.open("x", encoding="utf-8", newline="\n") as out:
        out.write(encoded)
    print(json.dumps({key:{k:v for k,v in value.items() if k!="perStar"} for key,value in results.items()}))

if __name__=="__main__":
    main()
