"""Use independent Gaia anchor fits to align saturated and guide exposures."""
from collections import Counter
from contextlib import ExitStack
import json
from pathlib import Path
import runpy
import sys
import warnings

HERE=Path(__file__).resolve().parent
BASE=HERE.parent
TRANSFER=BASE/"BKL046-NGC288-Ricomposizione-Reale-20261207"
TRANSFER_SHA="56131bf17a01ddcd989a7a39426bd0b96a2b37a385503d2abcf42d7c78662d77"
ROOTS=("j9l9abyoq","j9l9ada9q")
WCS_EVIDENCE_SHA="2f71bc84c14d300dd698d3133225ba0812a82a9a601119e66bd25a8834e80468"


def need(ok,message):
    if not ok:
        raise ValueError(message)


def astro(sci,hdus,WCS):
    return WCS(sci.header,hdus).celestial


def forward(native,coeff,np):
    return native+coeff[0]+(native/4096.)@coeff[1:]


def inverse(measured,coeff,np):
    return (measured-coeff[0])@np.linalg.inv(np.eye(2)+coeff[1:]/4096.)


def project(x,y,origin,src_wcs,src_coeff,dst_wcs,dst_coeff,dst_origin,np):
    detector=np.column_stack((x.ravel()+origin[0],y.ravel()+origin[1]))
    coords=inverse(detector,src_coeff,np)
    lon,lat=src_wcs.all_pix2world(coords[:,0],coords[:,1],0)
    px,py=dst_wcs.all_world2pix(lon,lat,0,quiet=True)
    loc=forward(np.column_stack((px,py)),dst_coeff,np)-np.asarray(dst_origin)
    need(np.isfinite(loc).all(),"Nonfinite astrometric transform")
    return loc[:,0].reshape(x.shape),loc[:,1].reshape(y.shape)


def prep_short(transfer,short,plan,positions,photometry,source_ids,pam,cfg,qualified,method,fits,WCS,np):
    loc={(r["gaiaDR3"],r["root"]):r for r in positions["samples"]}
    summary={r["gaiaDR3"]:r for r in photometry["comparisons"] if r["gaiaDR3"] in source_ids}
    fits_summary=[]
    products={}
    fit_rows={(row["root"],row["chip"]):row for row in qualified["shortFits"]}
    need(len(fit_rows)==4,"Independent short evidence roster")
    for index,root in enumerate(ROOTS):
        relative,archive=f"inputs/{root}.fits",f"inputs/{root}-mast.fits"
        path,archive_path=short/relative,short/archive
        transfer["file_pin"](path,plan["files"][relative])
        transfer["file_pin"](archive_path,plan["files"][archive])
        with ExitStack() as stack:
            ff=stack.enter_context(fits.open(path,memmap=False))
            aa=stack.enter_context(fits.open(archive_path,memmap=False))
            need(ff[0].header["EXPSTART"]==aa[0].header["EXPSTART"],"Short epochs differ")
            chips={}
            for chip in (1,2):
                info=dict(root=root,chip=chip,exptime=10)
                sci,_,err=transfer["load"](ff,info)
                arch,_,arch_err=transfer["load"](aa,info)
                row=fit_rows[root,chip]
                chosen=row["alternatives"]["unchangedWcs"]
                need(chosen["status"]=="PASS" and chosen["p90Px"]<=cfg["maximumHoldoutP90Px"]
                     and chosen["training"]>=cfg["minTraining"] and chosen["matchedHoldout"]>=cfg["minHoldout"]
                     and arch.header["WCSNAME"]==row["sourceWcs"],"Short Gaia holdout or WCS pin failed")
                need(np.array_equal(arch.data,sci.data,equal_nan=True) and
                     np.array_equal(arch_err.data,err.data,equal_nan=True),"Detector grids or science values differ")
                chips[chip]=astro(arch,aa,WCS),np.asarray(chosen["coefficients"])
                fits_summary.append(dict(root=root,chip=chip,wcs=row["sourceWcs"],fit=chosen))
            for source,row in summary.items():
                reference=loc[source,root]
                chip=reference["chip"]
                center=np.asarray(reference["flcXY"])+np.asarray(row["localPeakOffsets"][index])
                support=method["stamp"](ff,center,dict(root=root,chip=chip,exptime=10),transfer["load"],pam[chip],np)
                wcs,coeff=chips[chip]
                products[source,index]=dict(stamp=support,center=center,wcs=wcs,coeff=coeff)
    return products,fits_summary

def evaluate(long,donor,ref,geometry,trail,plan,method,ring,y,x,np):
    rr=np.hypot(y,x)
    yy,xx=np.nonzero(trail)
    distance=np.min(np.hypot(y[...,None]-(yy-30),x[...,None]-(xx-30)),axis=2)
    a=long["stamp"]
    b=donor["stamp"]
    c=ref["stamp"]
    sky=ring&a["good"]&b["good"]&c["good"]
    if sky.sum()<plan["minimumSkyPixels"]:
        return dict(status="SKY_SUPPORT_INSUFFICIENT")
    base_rate=a["pixels"]-np.median(a["pixels"][sky])
    long_rate=np.where((a["good"]|trail)&a["valid"],base_rate,np.nan)
    short=[np.where(p["good"],p["pixels"]-np.median(p["pixels"][sky]),np.nan) for p in (b,c)]
    anchored=[]
    relative=[]
    for moved,frame in zip(geometry,short,strict=True):
        ax,ay=moved
        anchored.append(method["shifted"](frame,ay-y,ax-x,y,x,np))
        center=30,30
        relative.append(dict(dx=float((ax-x)[center]),dy=float((ay-y)[center])))
    wing=a["good"]&(rr>=plan["wingAnnulusPx"][0])&(rr<=plan["wingAnnulusPx"][1])&(
         distance>plan["wingMinimumDistanceToTrailPx"])
    fit=method["choose_shift"](base_rate,short[0],wing,plan,y,x,np)
    if fit is None:
        return dict(status="WING_COMPARATOR_UNAVAILABLE",gaiaCenterOffsetPx=relative)
    guided=fit.pop("values")
    donor_gaia,truth=anchored
    aperture=rr<=plan["apertureRadiusPx"]
    valid=aperture&np.isfinite(long_rate)&np.isfinite(donor_gaia)&np.isfinite(truth)&np.isfinite(guided)
    detail=dict(gaiaCenterOffsetPx=relative,wing=fit,coverage=float(valid.sum()/aperture.sum()),
                commonPixels=int(valid.sum()),skyPixels=int(sky.sum()))
    if detail["coverage"]<plan["minApertureSupport"] or not np.all(valid[trail]):
        return dict(detail,status="COMMON_APERTURE_SUPPORT_INSUFFICIENT")
    target=float(truth[valid].sum())
    need(target>0,"Held-out reference aperture rate is nonpositive")
    width=3.
    weight=.5*(1+np.cos(np.pi*np.minimum(distance/width,1.)))
    composites=dict(direct=long_rate,
                    gaia=np.where(weight>0,(1-weight)*long_rate+weight*donor_gaia,long_rate),
                    wing=np.where(weight>0,(1-weight)*long_rate+weight*guided,long_rate))
    pairs=((np.s_[1:,:],np.s_[:-1,:]),(np.s_[:,1:],np.s_[:,:-1]))
    edges=[(q,r,(trail[q]!=trail[r])&valid[q]&valid[r]) for q,r in pairs]
    metrics={}
    for mode,candidate in composites.items():
        residual=candidate-truth
        delta=np.concatenate([(residual[q]-residual[r])[selected] for q,r,selected in edges])
        need(delta.size>0,"No common boundary")
        metrics[mode]=dict(errorPct=float(100*(candidate[valid].sum()/target-1)),
                           boundaryRmsElectronsPerSecond=float(np.sqrt(np.mean(delta**2))))
    return dict(detail,status="MEASURED",comparison=metrics,heldOutRate=target)


def main(output,fits,WCS,np):
    import hashlib
    read=lambda p,s: need(hashlib.sha256(p.read_bytes()).hexdigest()==s,f"Pin changed: {p.name}")
    read(TRANSFER/"misura.py",TRANSFER_SHA)
    transfer=runpy.run_path(str(TRANSFER/"misura.py"))
    pins=transfer["PINS"]
    long,short,old=(transfer[k] for k in ("LONG","SHORT","RECOMPOSE"))
    read=transfer["read"]
    plan=json.loads(read(old/"protocollo.json",pins["ngc104Plan"]))
    read(old/"misura.py",pins["ngc104Method"])
    method=runpy.run_path(str(old/"misura.py"))
    parent=json.loads(read(long/"protocollo.json",pins["longPlan"]))
    original=json.loads(read(long/"riscontro.json",pins["longResult"]))
    roster=json.loads(read(long/"manifest.json",pins["longManifest"]))
    short_plan=json.loads(read(short/"protocollo.json",pins["shortPlan"]))
    positions=json.loads(read(short/"posizioni.json",pins["shortPositions"]))
    photometry=json.loads(read(short/"riscontro.json",pins["shortResult"]))
    source_ids=sorted(original["sourceSummary"])
    need(len(source_ids)==8 and len(original["exposures"])==len(roster)==8,"Parent scope differs")
    cfg=json.loads(read(long/"astrometria.json",parent["pins"]["astrometria.json"]))
    evidence_path=BASE/"BKL046-NGC288-Ancore-Gaia-Profondita-DQ-20261207"/"riscontro-wcs.json"
    qualified=json.loads(read(evidence_path,WCS_EVIDENCE_SHA))
    need(qualified["schema"]=="BKL046_NGC288_SHORT_ARCHIVAL_WCS_RECALIBRATED_PIXELS_V1",
         "Unexpected qualified WCS source")
    pam={}
    for chip in (1,2):
        name=f"wfc{chip}_newpam.fits"
        transfer["file_pin"](long/name,parent["pins"][name])
        pam[chip]=fits.getdata(long/name)
    refs,short_astrometry=prep_short(transfer,short,short_plan,positions,photometry,source_ids,pam,
                                     cfg,qualified,method,fits,WCS,np)
    y,x=np.mgrid[-30:31,-30:31]
    radius=np.hypot(y,x)
    rows=[]
    for spec,prev in zip(roster,original["exposures"],strict=True):
        need(spec["root"]==prev["root"],"Exposure roster differs")
        path=long/spec["name"]
        transfer["file_pin"](path,spec["sha256"])
        with fits.open(path,memmap=False) as ff:
            wcs_cache={}
            for source in source_ids:
                evidence=prev["results"][source]
                row=dict(root=spec["root"],source=source,previousStatus=evidence["status"])
                if evidence["status"]!="MEASURED":
                    rows.append(dict(row,status="PREVIOUS_SUPPORT_SCREEN_FAILED"))
                    continue
                if not all((source,index) in refs for index in (0,1)):
                    rows.append(dict(row,status="INDEPENDENT_SHORT_ANCHORS_UNAVAILABLE"))
                    continue
                chip=evidence["chip"]
                info=dict(root=spec["root"],exptime=130,chip=chip)
                center=evidence["centerXY"]
                stamp=method["stamp"](ff,center,info,transfer["load"],pam[chip],np)
                trail=method["trail_mask"](stamp,np)
                need(int(trail.sum())==evidence["trailPixels"] and not np.any((stamp["dq"][trail]&2048)!=0),
                     "Full-well component differs or contains ADC-clipped pixels")
                if chip not in wcs_cache:
                    fit,=[r["fit"] for r in prev["registrations"] if r["chip"]==chip]
                    need(fit["status"]=="PASS" and fit["holdoutP90Px"]<=cfg["maximumHoldoutP90Px"],
                         "Long-image holdout failed")
                    image=transfer["load"](ff,info)[0]
                    wcs_cache[chip]=astro(image,ff,WCS),np.asarray(fit["affineDeltaCoefficients"])
                wcs,coeff=wcs_cache[chip]
                seq=[refs[source,index] for index in (0,1)]
                grids=[project(x,y,center,wcs,coeff,p["wcs"],p["coeff"],p["center"],np) for p in seq]
                trials=[]
                for donor,ref in ((0,1),(1,0)):
                    for lo,hi in plan["skyAnnuliPx"]:
                        result=evaluate(dict(stamp=stamp),seq[donor],seq[ref],(grids[donor],grids[ref]),
                                        trail,plan,method,(radius>=lo)&(radius<=hi),y,x,np)
                        trials.append(dict(donor=ROOTS[donor],reference=ROOTS[ref],skyAnnulusPx=[lo,hi],**result))
                rows.append(dict(row,status="EVALUATED",trials=trials))
    eligibility=Counter(r["status"] for r in rows)
    need(eligibility["EVALUATED"]+eligibility["INDEPENDENT_SHORT_ANCHORS_UNAVAILABLE"]==41
         and eligibility["PREVIOUS_SUPPORT_SCREEN_FAILED"]==23,"Parent denominator differs")
    seen=[r for row in rows for r in row.get("trials",[])]
    measured=[r for r in seen if r["status"]=="MEASURED"]
    summary={}
    for mode in ("direct","gaia","wing"):
        values=[r["comparison"][mode] for r in measured]
        if values:
            summary[mode]=dict(medianAbsoluteFluxErrorPct=float(np.median([abs(v["errorPct"]) for v in values])),
                               withinFivePct=sum(abs(v["errorPct"])<=5 for v in values),
                               medianBoundaryRms=float(np.median([v["boundaryRmsElectronsPerSecond"] for v in values])))
    result=dict(schema="BKL046_ACS_NGC288_QUALIFIED_ARCHIVAL_WCS_RECOMPOSITION_V1",shortEvidenceSha256=WCS_EVIDENCE_SHA,parentTransferSha256=TRANSFER_SHA,
                shortAnchorFits=short_astrometry,excludedAstrometricTargets=source_ids,records=rows,
                parentCaseStatuses=dict(eligibility),trialStatuses=dict(Counter(r["status"] for r in seen)),summary=summary,
                appliesSameGaiaAlignedReferenceToAllMethods=True,nativeExecutions=0,scientificClosures=0)
    with output.open("x",encoding="utf-8",newline="\n") as writer:
        json.dump(result,writer,sort_keys=True,indent=2,allow_nan=False)
        writer.write("\n")


if __name__=="__main__":
    sys.path.insert(0,str(BASE/"BKL046-ACS-WFC-runtime-7.2.0"))
    from astropy.io import fits
    from astropy.wcs import WCS,FITSFixedWarning
    import numpy as np
    warnings.filterwarnings("ignore",category=FITSFixedWarning)
    need(len(sys.argv)==2,"Unknown command line option")
    main(Path(sys.argv[1]),fits,WCS,np)
