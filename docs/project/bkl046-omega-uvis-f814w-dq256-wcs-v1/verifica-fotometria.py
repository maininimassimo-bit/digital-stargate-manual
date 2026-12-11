"""Replay archived-DQ photometry with the verified FPR astrometric fits."""
from collections import Counter
from contextlib import ExitStack
from hashlib import file_digest
import json
from pathlib import Path
from runpy import run_path
import sys

base=Path(__file__).resolve().parent
source=Path(r"O:\BKL046-UVIS-F814W-replica-archivio-v1")
fpr_base=Path(r"O:\BKL046-UVIS-F814W-omega-FPR-v1")
pam_base=Path(r"O:\BKL046-NGC2808-F814W-UVIS-v1")
pipeline=run_path(str(source/"verifica-carica-omega-uvis.py"))
prior=pipeline["prior"]
np,fits,WCS,Time=(prior[k] for k in ("np","fits","WCS","Time"))

registered=Path(r"O:\BKL046-UVIS-F814W-omega-WCS-FITS-v1")
mask_module=run_path(r"O:\BKL046-NGC2808-F814W-UVIS-maschere-v1\verifica-flusso-uvis-maschere.py")
PairBoundMask=mask_module["PairBoundMask"]

def digest(path):
    with path.open("rb") as f:return file_digest(f,"sha256").hexdigest()

def main():
    args=sys.argv[1:]
    assert args in (["control"],["candidate"],["control","--verify"],["candidate","--verify"])
    mode=args[0]
    verify=len(args)==2
    fit_file=fpr_base/"riscontro-astrometria-fpr-v2.json"
    fpr=json.loads(fit_file.read_bytes())
    assert fpr["protocolSha256"]==digest(fpr_base/"protocollo-v2.json") and fpr["chipExposurePasses"]==8
    original_file=source/"riscontro-carica-omega-uvis-f814w.json"
    original=json.loads(original_file.read_bytes())
    assert digest(original_file)==fpr["priorReportSha256"] and original["trials"]==[]
    geometry_file=source/"riscontro-impronte-omega12339.json"
    assert digest(geometry_file)==original["inputFootprintsSha256"]
    frames={r["root"]:r for r in json.loads(geometry_file.read_bytes())["frames"]}
    cfg=original["effectiveProtocol"]
    ids,values=prior["ast"]["catalogue"](source/"gaia-uvis.csv",cfg)
    prior["extract"].__globals__["CONFIG"]=cfg
    pins=pam_base/"pam-pins.json"
    assert digest(pins)==original["pamReceiptSha256"]
    pams={row["chip"]:fits.getdata(pipeline["load"](pam_base/row["file"],row["sha256"]),row["hdu"])
          for row in json.loads(pins.read_bytes())}
    receipt=base/"esito-guest.json"
    masks=json.loads(receipt.read_bytes())["manifest"]
    with ExitStack() as stack:
        tables={}
        long_wcs={}
        long_dq={}
        for root in original["exposureSeconds"]:
            entry=frames[root]
            path=pipeline["load"](source/"flc"/entry["leaf"],entry["sha256"])
            h=stack.enter_context(fits.open(path,memmap=False))
            epoch=float(Time(h[0].header["EXPSTART"],format="mjd",scale="utc").tcb.jyear)
            assert epoch==fpr["frames"][root]["epochTCB"]
            ra,dec,_,_=prior["ast"]["sky"](values,epoch)
            table={}
            for ext in (1,2):
                sci,err,dq=(h[k,ext] for k in ("SCI","ERR","DQ"))
                chip=sci.header["CCDCHIP"]
                stats=fpr["frames"][root]["chips"][str(chip)]
                assert stats["status"]=="PASS" and stats["holdoutP90Px"]<=cfg["maximumHoldoutP90Px"]
                assert stats["train"]>=cfg["minTraining"] and stats["holdout"]>=cfg["minHoldout"]
                raw=WCS(sci.header,fobj=h)
                points=np.column_stack(raw.all_world2pix(ra,dec,0,quiet=True))
                finite=np.isfinite(points).all(axis=1)
                points[finite]+=prior["astro"]["design"](points[finite])@np.array(stats["coef"])
                table[ext]=dict(sci=sci,err=err,dq=dq,stats=stats,coords=points,chip=chip)
            tables[root]=table
            if root in pipeline["longs"]:
                pins_registered=json.loads((base/"inputs.json").read_bytes())["frames"]
                rectified=pipeline["load"](registered/"registered"/entry["leaf"],pins_registered[root]["sha256"])
                bound=stack.enter_context(fits.open(rectified,memmap=False))
                long_wcs[root]={i:(WCS(bound["SCI",i].header,fobj=bound),bound["SCI",i].shape) for i in (1,2)}
                long_dq[root]={i:np.asarray(h["DQ",i].data,dtype=np.uint16) for i in (1,2)}
        for root,table in tables.items():
            if root not in long_dq:
                continue
            peer,=(r for r in long_dq if r!=root)
            for ext,row in table.items():
                leaf=f"{mode}-{root}_sci{ext}_crmask.fits"
                mask=fits.getdata(pipeline["load"](base/"export"/leaf,masks[leaf]))
                old=long_dq[root][ext]
                assert mask.shape==old.shape and set(np.unique(mask))=={0,1}
                new=(old&0xEFFF)|np.where(mask==0,4096,0).astype(np.uint16)
                row["dq"]=PairBoundMask(old,new,long_wcs[root][ext][0],tuple(long_wcs[peer].values()))
        trials,common=pipeline["measure"](tables,ids,values[:,5],pams)
    dispositions=Counter(t["status"] for t in trials)
    passed=[r for r in trials if r.get("longAgreesWithinFivePct")]
    report=dict(qualifiedAstrometrySha256=digest(fit_file), originalReportSha256=digest(original_file),
        gaiaScienceCatalogueSha256=cfg["catalogueSha256"],dqMode=mode,guestReceiptSha256=digest(receipt),shortMasks="archived",peerPixelMargin=4,commonCoverage=common,
        acceptedWithinFivePct=len(passed),uniquePassingSources=len({r["gaiaDR3"] for r in passed}),
        statuses=dispositions,trials=trials,scientificClosures=0,nativePixInsight=False)
    raw=(json.dumps(report,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
    path=base/f"riscontro-fotometria-{mode}.json"
    if verify:
        assert path.read_bytes()==raw
    else:
        with path.open("xb") as stream:stream.write(raw)
    print(json.dumps(dict(trials=len(trials),statuses=dispositions,common=common,passes=len(passed))))

if __name__=="__main__":
    main()

