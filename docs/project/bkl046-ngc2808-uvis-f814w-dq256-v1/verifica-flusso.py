"""Use recomputed UVIS masks only where the paired exposure covers the pixel."""
from collections import Counter
from contextlib import ExitStack
import json
from pathlib import Path
from runpy import run_path
import sys

base=Path(__file__).resolve().parent
control=Path(r"O:\BKL046-NGC2808-F814W-UVIS-maschere-v1")
source=Path(r"O:\BKL046-NGC2808-F814W-UVIS-v1")
baseline=run_path(str(source/"verifica-carica-uvis.py"))
prior=baseline["prior"]
np,fits,WCS=(prior[k] for k in ("np","fits","WCS"))
groups=(("ib4605ggq","ib4605glq"),("ib4605ghq","ib4605gnq"))
margin=4


class PairBoundMask:
    def __init__(self, archived, candidate, current, others):
        self.archived=archived
        self.candidate=candidate
        self.current=current
        self.others=others
        self.shape=archived.shape

    @property
    def section(self):
        return self

    def __getitem__(self, region):
        y,x=region
        yy,xx=np.mgrid[y,x]
        locations=np.column_stack((xx.ravel(),yy.ravel()))
        world=self.current.all_pix2world(locations,0)
        covered=np.zeros(len(locations),dtype=bool)
        for w,shape in self.others:
            pos=w.all_world2pix(world,0,quiet=True)
            covered|=(pos[:,0]>=margin)&(pos[:,0]<shape[1]-margin)&(pos[:,1]>=margin)&(pos[:,1]<shape[0]-margin)
        expected=self.archived[region]
        new=self.candidate[region]
        out=np.where(covered.reshape(xx.shape),new,expected)
        assert np.array_equal(out&0xEFFF,expected&0xEFFF)
        return out


def main():
    verify=sys.argv[1:]==["--verify"]
    assert verify or not sys.argv[1:]
    origpath=source/"riscontro-carica-uvis-f814w.json"
    original=json.loads(origpath.read_bytes())
    cfg=original["effectiveProtocol"]
    deep=dict(cfg,anchorGmag=original["longAnchorGmag"])
    ids,values=prior["ast"]["catalogue"](source/"gaia-uvis.csv",cfg)
    prior["extract"].__globals__["CONFIG"]=cfg
    pams={}
    for row in json.loads((source/"pam-pins.json").read_bytes()):
        p=baseline["load"](source/row["file"],row["sha256"])
        pams[row["chip"]]=fits.getdata(p,row["hdu"])
    input_path=base/"inputs.json"
    records=json.loads(input_path.read_bytes())["frames"]
    receipt=base/"esito-guest.json"
    masks=json.loads(receipt.read_bytes())["manifest"]
    fixed=json.loads((control/"esito-guest.json").read_bytes())["manifest"]
    peers={r:s for a,b in groups for r,s in ((a,b),(b,a))}
    wcs={}
    tables={}
    data={}
    with ExitStack() as stack:
        for r in baseline["roots"]:
            row=records[r]
            path=baseline["load"](source/"flc"/row["file"],row["sha256"])
            h=stack.enter_context(fits.open(path,memmap=False))
            expected=original["astrometry"][r]
            tables[r]=prior["positions"](h,values,deep if r in baseline["longs"] else cfg)
            assert {str(x["chip"]):x["stats"] for x in tables[r].values()}==expected
            wcs[r]=[(WCS(h["SCI",ext].header,fobj=h),h["SCI",ext].shape) for ext in (1,2)]
            data[r]={ext:np.asarray(h["DQ",ext].data,dtype=np.uint16) for ext in (1,2)}
        for root,table in tables.items():
            for ext,row in table.items():
                leaf=f"{root}_sci{ext}_crmask.fits"
                directory,pin=(base,masks[leaf]) if root in baseline["longs"] else (control,fixed[leaf])
                mask=fits.getdata(baseline["load"](directory/"export"/leaf,pin))
                old=data[root][ext]
                assert mask.shape==old.shape and set(np.unique(mask))=={0,1},leaf
                q=(old&0xEFFF)|np.where(mask==0,4096,0).astype(np.uint16)
                row["dq"]=PairBoundMask(old,q,wcs[root][ext-1][0],wcs[peers[root]])
        rows,common=baseline["measure"](tables,ids,values[:,5],pams)
    totals=Counter(r["status"] for r in rows)
    accepted=[r for r in rows if r.get("longAgreesWithinFivePct")]
    control_path=control/"riscontro-flusso-uvis-maschere.json"
    known=json.loads(control_path.read_bytes())
    identify=lambda r:(r["gaiaDR3"],r["long"])
    previous={identify(r):r for r in known["records"]}
    assert len(previous)==len(rows)==124 and {identify(r) for r in rows}==set(previous)
    transitions=Counter(previous[identify(r)]["status"]+" -> "+r["status"] for r in rows)
    result=dict(controlSha256=baseline["digest"](control_path),shortMasksPreserved=True,
                transitions=transitions,drizSepBits=256,originalTrialSha256=baseline["digest"](origpath),maskReceiptSha256=baseline["digest"](receipt),
                inputsSha256=baseline["digest"](input_path),peerPixelMargin=margin,
                sameAstrometry=True,maskApplicationRequiresPeerFootprint=True,
                statuses=totals,common=common,withinFivePct=len(accepted),
                distinctSourcesWithinFivePct=len({r["gaiaDR3"] for r in accepted}),
                scientificClosures=0,records=rows)
    payload=(json.dumps(result,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
    out=base/"riscontro-flusso-uvis-maschere.json"
    if verify:
        assert out.read_bytes()==payload
    else:
        with out.open("xb") as f:f.write(payload)
    print(json.dumps({k:v for k,v in result.items() if k!="records"}))

if __name__=="__main__":
    main()
