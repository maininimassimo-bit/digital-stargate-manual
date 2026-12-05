"""Compare both long-mask replays with archived-DQ photometry on identical cases."""
from collections import Counter
from hashlib import file_digest
import json
from pathlib import Path
from runpy import run_path
import sys

base=Path(__file__).resolve().parent
earlier=Path(r"O:\BKL046-UVIS-F814W-omega-FPR-v1\riscontro-fotometria-dq-archivio.json")
quality_path=base/"riscontro-wcs-relativa-omega.json"
np,fits=(lambda e:(e["np"],e["fits"]))(run_path(str(base/"verifica-wcs-relativa-omega.py")))

def digest(path):
    with path.open("rb") as f:return file_digest(f,"sha256").hexdigest()

def key(row):
    return row["gaiaDR3"],row["long"]

def main():
    assert sys.argv[1:] in ([],["--verify"])
    verify=bool(sys.argv[1:])
    files={"archived":earlier,"control":base/"riscontro-fotometria-control.json",
           "candidate":base/"riscontro-fotometria-candidate.json"}
    reports={k:json.loads(p.read_bytes()) for k,p in files.items()}
    assert reports["control"]["shortMasks"]==reports["candidate"]["shortMasks"]=="archived"
    assert reports["control"]["qualifiedAstrometrySha256"]==reports["candidate"]["qualifiedAstrometrySha256"]==reports["archived"]["qualifiedAstrometrySha256"]
    groups={mode:{key(row):row for row in r["trials"]} for mode,r in reports.items()}
    a,b,c=(groups[k] for k in ("archived","control","candidate"))
    assert len(a)==len(b)==len(c)==892 and set(a)==set(b)==set(c)
    transitions=Counter()
    agreement=Counter()
    altered=[]
    for k in sorted(a):
        prev,next=b[k],c[k]
        states={name:g[k]["status"] for name,g in groups.items()}
        transitions[prev["status"]+" -> "+next["status"]]+=1
        passed={name:bool(g[k].get("longAgreesWithinFivePct")) for name,g in groups.items()}
        agreement[str(passed["control"])+" -> "+str(passed["candidate"])]+=1
        if len(set(states.values()))>1 or any(passed.values()):
            data={name:{f:g[k][f] for f in ("included","annuli") if f in g[k]} for name,g in groups.items()}
            altered.append(dict(gaiaDR3=k[0],long=k[1],status=states,withinFivePct=passed,measurement=data))
    receipt=base/"esito-guest.json"
    marks=json.loads(receipt.read_bytes())["manifest"]
    counts={}
    for leaf in sorted(n.removeprefix("control-") for n in marks if n.startswith("control-")):
        pair=[]
        for role in ("control","candidate"):
            name=f"{role}-{leaf}"
            path=base/"export"/name
            assert digest(path)==marks[name]
            m=fits.getdata(path)
            assert set(np.unique(m))=={0,1}
            pair.append(m==0)
        p,q=pair
        counts[leaf]=dict(pixels=p.size,rejectBoth=int((p&q).sum()),
            controlOnly=int((p&~q).sum()),candidateOnly=int((~p&q).sum()))
    assert len(counts)==4
    summary=dict(protocolSha256=digest(base/"protocollo.json"), guestReceiptSha256=digest(receipt),
        inputs={name:digest(path) for name,path in files.items()}, relativeWcsDiagnosticSha256=digest(quality_path),
        photometryCounts={k:r["acceptedWithinFivePct"] for k,r in reports.items()},
        distinctPassing={k:r["uniquePassingSources"] for k,r in reports.items()},
        cases=len(a),statusTransitions=transitions,agreementTransitions=agreement,changedCases=altered,
        maskFullDetectorCounts=counts,scientificClosures=0,nativePixInsight=False)
    raw=(json.dumps(summary,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
    output=base/"riscontro-confronto-omega.json"
    if verify:
        assert output.read_bytes()==raw
    else:
        with output.open("xb") as stream:stream.write(raw)
    print(json.dumps({k:summary[k] for k in ("photometryCounts","statusTransitions","agreementTransitions","maskFullDetectorCounts")}))

if __name__=="__main__":
    main()

