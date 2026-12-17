from collections import Counter
from hashlib import sha256
import json
from math import fsum
from pathlib import Path
import sys

base = Path(__file__).resolve().parent
source = Path(r"O:\BKL046-Omega-flusso-iniettato-v1\riscontro.json")
variants = ("recomputed", "primaryCenter", "bothCenters", "primarySupport", "bothSupports")

def summarize(pose):
    realized = {mode: [] for mode in variants}
    removed = []
    for sample in pose["samples"]:
        quality = sample["dq"] & 0xEFFF in (0,64)
        central = sample["offset"] == [0,0]
        primary = pose["role"] == "primary"
        accepted = bool(sample["recomputed"])
        for mode, enabled in zip(variants,(accepted,accepted or central and primary,
                  accepted or central,accepted or primary,True),strict=True):
            if enabled and quality:
                realized[mode].append(sample["realized"])
        if not accepted or not quality:
            removed.append(dict(offset=sample["offset"],dq=sample["dq"],
                                cause="fixedDQ" if not quality else "recomputedMask",
                                fraction=sample["realized"]/pose["truth"]))
    fractions = {mode:fsum(pixels)/pose["truth"] for mode,pixels in realized.items()}
    assert fractions["recomputed"]==pose["fraction"]["recomputed"]
    assert all(value <= 1.001 for value in fractions.values())
    return dict(role=pose["role"], fractions=fractions, excluded=removed)

def main():
    assert sys.argv[1:] in ([],["--verify"])
    path=base/"protocollo.json"
    raw=path.read_bytes()
    pin=sha256(raw).hexdigest()
    assert pin==(base/"protocollo.sha256").read_text().strip()
    protocol=json.loads(raw.decode("utf-8-sig"))
    initial=source.read_bytes()
    assert sha256(initial).hexdigest()==protocol["inputSha256"]
    report=json.loads(initial)
    bounds=Counter()
    classes=Counter()
    rows=[]
    for trial in report["trials"]:
        if trial["label"]!="persistent":
            continue
        poses=[summarize(pose) for pose in trial["measurements"]]
        assert {pose["role"] for pose in poses}=={"primary","peer"}
        passed={mode:all(0.95<=pose["fractions"][mode]<=1.05 for pose in poses) for mode in variants}
        assert all(passed["bothSupports"] or not result for result in passed.values())
        bounds.update({mode:int(value) for mode,value in passed.items()})
        if passed["recomputed"]:
            cause="alreadyWithin"
        elif passed["primaryCenter"]:
            cause="primaryCenterSuffices"
        elif passed["bothCenters"]:
            cause="bothCentersSuffice"
        elif passed["primarySupport"]:
            cause="primarySupportSuffices"
        elif passed["bothSupports"]:
            cause="otherSupportNeeded"
        else:
            cause="fixedDQInsufficient"
            assert any(p["fractions"]["bothSupports"]<0.95 and any(item["cause"]=="fixedDQ" for item in p["excluded"]) for p in poses)
        classes[cause]+=1
        rows.append(dict(id=trial["id"],footprint=trial["footprint"],amplitude=trial["amplitude"],
                         classification=cause,passed=passed,poses=poses))
    assert len(rows)==52 and bounds["recomputed"]==report["summary"]["recomputed"]["persistentPairsWithinFivePct"]
    result=dict(inputSha256=protocol["inputSha256"],protocolSha256=pin,pairs=52, bounds=bounds,
                classifications=classes, trials=rows, operationalRule=False, scientificClosures=0)
    raw=(json.dumps(result,sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()
    out=base/"riscontro.json"
    if sys.argv[1:]:
        assert out.read_bytes()==raw
    else:
        with out.open("xb") as handle:
            handle.write(raw)
    print(json.dumps(dict(bounds=bounds,classes=classes)))

if __name__=="__main__":
    main()
