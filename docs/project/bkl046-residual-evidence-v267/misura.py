"""Replay archived-DQ photometry with the verified FPR astrometric fits."""
from collections import Counter
from contextlib import ExitStack
from hashlib import file_digest
import json
from pathlib import Path
from runpy import run_path
import sys

root_path=Path(__file__).resolve().parent
base=Path("O:/BKL046-UVIS-F814W-omega-FPR-v1")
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
    frozen=(root_path/"protocollo.json").read_bytes()
    protocol=json.loads(frozen)
    assert digest(base/"verifica-fotometria-dq-archivio.py")==protocol["analysisEngineSha"]
    path=source/"verifica-carica-omega-uvis.py"
    assert digest(path)==protocol["basePipelineSha"]
    assert digest(pipeline["support"])==protocol["chargeComparatorSha"]
    archived=base/"riscontro-fotometria-dq-archivio.json"
    assert digest(archived)==protocol["baselineReportSha"]
    assert digest(base/"riscontro-astrometria-fpr-v2.json")==protocol["astrometrySha"]
    expected=json.loads(archived.read_bytes())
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
        assert trials==expected["trials"] and common==expected["commonCoverage"]
        env=prior["compare"].__globals__
        radii=protocol["radii"]
        sky=tuple(map(tuple,protocol["sky"]))
        assert max(radii)<min(x[0] for x in sky)
        # Compile the exact two functions with only the validated aperture literals changed.
        import ast
        text=pipeline["support"].read_text(encoding="utf-8")
        components=[n for n in ast.parse(text).body if isinstance(n,ast.FunctionDef) and n.name in ("component","compare")]
        assert {n.name for n in components}=={"component","compare"}
        experiments=[]
        for radius in radii:
            chunk="\n\n".join(ast.get_source_segment(text,n) for n in components)
            assert chunk.count("rr[owned]>11")==1 and chunk.count('s["near"]<=12')==1
            chunk=chunk.replace("rr[owned]>11","rr[owned]>radius-1").replace('s["near"]<=12','s["near"]<=radius')
            local=dict(env,radius=radius,aperture=env["rr"]<=radius,annuli=sky)
            exec(compile(chunk,"fixed-radius.py","exec"),local)
            pipeline["prior"].update({name:local[name] for name in ("component","compare")})
            cases,footprint=pipeline["measure"](tables,ids,values[:,5],pams)
            experiments.append(dict(radius=radius,trials=cases,footprint=footprint))
        assert all(len(r["trials"])==len(trials) for r in experiments)
    keys=lambda rows:{(t["gaiaDR3"],t["long"]):t for t in rows}
    baseline=keys(experiments[0]["trials"])
    summary=[]
    for e in experiments:
        items=keys(e["trials"])
        assert set(items)==set(baseline) and e["footprint"]==common
        before=lambda key:baseline[key]["status"]
        measured=[r for r in items.values() if r["status"]=="MEASURED"]
        converted=[key for key,r in items.items() if before(key)=="TRAIL_NOT_CONTAINED" and r["status"]!="TRAIL_NOT_CONTAINED"]
        # Component/crowding statuses are retained, including preemptions when the aperture expands.
        summary.append(dict(radius=e["radius"],statuses=Counter(r["status"] for r in items.values()),
            nowBeyondOriginalTrailRejection=len(converted),
            previouslyUncontainedNowMeasured=sum(items[key]["status"]=="MEASURED" for key in converted),
            measured=len(measured),passes=sum(r["longAgreesWithinFivePct"] for r in measured)))
    report=dict(protocolSha256=__import__("hashlib").sha256(frozen).hexdigest(),
        baselineReproduced=True,baselineTrials=len(trials),summary=summary,
        experiments=experiments,scientificClosures=0,nativeRuns=0)
    raw=(json.dumps(report,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
    path=root_path/"riscontro.json"
    if verify:
        assert path.read_bytes()==raw
    else:
        with path.open("xb") as stream:stream.write(raw)
    print(json.dumps(dict(trials=len(trials),summary=summary),indent=2))

if __name__=="__main__":
    main()

