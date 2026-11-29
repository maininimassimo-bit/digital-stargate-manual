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
pam_base=Path(r"O:\BKL046-NGC2808-F814W-UVIS-v1")
pipeline=run_path(str(source/"verifica-carica-omega-uvis.py"))
prior=pipeline["prior"]
np,fits,WCS,Time=(prior[k] for k in ("np","fits","WCS","Time"))

def digest(path):
    with path.open("rb") as f:return file_digest(f,"sha256").hexdigest()

def main():
    assert sys.argv[1:] in ([],["--verify"])
    verify=bool(sys.argv[1:])
    fit_file=base/"riscontro-astrometria-fpr-v2.json"
    fpr=json.loads(fit_file.read_bytes())
    assert fpr["protocolSha256"]==digest(base/"protocollo-v2.json") and fpr["chipExposurePasses"]==8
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
    with ExitStack() as stack:
        tables={}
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
        trials,common=pipeline["measure"](tables,ids,values[:,5],pams)
    dispositions=Counter(t["status"] for t in trials)
    passed=[r for r in trials if r.get("longAgreesWithinFivePct")]
    report=dict(qualifiedAstrometrySha256=digest(fit_file), originalReportSha256=digest(original_file),
        gaiaScienceCatalogueSha256=cfg["catalogueSha256"],dqMode="archived",commonCoverage=common,
        acceptedWithinFivePct=len(passed),uniquePassingSources=len({r["gaiaDR3"] for r in passed}),
        statuses=dispositions,trials=trials,scientificClosures=0,nativePixInsight=False)
    raw=(json.dumps(report,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
    path=base/"riscontro-fotometria-dq-archivio.json"
    if verify:
        assert path.read_bytes()==raw
    else:
        with path.open("xb") as stream:stream.write(raw)
    print(json.dumps(dict(trials=len(trials),statuses=dispositions,common=common,passes=len(passed))))

if __name__=="__main__":
    main()

