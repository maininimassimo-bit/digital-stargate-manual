"""Evaluate injected charge using immutable baseline and injected AstroDrizzle masks."""
from collections import defaultdict, Counter
from hashlib import file_digest
import json
from pathlib import Path
import sys

base=Path(__file__).resolve().parent
reference=Path(r"O:\BKL046-ACS11677-F814W-mask-v1")
sys.path.insert(0,r"O:\BKL046-ACS-WFC-runtime-7.2.0")
from astropy.io import fits
import numpy as np


def sha(p):
    with p.open("rb") as f:return file_digest(f,"sha256").hexdigest()


def mask_at(folder,name,digest):
    p=folder/"export"/name
    assert sha(p)==digest,name
    a=fits.getdata(p)
    assert a.shape==(2048,4096) and set(np.unique(a))=={0,1},name
    return a==0


def summarize(trials):
    size=len(trials)
    charge=sum(r["injectedCharge"] for r in trials)
    return dict(total=size, cleanAtBaseline=sum(r["baselinePixels"]==0 for r in trials),
        peakBefore=sum(r["baselinePeak"] for r in trials),peakAfter=sum(r["injectedPeak"] for r in trials),
        peakOutcome=Counter(f"{r['baselinePeak']}->{r['injectedPeak']}" for r in trials),
        anyFootprintBefore=sum(r["baselinePixels"]>0 for r in trials),
        anyFootprintAfter=sum(r["injectedPixels"]>0 for r in trials),
        fullFootprintAfter=sum(r["injectedPixels"]==r["pixels"] for r in trials),
        newlyRejectedPixels=sum(r["newPixels"] for r in trials),
        chargeRejectedFraction=(sum(r["injectedMaskedCharge"] for r in trials)/charge if charge else None))


def main():
    verify=sys.argv[1:]==["--verify"]
    assert verify or not sys.argv[1:]
    protocol=base/"protocollo-iniezioni.json"
    assert sha(protocol)=="3ea0a4b6c961e8900eb86ad99daa14b65820d8be09605e4a4d0ea0c842f7eb73"
    trial=json.loads(protocol.read_bytes())
    baseline_doc=reference/"esito-guest.json"
    created_doc=base/"esito-guest.json"
    old=json.loads(baseline_doc.read_bytes())
    new=json.loads(created_doc.read_bytes())
    replay=json.loads((base/"export/replay.json").read_bytes())
    prior_replay=json.loads((reference/"export/replay.json").read_bytes())
    assert replay["placedChargeReceipt"]==sha(protocol) and replay["settings"]==prior_replay["settings"]
    assert replay["inputFiles"]==prior_replay["inputFiles"]
    cases=[]
    by_mask=defaultdict(list)
    for row in trial["placements"]:
        by_mask[f"{row['root']}_sci{row['ext']}_crmask.fits"].append(row)
    for name,positions in sorted(by_mask.items()):
        a=mask_at(reference,name,old["manifest"][name])
        b=mask_at(base,name,new["manifest"][name])
        for row in positions:
            x,y,c=np.array(row["footprint"]).T
            ix=x.astype(int)
            iy=y.astype(int)
            before=a[iy,ix]
            after=b[iy,ix]
            px,py=row["xy"]
            cases.append(dict(root=row["root"],ext=row["ext"],xy=row["xy"],profile=row["profile"],peak=row["peak"],
                pixels=len(x),baselinePeak=bool(a[py,px]),injectedPeak=bool(b[py,px]),
                baselinePixels=int(before.sum()),injectedPixels=int(after.sum()),newPixels=int((after&~before).sum()),
                injectedCharge=float(c.sum()),injectedMaskedCharge=float(c[after].sum())))
    assert len(cases)==864
    condition=defaultdict(list)
    for row in cases:
        condition[f"{row['profile']}_{row['peak']}"].append(row)
    assert len(condition)==9 and all(len(v)==96 for v in condition.values())
    report=dict(protocolSha256=sha(protocol),baselineMaskReceiptSha256=sha(baseline_doc),injectedMaskReceiptSha256=sha(created_doc),
                summaries={key:summarize(rows) for key,rows in sorted(condition.items())},
                summariesBaselineClean={key:summarize([r for r in rows if not r["baselinePixels"]])
                                        for key,rows in sorted(condition.items())},
                calibratedImageInjections=True, independentRealDetectorEvents=False,scientificClosures=0,records=cases)
    payload=(json.dumps(report,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
    out=base/"riscontro-iniezioni.json"
    if verify:
        assert out.read_bytes()==payload
    else:
        with out.open("xb") as f:f.write(payload)
    print(json.dumps(report["summaries"],sort_keys=True))

if __name__=="__main__":
    main()
