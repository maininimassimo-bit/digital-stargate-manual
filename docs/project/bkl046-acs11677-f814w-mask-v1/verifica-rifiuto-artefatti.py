"""Score archived and recalculated masks on a preselected compact-transient cohort."""
from collections import Counter
from hashlib import file_digest
import json
from math import sqrt
from pathlib import Path
import sys

base=Path(__file__).resolve().parent
shorts=Path(r"O:\BKL046-ACS11677-F814W-10s-v1")
sys.path.insert(0,r"O:\BKL046-ACS-WFC-runtime-7.2.0")
from astropy.io import fits
import numpy as np


def sha(path):
    with path.open("rb") as f:
        return file_digest(f,"sha256").hexdigest()


def wilson(k,n):
    z=1.95996398454
    p=k/n
    d=1+z*z/n
    c=p+z*z/(2*n)
    r=z*sqrt(p*(1-p)/n+z*z/(4*n*n))
    return [max(0,(c-r)/d),min(1,(c+r)/d)]


def analyze(cohort,guest):
    subsets={}
    for row in cohort["records"]:
        subsets.setdefault((row["root"],row["ext"]),[]).append(row)
    rows=[]
    for (root,ext), subset in sorted(subsets.items()):
        f=shorts/"flc"/cohort["inputPins"][root]["file"]
        assert sha(f)==cohort["inputPins"][root]["sha256"]
        leaf=f"{root}_sci{ext}_crmask.fits"
        m=base/"export"/leaf
        assert sha(m)==guest["manifest"][leaf]
        mask=fits.getdata(m)
        with fits.open(f,memmap=False) as h:
            dq=h["DQ",ext].data
            assert mask.shape==dq.shape and set(np.unique(mask))=={0,1}
            for point in subset:
                x,y=point["xy"]
                before=bool(int(dq[y,x])&4096)
                after=bool(mask[y,x]==0)
                rows.append(dict(point,archiveRejected=before,recomputedRejected=after))
    return rows


def counts(rows):
    a=sum(r["archiveRejected"] for r in rows)
    b=sum(r["recomputedRejected"] for r in rows)
    pairs=Counter(("archive_" if r["archiveRejected"] else "archive_pass_")+
                 ("new_reject" if r["recomputedRejected"] else "new_pass") for r in rows)
    return dict(n=len(rows),archiveRejected=a,recomputedRejected=b,
                archivedFraction=a/len(rows),recomputedFraction=b/len(rows),
                descriptiveWilson95Recomputed=wilson(b,len(rows)),pairedOutcomes=pairs)


def main():
    verify=sys.argv[1:]==["--verify"]
    assert verify or not sys.argv[1:]
    source=base/"coorte-artefatti-compatti.json"
    assert sha(source)=="c9ef15bb09ee54dcb83b79613d6494a2c361e85c61345b34c3c562e4516b7e52"
    cohort=json.loads(source.read_bytes())
    assert not cohort["archived4096UsedForSelection"] and not cohort["candidateMaskUsedForSelection"]
    receipt=base/"esito-guest.json"
    rows=analyze(cohort,json.loads(receipt.read_bytes()))
    report=dict(cohortSha256=sha(source),candidateMasksReceiptSha256=sha(receipt),
                overall=counts(rows),byBand={str(i):counts([r for r in rows if r["peakBand"]==i])
                for i in sorted({r["peakBand"] for r in rows})},
                byVisit={root:counts([r for r in rows if r["root"]==root])
                         for root in sorted({r["root"] for r in rows})},
                exactPhysicalTruthEstablished=False,transferToUnobservedFields=False,
                scientificClosures=0,records=rows)
    data=(json.dumps(report,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
    out=base/"riscontro-rifiuto-artefatti.json"
    if verify:
        assert out.read_bytes()==data
    else:
        with out.open("xb") as f:f.write(data)
    print(json.dumps({k:report[k] for k in ("overall","byBand","byVisit")},sort_keys=True))

if __name__=="__main__":
    main()
