"""Measure retrospective support sensitivity while reproducing the published FPR replay."""
from copy import deepcopy
from hashlib import file_digest
import json
from pathlib import Path
from runpy import run_path
import sys

base=Path(__file__).resolve().parent
root=Path(r"O:\BKL046-UVIS-F814W-omega-dq256-wcs-v2")
checked=Path(r"O:\BKL046-UVIS-F814W-omega-dq256-perdite-fpr-v1")
archive=Path(r"O:\BKL046-UVIS-F814W-omega-FPR-v1\riscontro-fotometria-dq-archivio.json")

def digest(path):
    with path.open("rb") as f:return file_digest(f,"sha256").hexdigest()

def read(path):
    return json.loads(path.read_bytes())

def key(row):
    return tuple(map(tuple,row["skyCentres"])),tuple(row["chips"])

def details(row):
    return {k:row[k] for k in ("status","included","annuli","longAgreesWithinFivePct") if k in row}

def main():
    assert sys.argv[1:] in ([],["--verify"])
    repeat=bool(sys.argv[1:])
    peer=checked/"riscontro-pixel-pose-gemelle.json"
    report=read(peer)
    data={(t["gaiaDR3"],t["long"]):t for t in report["evidence"]}
    assert len(data)==3 and sum(len(r["positions"]) for r in data.values())==11
    original={(r["gaiaDR3"],r["long"]):r for r in read(archive)["trials"]}
    raw_result=root/"riscontro-fotometria-candidate.json"
    comparison=read(raw_result)
    lookup={key(r):r for r in comparison["trials"] if (r["gaiaDR3"],r["long"]) in data}
    assert len(lookup)==3 and all(r["status"]=="INSUFFICIENT_COMMON_SUPPORT" for r in lookup.values())
    runner=run_path(str(root/"verifica-fotometria.py"))["main"]
    dep=runner.__globals__["pipeline"]["measure"].__globals__["prior"]
    compare=dep["compare"]
    np,cap,aperture,core=(compare.__globals__[k] for k in ("np","cap","aperture","core"))
    conditions={
        "allFourPeerSamples":lambda row:row["allPeerNeighborsUsableByUnsaturatedCriteria"],
        "nearestPeerSample":lambda row:row["peerClosest"]["usableByUnsaturatedCriteria"],
    }
    outcomes={}
    def observe(long,short,trail):
        measured=compare(long,short,trail)
        if "skyCentres" not in measured or key(measured) not in lookup:
            return measured
        exact=lookup[key(measured)]
        target=(exact["gaiaDR3"],exact["long"])
        assert target not in outcomes and exact["included"]==measured["included"]
        tests={}
        for name,admit in conditions.items():
            variant=deepcopy(long)
            changed=[]
            for row in data[target]["positions"]:
                if not admit(row):
                    continue
                x,y=row["relativeXY"]
                yy,xx=y+cap,x+cap
                assert aperture[yy,xx] and not core[yy,xx]
                original_flag=int(variant["dq"][yy,xx])
                assert original_flag&4096 and not int(row["first"]["archivedDQ"])&4096
                assert bool(trail[yy,xx])==row["trail"]
                restore=original_flag&0xEFFF
                assert restore==int(row["first"]["archivedDQ"])
                variant["dq"][yy,xx]=restore
                changed.append([x,y])
            verdict=compare(variant,short,trail)
            assert len(changed)==len(set(map(tuple,changed)))
            assert verdict["included"]-measured["included"]==len(changed)
            assert np.array_equal(long["values"],variant["values"])
            assert np.all((long["dq"]^variant["dq"])&0xEFFF==0)
            tests[name]=dict(restored=len(changed),relativeXY=changed,result=details(verdict))
        outcomes[target]=dict(gaiaDR3=target[0],long=target[1],unmodified=details(measured),
                              archive=details(original[target]),variants=tests)
        return measured
    previous=sys.argv[:]
    dep["compare"]=observe
    try:
        sys.argv=[str(root/"verifica-fotometria.py"),"candidate","--verify"]
        runner()
    finally:
        sys.argv[:]=previous
        dep["compare"]=compare
    assert set(outcomes)==set(data)
    peer_trials=[]
    for ident in sorted(outcomes):
        twin=data[ident]["peer"]
        row,=[r for r in comparison["trials"] if (r["gaiaDR3"],r["long"])==(ident[0],twin)]
        peer_trials.append(dict(gaiaDR3=ident[0],long=twin,result=details(row)))
    result=dict(peerGridEvidenceSha256=digest(peer),publishedReplaySha256=digest(raw_result),
        archivedPhotometrySha256=digest(archive),scope="post-hoc sensitivity; no pixel replacement",
        originalTrialReproduced=True,updatedInstalledMask=False,
        measuredRecoveryProven=False,scientificClosures=0,
        outcomes=[outcomes[k] for k in sorted(outcomes)],peerDirectTrials=peer_trials)
    raw=(json.dumps(result,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
    out=base/"riscontro-sensibilita-pose-gemelle.json"
    if repeat:assert out.read_bytes()==raw
    else:
        with out.open("xb") as f:f.write(raw)
    print(json.dumps(result["outcomes"]))

if __name__=="__main__":
    main()

