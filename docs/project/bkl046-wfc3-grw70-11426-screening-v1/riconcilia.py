from collections import Counter, defaultdict
from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path
from statistics import mean, median
import sys

COLORS = ("F438W-F606W","F438W-F814W","F606W-F814W")
PRIOR = "5d42f0e20af4d6b6304d2a8e1cfb514682a1b2b2f7d462e8b87f3c5f97a87323"


def main():
    root, target = map(Path,sys.argv[1:])
    raw = (root/"riscontro-11907.json").read_bytes()
    if sha256(raw).hexdigest()!=PRIOR:
        raise ValueError("Frozen training report differs")
    old=json.loads(raw)
    report=json.loads((root/"riscontro.json").read_bytes())
    plan=json.loads((root/"protocollo.json").read_bytes())
    capture=json.loads((root/"acquisizione.json").read_bytes())
    expected={v["visit"] for v in plan["selected"]}
    if {r["visit"] for r in capture["records"]}!=expected or len(expected)!=14 or len(capture["records"])!=43:
        raise ValueError("Campaign identity differs")
    training=defaultdict(dict)
    for frame in old["frames"]:
        if frame["chip"]!=1:
            continue
        v=training[frame["visit"]]
        if frame["band"] in v:
            raise ValueError("Repeated training frame")
        v[frame["band"]]=frame["flcGrowthMmag"]
    if len(training)!=2 or training.keys() & expected:
        raise ValueError("Training and evaluation visits must be distinct")
    prediction={color: median(v[a]-v[b] for v in training.values())
                for color in COLORS for a,b in [color.split("-")]}
    evaluated=defaultdict(list)
    for triplet in report["triplets"]:
        if triplet["state"]=="COMPLETE":
            evaluated[triplet["chip"],triplet["visit"]].append(triplet)
    visit_rows=[]
    for (chip,visit), triplets in sorted(evaluated.items()):
        values={c:mean(r["rawColorsMillimag"]["5"][c]-r["rawColorsMillimag"]["10"][c] for r in triplets) for c in COLORS}
        visit_rows.append(dict(chip=chip,visit=visit,triplets=len(triplets),colorGrowthMmag=values))
    pairs=[]
    for a,b in combinations(visit_rows,2):
        if a["chip"]!=b["chip"]:
            continue
        differences={c:a["colorGrowthMmag"][c]-b["colorGrowthMmag"][c] for c in COLORS}
        pairs.append(dict(chip=a["chip"],visits=[a["visit"],b["visit"]],differenceMmag=differences))
    uv1=[r for r in visit_rows if r["chip"]==1]
    result=dict(scientificClosures=0,nativeExecutions=0,totalVisits=len(expected),catalogRows=len(capture["records"]),
                flcFiles=sum(r["file"] is not None for r in report["rows"]),qualifiedVisits=visit_rows,
                stateCounts=dict(Counter(r["state"] for r in report["rows"])),sameChipComparisons=pairs,
                trainingUVIS1Visits=sorted(training),predictionUVIS1Mmag=prediction,
                transferUVIS1=[dict(visit=r["visit"],color=c,unadjustedAbsMmag=abs(r["colorGrowthMmag"][c]),
                                    adjustedAbsMmag=abs(r["colorGrowthMmag"][c]-prediction[c])) for r in uv1 for c in COLORS],
                scope="Equal weight for clean dithers within a visit. Filter, chip and aperture radii match; observing setup may differ.")
    with target.open("x",encoding="utf-8",newline="\n") as out:
        json.dump(result,out,indent=2,sort_keys=True,allow_nan=False)
        out.write("\n")
    print(json.dumps({k:v for k,v in result.items() if k not in ("sameChipComparisons","transferUVIS1")},sort_keys=True))


if __name__=="__main__":
    main()

