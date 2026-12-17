"""Project artificial spatial-mode time drift through the frozen F06 contrast weights."""
from fractions import Fraction as F
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys

WEIGHTS="95d2a00d4e6d843ad9d2f87829c0d3a8a7304e79eb21a8b2bc8d6fa7fc382740"
CLOCK="8782a560c0ce97414aa823c2ad8feef2f2f4eec552750352343cd069de6b93d2"


def check(path,digest):
    assert sha256(path.read_bytes()).hexdigest()==digest,path
    return path


def synthetic_times(roster, session):
    start=1500
    by_block={}
    for slot in roster:
        if int(slot["session"]) != session:
            continue
        index=int(slot["frame"])
        if index==1:
            start+=300 if slot["gapLabel"]=="short" else 1400
        duration={"D1":100,"D2":350}[slot["durationLabel"]]
        entries=by_block.setdefault(slot["blockId"],[])
        assert index==len(entries)
        entries.append(F(2*start+duration,2))
        start+=duration+90
    return by_block


def responses(labels,timing):
    clock={k:timing[k][1:] for k in labels}
    begin=clock[labels[0]][0]
    end=clock[labels[-1]][-1]
    normal=lambda t:(t-begin)/(end-begin)
    elapsed=[normal(clock[k][0]) for k in labels]
    first_difference=lambda series:series[0]-(sorted(series[1:])[1]+sorted(series[1:])[2])/2
    return {
        "constantBlockDrift":[F(1)]*len(labels),
        "linearBlockOrdinal":[F(i,23) for i in range(len(labels))],
        "quadraticBlockOrdinal":[F(i,23)**2 for i in range(len(labels))],
        "linearElapsedAtFirstResponse":elapsed,
        "quadraticElapsedAtFirstResponse":[t*t for t in elapsed],
        "linearElapsedBeforeFirstMinusMedian":[first_difference([normal(v) for v in clock[k]]) for k in labels],
        "quadraticElapsedBeforeFirstMinusMedian":[first_difference([normal(v)**2 for v in clock[k]]) for k in labels],
    },end-begin


def main(root,output):
    weights=check(root/"BKL051-F06-pesi-contrasti-336-20261205"/"pesi.py",WEIGHTS)
    check(root/"BKL051-F06-provenienza-temporale-posa-20261204"/"collauda.py",CLOCK)
    design=runpy.run_path(str(weights))
    roster,select,core=design["load"](root)
    results=[]
    for session in (1,2):
        connected=design["connected"](roster,session)
        labels=[label for label,_ in connected]
        by_block=synthetic_times(roster,session)
        assert len(by_block)==28 and all(len(r)==6 for r in by_block.values())
        innovations,span=responses(labels,by_block)
        for initial in (False,True):
            model=design["weigh"](connected,initial,[],select,core)
            assert all(t["estimable"] for t in model["terms"].values())
            projections={}
            for name,signal in innovations.items():
                impacts={label:sum(F(term["weights"][b])*v for b,v in zip(labels,signal,strict=True))
                         for label,term in model["terms"].items()}
                if name in ("constantBlockDrift","linearBlockOrdinal","quadraticBlockOrdinal"):
                    assert not any(impacts.values())
                key=max(impacts,key=lambda label:abs(impacts[label]))
                projections[name]=dict(maxAbsFraction=str(abs(impacts[key])),maxAbs=float(abs(impacts[key])),
                                       contrastAtMaximum=key,exactPerContrast={k:str(v) for k,v in impacts.items()})
            results.append(dict(session=session,firstBlockIndicator=initial,connectedBlocks=len(labels),
                                syntheticResponseSpanMs=str(span),estimableContrasts=len(model["terms"]),
                                projections=projections))
    with output.open("x", encoding="utf-8", newline="\n") as f:
        json.dump({"schema":"BKL051_F06_CONTRAST_TIME_PROJECTION_336_V1",
                   "rosterSha256":design["ROSTER_PIN"],"weightsSourceSha256":WEIGHTS,"fixtureDurationSourceSha256":CLOCK,
                   "physicalAcquisitionRead":False,"usesSyntheticClock":True,"productionQualified":False,
                   "noResponseExclusions":True,"profiles":results},f,separators=(",",":"),allow_nan=False)
        f.write("\n")


if __name__=="__main__":
    main(*map(Path,sys.argv[1:]))
