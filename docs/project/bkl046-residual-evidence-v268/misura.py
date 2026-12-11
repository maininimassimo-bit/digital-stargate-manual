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
        new_source=Path("O:/BKL046-Omega-UVIS-scienze-aperture-v1/riscontro.json")
        assert digest(new_source)==protocol["previousReportSha"]
        prior_radii=json.loads(new_source.read_bytes())
        assert trials==expected["trials"] and common==expected["commonCoverage"]
        adc_bit,full_well=protocol["adcBit"],protocol["fullWellBit"]
        rr=prior["compare"].__globals__["rr"]
        monitor=prior["component"]
        planes=[]
        for name,table in tables.items():
            for row in table.values():
                flags=np.asarray(row["dq"].data,dtype=np.uint16)
                adc=(flags&adc_bit)!=0
                fw=(flags&full_well)!=0
                planes.append(dict(exposure=name,chip=row["chip"],adc=int(adc.sum()),
                             adcNotFullWell=int((adc&~fw).sum()),fullWell=int(fw.sum())))
        trial_map={(row["gaiaDR3"],row["long"]):row for row in trials}
        current={}
        for i in np.flatnonzero((values[:,5]>=11)&(values[:,5]<=18)):
            mag=values[:,5]
            for name in pipeline["longs"]:
                key=(str(ids[i]),name)
                if key not in trial_map:
                    continue
                mapping=prior["position"](tables[name],i,mag,mag[i])
                stamp=pipeline["stamp"](tables[name],mapping,pams,name)
                assert stamp["centre"]==trial_map[key]["centerXY"]
                flags=stamp["dq"]
                status,owned=monitor(flags)
                adc=(flags&adc_bit)!=0
                item=dict(source=key[0],exposure=name,primaryStatus=trial_map[key]["status"],
                    componentStatus=status,adcInCore=int((adc&(rr<=3)).sum()),
                    adcOnOwnedTrail=int((adc&owned).sum()) if owned is not None else None,
                    adcInApertures={r:int((adc&(rr<=r)).sum()) for r in protocol["radii"]})
                assert key not in current
                current[key]=item
        assert set(current)==set(trial_map)
        diagnostics=[]
        for radius_plan in prior_radii["experiments"]:
            radius=radius_plan["radius"]
            old_status={(row["gaiaDR3"],row["long"]):row["status"] for row in radius_plan["trials"]}
            assert set(old_status)==set(current)
            flagged=[key for key,row in current.items() if row["adcInApertures"][radius]]
            dispositions=Counter(old_status[key] for key in flagged)
            assert dispositions["MEASURED"]==0
            if dispositions["ADC_CLIPPING"]==0:
                dispositions.pop("ADC_CLIPPING",None)
            diagnostics.append(dict(radius=radius,aperturesWithAdc=len(flagged),reportedRejectionReasons=dispositions))
    report=dict(protocolSha256=__import__("hashlib").sha256(frozen).hexdigest(),
        exposures=planes,knownSourceExposures=len(trials),adcInAnyCore=sum(x["adcInCore"]>0 for x in current.values()),
        totalAdcPixels=sum(x["adc"] for x in planes),apertureAudit=diagnostics,
        trials=list(current.values()),baselineReproduced=True,scientificClosures=0,nativeRuns=0)
    raw=(json.dumps(report,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
    path=root_path/"riscontro.json"
    if verify:
        assert path.read_bytes()==raw
    else:
        with path.open("xb") as stream:stream.write(raw)
    print(json.dumps({k:v for k,v in report.items() if k!="trials"},indent=2))

if __name__=="__main__":
    main()

