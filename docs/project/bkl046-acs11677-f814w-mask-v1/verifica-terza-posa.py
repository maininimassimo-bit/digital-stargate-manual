"""Check whether qualifying F814W pair results survive a third short exposure."""
from collections import defaultdict, Counter
from hashlib import file_digest
from itertools import combinations
import json
from pathlib import Path
import sys

base=Path(__file__).resolve().parent

def digest(path):
    with path.open("rb") as f:
        return file_digest(f,"sha256").hexdigest()

def examine(source):
    raw=json.loads(source.read_bytes())
    groups=defaultdict(dict)
    for row in raw["records"]:
        if not row.get("shorts"):
            continue
        key=(row["gaiaDR3"],row["long"])
        pair=tuple(sorted(row["shorts"]))
        assert len(pair)==2 and pair not in groups[key]
        groups[key][pair]=row
    compared=[]
    for (star,pose), pairs in sorted(groups.items()):
        candidates=sorted({r for pair in pairs for r in pair})
        admitted={p for p,r in pairs.items() if r.get("longAgreesWithinFivePct")}
        if not admitted:
            continue
        maximal=[]
        outcomes=[]
        for refs in combinations(candidates,3):
            edges=list(combinations(refs,2))
            if not set(edges)<=pairs.keys():
                continue
            if not any(e in admitted for e in edges):
                continue
            states={"+".join(e): ("WITHIN_FIVE_PCT" if e in admitted else pairs[e]["status"])
                    for e in edges}
            passes=all(e in admitted for e in edges)
            if passes:
                maximal.append(refs)
            outcomes.append(dict(shorts=refs,edges=states,allPairsPass=passes))
        compared.append(dict(source=star,long=pose,anyPass=True,passingPairs=len(admitted),
                             testedTriples=outcomes,anyTriplePass=bool(maximal)))
    assert len(compared)==raw["tried"]["agreeingLongSource"]
    return dict(sourceSha256=digest(source), mode="optimistic bit removal" if raw["optimisticClear4096"] else "recomputed masks",
                agreeingLongSource=len(compared), agreeingWithIndependentThird=sum(r["anyTriplePass"] for r in compared),
                starsWithIndependentThird=len({r["source"] for r in compared if r["anyTriplePass"]}),
                thirdTrialOutcomes=dict(Counter(str(x["allPairsPass"]) for r in compared for x in r["testedTriples"])),
                comparisons=compared,scientificClosures=0)

def main():
    args=sys.argv[1:]
    assert len(args)==len(set(args)) and set(args)<={"--verify","--diagnostic"}
    diagnostic="--diagnostic" in args
    name="riscontro-flusso-4096-diagnostico" if diagnostic else "riscontro-flusso-maschera"
    result=examine(base/f"{name}.json")
    raw=(json.dumps(result,sort_keys=True,indent=2)+"\n").encode()
    out=base/f"{name}-tre-brevi.json"
    if "--verify" in args:
        assert out.read_bytes()==raw
    else:
        with out.open("xb") as f:f.write(raw)
    print(json.dumps({k:v for k,v in result.items() if k!="comparisons"}))

if __name__=="__main__":
    main()
