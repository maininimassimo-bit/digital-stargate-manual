"""Summarize candidate-vs-control masks for the long exposures and the focal core."""
from hashlib import file_digest
import json
from pathlib import Path
from runpy import run_path
import sys

base=Path(__file__).resolve().parent
control=Path(r"O:\BKL046-NGC2808-F814W-UVIS-maschere-v1")
veto=Path(r"O:\BKL046-NGC2808-F814W-UVIS-veto-v1\riscontro-origine-flag-uvis.json")
np,fits=(lambda r:(r["np"],r["fits"]))(run_path(str(control/"verifica-flusso-uvis-maschere.py")))

def digest(path):
    with path.open("rb") as f:
        return file_digest(f,"sha256").hexdigest()

def load(directory, leaf, pin):
    path=directory/"export"/leaf
    assert digest(path)==pin
    return fits.getdata(path)

def main():
    assert sys.argv[1:] in ([],["--verify"])
    verify=bool(sys.argv[1:])
    old_path=control/"esito-guest.json"
    new_path=base/"esito-guest.json"
    a,b=(json.loads(path.read_bytes())["manifest"] for path in (old_path,new_path))
    focal=json.loads(veto.read_bytes())
    newfiles=sorted(k for k in b if k.endswith("_crmask.fits"))
    assert len(newfiles)==4
    focus=[]
    chips={}
    for leaf in newfiles:
        old=load(control,leaf,a[leaf])
        new=load(base,leaf,b[leaf])
        assert old.shape==new.shape and old.ndim==2
        assert set(np.unique(old))==set(np.unique(new))=={0,1}
        before=old==0
        after=new==0
        chips[leaf]=dict(pixels=int(old.size), priorRejected=int(before.sum()),
            candidateRejected=int(after.sum()), bothRejected=int((before&after).sum()),
            priorOnlyRejected=int((before&~after).sum()), candidateOnlyRejected=int((~before&after).sum()))
        if a[leaf]==focal["maskSha256"]:
            for row in focal["rows"]:
                x,y=row["detectorXY"]
                assert before[y,x]
                focus.append(dict(detectorXY=[x,y], relativeXY=row["relativeXY"],
                    trail=row["trail"], priorRejected=True,candidateRejected=bool(after[y,x])))
    assert len(focus)==8
    doc=dict(controlReceiptSha256=digest(old_path),candidateReceiptSha256=digest(new_path),
        focalEvidenceSha256=digest(veto),comparisonDomain="full-detector masks before peer-footprint application",
        charts=chips,focalCore=focus, remainingFocalVetoes=sum(r["candidateRejected"] for r in focus),
        remainingFocalTrailVetoes=sum(r["candidateRejected"] and r["trail"] for r in focus),
        scientificClosures=0)
    data=(json.dumps(doc,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
    out=base/"riscontro-differenze-maschere.json"
    if verify:
        assert out.read_bytes()==data
    else:
        with out.open("xb") as f:f.write(data)
    print(json.dumps(doc))

if __name__=="__main__":
    main()

