"""Compare the fraction of each frozen elongated transient flagged by the two masks."""
from collections import defaultdict
import json
from pathlib import Path
from runpy import run_path
import sys

base=Path(__file__).resolve().parent
scorer=run_path(str(base/"verifica-rifiuto-artefatti.py"))
np,fits,sha=(scorer[k] for k in ("np","fits","sha"))


def summarize(rows):
    n=sum(r["pixels"] for r in rows)
    before=sum(r["archivePixels"] for r in rows)
    after=sum(r["recomputedPixels"] for r in rows)
    weights=sum(r["signal"] for r in rows)
    return dict(events=len(rows),footprintPixels=n,archivePixels=before,recomputedPixels=after,
                archivePeak=sum(r["archivePeak"] for r in rows),recomputedPeak=sum(r["recomputedPeak"] for r in rows),
                archiveFullEvent=sum(r["archivePixels"]==r["pixels"] for r in rows),
                recomputedFullEvent=sum(r["recomputedPixels"]==r["pixels"] for r in rows),
                lostFlag=sum(r["lostFlag"] for r in rows),gainedFlag=sum(r["gainedFlag"] for r in rows),
                archiveFootprintCoverage=before/n,recomputedFootprintCoverage=after/n,
                archiveChargeCoverage=sum(r["archiveSignal"] for r in rows)/weights,
                recomputedChargeCoverage=sum(r["recomputedSignal"] for r in rows)/weights)


def main():
    verify=sys.argv[1:]==["--verify"]
    assert verify or not sys.argv[1:]
    source=base/"coorte-artefatti-allungati.json"
    assert sha(source)=="a70bba47e6057436b49afe6da4ad0fd693f66efa0e71f6f0d6220785f5246930"
    cohort=json.loads(source.read_bytes())
    assert not cohort["anyEvaluationMaskUsed"]
    receipt=base/"esito-guest.json"
    result=json.loads(receipt.read_bytes())
    groups=defaultdict(list)
    for row in cohort["records"]:
        groups[row["root"],row["ext"]].append(row)
    ranges=[]
    for (root,ext), targets in sorted(groups.items()):
        meta=cohort["inputPins"][root]
        path=scorer["shorts"]/"flc"/meta["file"]
        assert sha(path)==meta["sha256"]
        name=f"{root}_sci{ext}_crmask.fits"
        new=base/"export"/name
        assert sha(new)==result["manifest"][name]
        mask=fits.getdata(new)
        with fits.open(path,memmap=False) as h:
            dq=h["DQ",ext].data
            assert dq.shape==mask.shape and set(np.unique(mask))=={0,1}
            for row in targets:
                pixels=np.array(row["footprint"])
                x,y=pixels[:,:2].T.astype(int)
                signal=pixels[:,2]
                assert (signal>0).all()
                before=(dq[y,x]&4096)!=0
                after=mask[y,x]==0
                assert mask.shape==(2048,4096)
                peak_x,peak_y=row["peakXY"]
                ranges.append(dict(root=root,ext=ext,peakBand=row["peakBand"],xy=[peak_x,peak_y],
                                   pixels=len(x),signal=float(signal.sum()),
                                   archivePeak=bool(dq[peak_y,peak_x]&4096),recomputedPeak=bool(mask[peak_y,peak_x]==0),
                                   archivePixels=int(before.sum()),recomputedPixels=int(after.sum()),
                                   archiveSignal=float(signal[before].sum()),recomputedSignal=float(signal[after].sum()),
                                   lostFlag=int((before&~after).sum()),gainedFlag=int((~before&after).sum())))
    report=dict(cohortSha256=sha(source),maskReceiptSha256=sha(receipt),
                overall=summarize(ranges),
                byBand={key:summarize([r for r in ranges if r["peakBand"]==key])
                        for key in sorted({r["peakBand"] for r in ranges})},
                nativeAstrophysicalTruthEstablished=False,scientificClosures=0,records=ranges)
    payload=(json.dumps(report,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
    out=base/"riscontro-rifiuto-artefatti-allungati.json"
    if verify:
        assert out.read_bytes()==payload
    else:
        with out.open("xb") as f:f.write(payload)
    print(json.dumps({k:report[k] for k in ("overall","byBand")},sort_keys=True))

if __name__=="__main__":
    main()
