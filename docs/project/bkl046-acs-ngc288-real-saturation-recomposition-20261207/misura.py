"""Transfer the exact NGC104 recomposition protocol to the frozen NGC288 cohort."""
from collections import Counter
from hashlib import file_digest,sha256
import json
from pathlib import Path
import runpy
import sys

HERE=Path(__file__).resolve().parent
BASE=HERE.parent
LONG=BASE/"BKL046-NGC288-recupero-carica-v1"
SHORT=BASE/"BKL046-NGC288-FLT-fotometria-v1"
RECOMPOSE=BASE/"BKL046-NGC104-Ricomposizione-Reale-20261207"
PINS={
    "ngc104Method":"0345c7fc244dc ded196f989caef615dad1bc8c581f5ef61142ae0da21916479d".replace(" ",""),
    "ngc104Plan":"5bb2b1650a81fefc8c0c177153cae478ff4a4f3daf4a4704259e2b45904ce105",
    "longPlan":"8d8a972dc04031f60ff720b13320184ed494f2182433f99cf9561ffba04f1823",
    "longManifest":"ecc76844d429afd960ec909556694a6774aee52efa5b2edd9eb3008b6c151e4a",
    "longResult":"82e488369e50dd2aa8779cea7ed613c95de5b1bbd52d63e874df044a744724e8",
    "shortPlan":"aeafee080cb431a4525f454ae f2e82baeddc07eb541c51b06a7c0b856f5befe6".replace(" ",""),
    "shortPositions":"b93aee57161e9d614b5ff2ccbeb3f429d48a77770a02bc80ac8405fffe7062b0",
    "shortResult":"cb004d4367b4ccc61fda72f07fe02cd498c08f50835fb7cc9afe48b3d2a2f00c",
}
ROOTS=("j9l9abyoq","j9l9ada9q")


def need(ok,message):
    if not ok:
        raise ValueError(message)


def read(path,sha):
    value=path.read_bytes()
    need(sha256(value).hexdigest()==sha,f"Pin differs: {path.name}")
    return value


def file_pin(path,sha):
    with path.open("rb") as stream:
        need(file_digest(stream,"sha256").hexdigest()==sha,f"FITS file differs: {path.name}")


def load(h,meta):
    primary=h[0].header
    need(primary["PROPOSID"]==10775 and primary["ROOTNAME"].lower()==meta["root"]
         and primary["EXPTIME"]==meta["exptime"] and primary["CCDGAIN"]==2
         and "F606W" in (primary["FILTER1"],primary["FILTER2"]),"Exposure identity differs")
    image,=(v for v in h if v.name=="SCI" and v.header["CCDCHIP"]==meta["chip"])
    need(image.shape==(2048,4096) and image.header["BUNIT"]=="ELECTRONS"
         and image.header["LTV1"]==image.header["LTV2"]==0,"Detector geometry differs")
    return image,h["DQ",image.ver],h["ERR",image.ver]


def shorter(statistics,positions,chosen,plan,pam,measure,fits,np):
    pos={(r["gaiaDR3"],r["root"]):r for r in positions["samples"]}
    refs={}
    for source in chosen:
        row,=[r for r in statistics["comparisons"] if r["gaiaDR3"]==source]
        primary=[r for r in row["comparisons"] if r["radius"]==12]
        need(len(primary)==2 and all(r["status"]=="MEASURED" and r["withinFivePct"] for r in primary),
             "Short-reference qualification changed")
        refs[source]=[]
        for root,delta in zip(ROOTS,row["localPeakOffsets"],strict=True):
            mesh=pos[source,root]
            ref=dict(root=root,chip=mesh["chip"],center=np.asarray(mesh["flcXY"])+np.asarray(delta))
            refs[source].append(ref)
    stamps={}
    for index,root in enumerate(ROOTS):
        relative=f"inputs/{root}.fits"
        path=SHORT/relative
        file_pin(path,plan["files"][relative])
        with fits.open(path,memmap=False) as ff:
            for source,seq in refs.items():
                ref=seq[index]
                p=measure["stamp"](ff,ref["center"],dict(root=root,chip=ref["chip"],exptime=10),
                                   load,pam[ref["chip"]],np)
                stamps[source,index]=p
    return stamps


def summarize(rows,np):
    measured=[v for r in rows for v in r.get("trials",[]) if v["status"]=="MEASURED"]
    result={}
    if not measured:
        return result
    for width in (0,1,2,3):
        pairs=[(t,next(v for v in t["variants"] if v["widthPx"]==width)) for t in measured]
        metrics=[]
        for row in rows:
            local=[t for t in row.get("trials",[]) if t["status"]=="MEASURED"]
            if len(local)==4:
                variants=[next(v for v in t["variants"] if v["widthPx"]==width) for t in local]
                metrics.append(all(v["withinReferenceTolerance"] for v in variants))
        result[str(width)]=dict(
            sameSupportComparisons=len(pairs),
            within5Pct=sum(v["withinReferenceTolerance"] for _,v in pairs),
            directWithin5Pct=sum(t["directChargeWithinTolerance"] for t,_ in pairs),
            medianAbsoluteFluxErrorPct=float(np.median([abs(v["fluxErrorPct"]) for _,v in pairs])),
            directMedianAbsoluteFluxErrorPct=float(np.median([abs(t["directChargeErrorPct"]) for t,_ in pairs])),
            medianBoundaryRmsElectronsPerSecond=float(np.median([v["boundaryGradientRmsElectronsPerSecond"] for _,v in pairs])),
            directMedianBoundaryRmsElectronsPerSecond=float(np.median([t["directChargeBoundaryRmsElectronsPerSecond"] for t,_ in pairs])),
            pairedComparisonsWithLowerAbsFluxError=sum(abs(v["fluxErrorPct"])<abs(t["directChargeErrorPct"]) for t,v in pairs),
            pairedComparisonsWithLowerBoundaryRms=sum(v["boundaryGradientRmsElectronsPerSecond"]<t["directChargeBoundaryRmsElectronsPerSecond"] for t,v in pairs),
            sourceExposurePairsWithFourMeasurements=len(metrics),
            sourceExposurePairsAllFourWithin5Pct=sum(metrics))
    return result


def main(output,fits,np):
    plan=json.loads(read(RECOMPOSE/"protocollo.json",PINS["ngc104Plan"]))
    read(RECOMPOSE/"misura.py",PINS["ngc104Method"])
    method=runpy.run_path(str(RECOMPOSE/"misura.py"))
    parent=json.loads(read(LONG/"protocollo.json",PINS["longPlan"]))
    prior=json.loads(read(LONG/"riscontro.json",PINS["longResult"]))
    roster=json.loads(read(LONG/"manifest.json",PINS["longManifest"]))
    short_plan=json.loads(read(SHORT/"protocollo.json",PINS["shortPlan"]))
    pos=json.loads(read(SHORT/"posizioni.json",PINS["shortPositions"]))
    photometry=json.loads(read(SHORT/"riscontro.json",PINS["shortResult"]))
    need(plan["minApertureSupport"]==parent["minimumSupport"]==short_plan["minimumSupport"]
         and plan["skyAnnuliPx"]==parent["skyAnnuli"]==short_plan["skyAnnuli"],"Measurement controls differ")
    need(list(photometry["roots"])==list(ROOTS) and [r["root"] for r in roster]==
         [r["root"] for r in prior["exposures"]] and len(roster)==8,"Exposure roster changed")
    selected=sorted(prior["sourceSummary"])
    need(len(selected)==8 and all(sorted(e["results"])==selected for e in prior["exposures"]),
         "Source roster changed")
    pam={}
    for chip in (1,2):
        name=f"wfc{chip}_newpam.fits"
        file_pin(LONG/name,parent["pins"][name])
        pam[chip]=fits.getdata(LONG/name)
    short=shorter(photometry,pos,selected,short_plan,pam,method,fits,np)
    y,x=np.mgrid[-30:31,-30:31]
    radius=np.hypot(y,x)
    records=[]
    for spec,previous in zip(roster,prior["exposures"],strict=True):
        path=LONG/spec["name"]
        need(path.stat().st_size==spec["size"],"Long FITS size differs")
        file_pin(path,spec["sha256"])
        with fits.open(path,memmap=False) as long:
            for source in selected:
                old=previous["results"][source]
                row=dict(root=spec["root"],source=source,previousStatus=old["status"])
                if old["status"]!="MEASURED":
                    records.append(dict(row,status="PREVIOUS_SUPPORT_SCREEN_FAILED"))
                    continue
                chip=old["chip"]
                target=method["stamp"](long,old["centerXY"],dict(root=spec["root"],chip=chip,exptime=130),
                                       load,pam[chip],np)
                trail=method["trail_mask"](target,np)
                need(int(trail.sum())==old["trailPixels"] and not np.any((target["dq"][trail]&2048)!=0),
                     "Full-well component differs or contains ADC-clipped pixels")
                trials=[]
                for donor,reference in ((0,1),(1,0)):
                    for lo,hi in plan["skyAnnuliPx"]:
                        found=method["evaluate"](target,short[source,donor],short[source,reference],trail,
                                                 plan,y,x,np,(radius>=lo)&(radius<=hi))
                        trials.append(dict(donor=ROOTS[donor],reference=ROOTS[reference],skyAnnulusPx=[lo,hi],**found))
                records.append(dict(row,status="RECOMPOSITION_EVALUATED",trials=trials))
    need(Counter(r["status"] for r in records)=={"RECOMPOSITION_EVALUATED":41,"PREVIOUS_SUPPORT_SCREEN_FAILED":23},
         "Parent eligibility denominator differs")
    payload=dict(schema="BKL046_ACS_NGC288_REAL_SATURATION_RECOMPOSITION_TRANSFER_V1",pins=PINS,
                 sourceCount=len(selected),longExposureCount=len(roster),cases=records,
                 variantSummary=summarize(records,np),nativeExecutions=0,scientificClosures=0)
    with output.open("x",encoding="utf-8",newline="\n") as writer:
        json.dump(payload,writer,sort_keys=True,indent=2,allow_nan=False)
        writer.write("\n")


if __name__=="__main__":
    sys.path.insert(0,str(BASE/"BKL046-ACS-WFC-runtime-7.2.0"))
    from astropy.io import fits
    import numpy as np
    main(Path(sys.argv[1]),fits,np)
