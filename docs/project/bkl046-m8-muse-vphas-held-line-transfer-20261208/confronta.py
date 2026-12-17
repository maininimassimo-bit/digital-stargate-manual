"""Link resolved MUSE line predictors to held portions of the NB659 CCD image."""
import hashlib
import json
from pathlib import Path
import sys

ROOT=Path("O:/")
PARENT=ROOT/"BKL046-M8-MUSE-Risposta-Righe-20261208"
DRIVER="456b4657b8ef725f29f2699bb591bc4389e68402218d6d930a470360547307f5"
PARENT_REPORT="33ddfe64d1019af1d83ae5ec7ee108e45b86fb0a2d2e11a670e041dd8e7d8ee4"
NB_SEGMENTS="BKL046-M20-NB659-Segmento-C-20261207/segmenti.json"
VPHAS_PRODUCTS="BKL046-M8-Pesi-Pixel-20261207/ingressi.json"
LABELS=("continuum","halpha","tripletB","tripletBblue","tripletBred")


def need(condition,reason):
    if not condition:
        raise ValueError(reason)


def pinned(path,digest):
    raw=Path(path).read_bytes()
    need(hashlib.sha256(raw).hexdigest()==digest,"PIN:"+path.name)
    return raw


def rank(np, values):
    _,index,counts=np.unique(values,return_inverse=True,return_counts=True)
    return (np.cumsum(counts)-(counts+1)/2)[index]


def main(cubes_dir,vphas_dir,output):
    prior=json.loads(pinned(PARENT/"riscontro.json",PARENT_REPORT))
    text=pinned(PARENT/"misura.py",DRIVER).decode("utf-8-sig")
    hook="            nominal=outcome[4]"
    need(text.count(hook)==1,"SPECTRAL_INTERFACE")
    text=text.replace(hook,hook+"\n            capture(identity,index,j,i,good,sky,wavelength,resid,continuum,windows,step)")
    context=dict(__name__="m8_muse_vphas")
    exec(compile(text,str(PARENT/"misura.py"),"exec"),context)
    np=context["np"]
    fits=context["fits"]
    wcs=context["WCS"]
    red,scenarios=context["response_grid"]()
    detectors=context["exposure_layout"](vphas_dir)
    products=json.loads(context["pinned"](ROOT/VPHAS_PRODUCTS,context["PINS"][VPHAS_PRODUCTS]))
    conf=vphas_dir/"ha-conf.fz"
    item=products["ha-conf.fz"]
    with conf.open("rb") as stream:
        need(conf.stat().st_size==item["bytes"] and hashlib.file_digest(stream,"sha256").hexdigest()==item["sha256"],
             "VPHAS_WEIGHT_BYTES")
    xcurve,ycurve=np.asarray(json.loads(context["pinned"](ROOT/NB_SEGMENTS,context["PINS"][NB_SEGMENTS]))
                              ["curves"]["B"]["points"],dtype=float).T
    models=(0.,0.,-6.5,10.7)
    measures={}
    n=20
    saved={}

    def capture(identity,index,j,i,good,sky,wavelength,residual,cont,windows,step):
        need(identity not in measures or index not in measures[identity],"BIN_REPEAT")
        gy,gx=np.mgrid[j:j+n,i:i+n]
        position=sky.pixel_to_world(gx[good],gy[good])
        u,v=vphas_projection.world_to_pixel(position)
        if not (np.isfinite(u).all() and np.isfinite(v).all()):
            return
        iu,iv=np.floor(u).astype(int),np.floor(v).astype(int)
        selected=(iu>=0)&(iv>=0)&(iu+1<image.shape[1])&(iv+1<image.shape[0])
        value=np.zeros(len(u),dtype=float)
        indices=np.flatnonzero(selected)
        for dx,dy in ((0,0),(0,1),(1,0),(1,1)):
            xx,yy=iu[indices]+dx,iv[indices]+dy
            weight_x=(u[indices]-iu[indices]) if dx else (1-u[indices]+iu[indices])
            weight_y=(v[indices]-iv[indices]) if dy else (1-v[indices]+iv[indices])
            points=image[yy,xx]
            selected[indices]&=(quality[yy,xx]>=90)&np.isfinite(points)
            value[indices]+=points*weight_x*weight_y
        # The same MUSE spaxels must enter both aperture measurements.
        if not selected.all():
            return
        ha=windows[1]
        triple=windows.any(axis=0)
        line=[]
        for k,shift in enumerate(models):
            sample=ha if k==0 else triple
            wl=wavelength[sample]
            weight=np.interp(wl,xcurve+shift,ycurve,left=0,right=0)*wl/6562.8
            line.append(float(step*(residual[sample]@weight)))
        c0=float(np.interp(6562.8,wavelength,cont))
        center=sky.pixel_to_world(i+(n-1)/2,j+(n-1)/2).icrs
        record=dict(row=j,column=i,spaxels=int(good.sum()),ra=float(center.ra.deg),
                    dec=float(center.dec.deg),nb659Adu=float(np.mean(value)),predictors=[c0,*line])
        measures.setdefault(identity,{})[index]=record

    context["capture"]=capture
    with fits.open(vphas_dir/"ha-sci.fz") as sc, fits.open(conf) as cf:
        image=sc[23].data
        quality=cf[sc[23].name].data
        vphas_projection=wcs(sc[23].header).celestial
        need(sc[23].name=="ESO_CCD_#79" and image.shape==quality.shape,"M8_SEGMENT_B")
        for i,entry in enumerate(context["CUBES"],1):
            cube=context["measure"](cubes_dir/f"MUSE-{i}-6500-6650.fits",entry,detectors,red,scenarios)
            need(cube==prior["cubes"][i-1],"SPECTRAL_BASELINE_REPLAY")
            use=measures.get(cube["cube"],{})
            saved[cube["cube"]]=[use[k] for k in sorted(use)]
            need(len(use)>=30,"POINTING_SUPPORT")
    names=tuple(saved)
    rows=[row for cube in names for row in saved[cube]]
    groups=np.array([i for i,cube in enumerate(names) for _ in saved[cube]])
    target=np.array([r["nb659Adu"] for r in rows])
    features=np.array([r["predictors"] for r in rows])
    sky=np.array([[r["ra"],r["dec"]] for r in rows])
    sky=(sky-[270.9057,-24.3816])*[3600*np.cos(np.deg2rad(-24.3816)),3600]
    dist=np.linalg.norm(sky[:,None,:]-sky[None,:,:],axis=2)
    models=("skyAndContinuum",*LABELS[1:])
    folds={}
    for i,cube in enumerate(names):
        held=groups==i
        distance=np.min(dist[:,held],axis=1)
        usable=(~held)&(distance>=8.)
        need(usable.sum()>=45 and held.sum()>=30,"SPATIALLY_HELD_SUPPORT")
        scaled_sky=(sky-sky[usable].mean(axis=0))/sky[usable].std(axis=0)
        scaled_features=(features-features[usable].mean(axis=0))/features[usable].std(axis=0)
        common=np.column_stack((np.ones(len(rows)),scaled_sky,scaled_features[:,0]))
        scores={}
        for k,model in enumerate(models):
            design=common if k==0 else np.column_stack((common,scaled_features[:,k]))
            coeff,_,dim,_=np.linalg.lstsq(design[usable],target[usable],rcond=None)
            need(dim==design.shape[1],"MODEL_RANK")
            pred=design[held]@coeff
            residual=pred-target[held]
            scores[model]=dict(
                rmsAdu=float(np.sqrt(np.mean(residual**2))),
                madAboutZeroAdu=float(np.median(np.abs(residual))),
                medianSignedErrorAdu=float(np.median(residual)),
                spearman=float(np.corrcoef(rank(np,pred),rank(np,target[held]))[0,1]),
                fittedAduPerLineProxy=float(coeff[-1]/features[usable,k].std()) if k else None)
        folds[cube]=dict(heldBins=int(held.sum()),trainBins=int(usable.sum()),
                         trainRemovedWithin8Arcsec=int(((~held)&(~usable)).sum()),
                         models=scores)
    ratio=np.corrcoef(features[:,2:].T)
    result=dict(schema="BKL046_M8_MUSE_VPHAS_HELD_LINE_RESPONSE_TRANSFER_V1",
                inputDriverSha256=DRIVER,inputReportSha256=PARENT_REPORT,previousSpectraReplayed=True,
                apertureSpaxelsPerSide=20,confidenceMin=90,interpolation="bilinear finite quality on all MUSE-spaxel corners",
                sameSpectralAndPhotometricSupport=True,heldUnit="entire MUSE pointing",
                trainExcludeIfWithinArcsec=8, dataFromSameVphasCCD="#79",
                spectralContinuumUsedAsLocalNuisanceProxy=True, linePredictorLabels=LABELS[1:],
                segmentMeanAndShiftPredictorPearson=ratio.tolist(),
                exactPsfMatchQualified=False,localMeasuredThroughputAccepted=False,
                absoluteDiffuseCalibrationAccepted=False,nativeExecutions=0,scientificClosures=0,
                folds=folds,pairedApertures=saved)
    with output.open("x",encoding="utf-8",newline="\n") as out:
        json.dump(result,out,sort_keys=True,indent=2,allow_nan=False)
        out.write("\n")


if __name__=="__main__":
    main(*(Path(x) for x in sys.argv[1:]))
