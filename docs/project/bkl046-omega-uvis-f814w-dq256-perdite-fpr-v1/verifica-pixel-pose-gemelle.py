"""Locate the remaining FPR-mask vetoes in the independent long peer."""
from collections import Counter
from contextlib import ExitStack
from hashlib import file_digest
from itertools import product
import json
from pathlib import Path
from runpy import run_path
import sys

base=Path(__file__).resolve().parent
root=Path(r"O:\BKL046-UVIS-F814W-omega-dq256-wcs-v2")
copy=Path(r"O:\BKL046-UVIS-F814W-omega-WCS-FITS-v1")
world=run_path(str(root/"verifica-wcs-relativa-omega.py"))
np,fits,WCS=(world[k] for k in ("np","fits","WCS"))

def digest(path):
    with path.open("rb") as f:return file_digest(f,"sha256").hexdigest()

def read(path):
    return json.loads(path.read_bytes())

def pick(dq,mask,x,y):
    region=(slice(y,y+1),slice(x,x+1))
    flag=int(dq.section[region][0,0])
    veto=int(mask[0].section[region][0,0])==0
    return dict(detectorXY=[x,y],archivedDQ=flag,mask256Reject=veto,fullWell=bool(flag&256),
                usableByUnsaturatedCriteria=(flag&0xEFFF) in (0,64) and not veto)

def main():
    assert sys.argv[1:] in ([],["--verify"])
    verify=bool(sys.argv[1:])
    loss=base/"riscontro-perdita-supporto-omega-fpr.json"
    receipt=root/"esito-guest.json"
    assert read(receipt)["linuxGuestVerifiedRegisteredWcs"]
    fit=copy/"riscontro-serializzazione-wcs.json"
    files=read(fit)["files"]
    masks=read(receipt)["manifest"]
    sources=read(root/"riscontro-fotometria-candidate.json")
    by_case={(r["gaiaDR3"],r["long"]):r for r in sources["trials"]}
    detail=read(loss)
    assert detail["reportSha256"]["candidate"]==digest(root/"riscontro-fotometria-candidate.json")
    evidence=[]
    with ExitStack() as stack:
        images={}
        for frame,row in files.items():
            file=copy/"registered"/f"{frame}_flc.fits"
            assert digest(file)==row["registeredSha256"]
            h=stack.enter_context(fits.open(file,memmap=False))
            extensions={}
            for i in (1,2):
                sci=h["SCI",i]
                chip=sci.header["CCDCHIP"]
                assert sci.header["WCSNAME"]=="BKL046-FPR-AFFINE-01"
                name=f"candidate-{frame}_sci{i}_crmask.fits"
                m=root/"export"/name
                assert digest(m)==masks[name]
                mask=stack.enter_context(fits.open(m,memmap=False))
                extensions[chip]=(WCS(sci.header,fobj=h),h["DQ",i],mask)
            images[frame]=extensions
        for case in detail["cases"]:
            ident=(case["gaiaDR3"],case["long"])
            current=by_case[ident]
            x,y=current["centerXY"]
            chip=current["chips"][0]
            peer_root,=(frame for frame in images if frame!=case["long"])
            first,dq,mask=images[case["long"]][chip]
            second,peer_flags,peer_mask=images[peer_root][chip]
            tracked=[]
            for px in case["changedCommonPixels"]:
                old,new=(px[k] for k in ("archived","candidate"))
                if not old["common"] or new["common"]:
                    continue
                assert new["longDQ"]&4096 and all(new["shortGood"])
                dx,dy=new["relativeXY"]
                loc=[x+dx,y+dy]
                actual=pick(dq,mask,*loc)
                assert actual["mask256Reject"] and actual["archivedDQ"]==old["longDQ"]
                w=first.all_pix2world([loc],0)
                pos=second.all_world2pix(w,0,quiet=True)[0]
                assert np.isfinite(pos).all()
                nx,ny=map(int,np.rint(pos))
                x0,y0=map(int,np.floor(pos))
                height,width=peer_flags.shape
                assert 0<=x0<width-1 and 0<=y0<height-1
                near=pick(peer_flags,peer_mask,nx,ny)
                neighbors=[pick(peer_flags,peer_mask,i,j) for j,i in product(range(y0,y0+2),range(x0,x0+2))]
                tracked.append(dict(first=actual, relativeXY=[dx,dy],core=new["core"],trail=new["trail"],
                    peerClosest=near,peerContinuousXY=pos.tolist(),peerDistancePx=float(np.linalg.norm(pos-[nx,ny])),
                    peerFourNeighbors=neighbors,
                    allPeerNeighborsUsableByUnsaturatedCriteria=all(n["usableByUnsaturatedCriteria"] for n in neighbors)))
            row=Counter()
            for item in tracked:
                row["lost"]+=1
                row["core"]+=item["core"]
                row["trail"]+=item["trail"]
                row["peerSaturatedNearest"]+=item["peerClosest"]["fullWell"]
                row["peerMaskRejectNearest"]+=item["peerClosest"]["mask256Reject"]
                row["allFourPeerSamplesUsable"]+=item["allPeerNeighborsUsableByUnsaturatedCriteria"]
            evidence.append(dict(gaiaDR3=ident[0],long=ident[1],peer=peer_root,chip=chip,totals=row,positions=tracked))
    report=dict(lossReportSha256=digest(loss),guestReceiptSha256=digest(receipt),registeredFitsReceiptSha256=digest(fit),
        comparisonScope="Paired 697 s observations. Native-grid witness with nearest and four-neighbor flags only.",
        interpolatedSignal=False,scienceRecoveryProven=False,evidence=evidence,scientificClosures=0)
    out=base/"riscontro-pixel-pose-gemelle.json"
    payload=(json.dumps(report,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
    if verify:assert out.read_bytes()==payload
    else:
        with out.open("xb") as f:f.write(payload)
    print(json.dumps({r["gaiaDR3"]:r["totals"] for r in evidence}))

if __name__=="__main__":
    main()

