"""Compare recalculated mask loss in a fixed sample of confirmed stellar cores."""
from collections import Counter
from hashlib import file_digest
import json
from pathlib import Path
from runpy import run_path
import sys

base=Path(__file__).resolve().parent
raw=Path(r"O:\BKL046-UVIS-F814W-omega-dq256-v2")
aligned=Path(r"O:\BKL046-UVIS-F814W-omega-dq256-wcs-v2")
source=Path(r"O:\BKL046-UVIS-F814W-replica-archivio-v1")
dependency=run_path(str(raw/"verifica-wcs-relativa-omega.py"))
np,fits=(dependency[k] for k in ("np","fits"))

def digest(path):
    with path.open("rb") as f:return file_digest(f,"sha256").hexdigest()

def main():
    args=sys.argv[1:]
    assert args in (["archive"],["fpr"],["archive","--verify"],["fpr","--verify"])
    mode=args[0]
    verify=len(args)==2
    folder={"archive":raw,"fpr":aligned}[mode]
    input_path=raw/"inputs.json"
    inputs=json.loads(input_path.read_bytes())["frames"]
    centre_path=base/"centri-stellari-congelati.json"
    fixed=json.loads(centre_path.read_bytes())
    assert fixed["inputsSha256"]==digest(input_path)
    assert fixed["archivedDQUsedForCentroids"] and not fixed["selectionUsesNewMasks"]
    receipt_path=folder/"esito-guest.json"
    receipt=json.loads(receipt_path.read_bytes())
    assert bool(receipt.get("linuxGuestVerifiedRegisteredWcs"))==(mode=="fpr")
    assert receipt["maskFiles"]==8 and receipt["onlyParameterChanged"]=="driz_sep_bits"
    perchip={}
    changed=[]
    for chip,group in fixed["results"].items():
        rows=group["measuredPixels"]
        assert len(rows)==group["matched"]
        assert [r["id"] for r in rows]==group["sourceIds"]
        paired={row["id"]:{} for row in rows}
        all_frames={}
        for root,entry in inputs.items():
            path=source/"flc"/entry["file"]
            assert digest(path)==entry["sha256"]
            with fits.open(path,memmap=False) as h:
                ext,=[n for n in (1,2) if str(h["SCI",n].header["CCDCHIP"])==chip]
                masks={}
                for role in ("control","candidate"):
                    name=f"{role}-{root}_sci{ext}_crmask.fits"
                    mask=folder/"export"/name
                    assert digest(mask)==receipt["manifest"][name]
                    masks[role]=fits.getdata(mask)
                assert masks["control"].shape==masks["candidate"].shape==h["SCI",ext].shape
                counts=Counter()
                for row in rows:
                    x,y=row["centres"][root]
                    region=np.s_[y-1:y+2,x-1:x+2]
                    dq=h["DQ",ext].section[region]
                    assert dq.shape==(3,3) and np.isin(dq,[0,64]).all()
                    marks={role:int((mask[region]==0).sum()) for role,mask in masks.items()}
                    centres={role:bool(mask[y,x]==0) for role,mask in masks.items()}
                    counts["anyCoreControl"]+=marks["control"]>0
                    counts["anyCoreCandidate"]+=marks["candidate"]>0
                    counts["centerControl"]+=centres["control"]
                    counts["centerCandidate"]+=centres["candidate"]
                    counts["corePixelControl"]+=marks["control"]
                    counts["corePixelCandidate"]+=marks["candidate"]
                    paired[row["id"]][root]=marks
                    if any(marks.values()):
                        changed.append(dict(chip=chip,root=root,sourceId=row["id"],
                            detectorXY=[x,y],coreBadPixels=marks,centralPixelRejected=centres))
                all_frames[root]=dict(pairs=len(rows),counts=counts)
        subjects=Counter()
        for star in paired.values():
            assert len(star)==2
            for role in ("control","candidate"):
                subjects[role]+=any(m[role]>0 for m in star.values())
        perchip[chip]=dict(uniqueStars=len(rows),anyFrameCoreClipped=subjects,frames=all_frames)
    assert sum(r["uniqueStars"] for r in perchip.values())==866
    doc=dict(mode=mode,selectionSha256=digest(centre_path),guestReceiptSha256=digest(receipt_path),
        scope="Previously matched isolated stars with complete archived 3x3 DQ core; does not label artifacts.",
        results=perchip, affectedCoreObservations=changed, nativePixInsight=False, scientificClosures=0)
    out=base/f"riscontro-controlli-stellari-{mode}.json"
    payload=(json.dumps(doc,indent=2,sort_keys=True,allow_nan=False)+"\n").encode()
    if verify:assert out.read_bytes()==payload
    else:
        with out.open("xb") as f:f.write(payload)
    print(json.dumps(perchip))

if __name__=="__main__":
    main()

