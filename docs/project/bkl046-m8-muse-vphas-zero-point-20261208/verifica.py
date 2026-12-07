"""Audit whether the catalog zero point predicts the matched NB659 diffuse counts."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys

ROOT=Path("O:/")
PARENT=ROOT/"BKL046-M8-MUSE-Risposta-Righe-20261208"
PINS={
    "BKL046-M8-MUSE-Risposta-Righe-20261208/misura.py":"456b4657b8ef725f29f2699bb591bc4389e68402218d6d930a470360547307f5",
    "BKL046-M8-MUSE-Risposta-Righe-20261208/riscontro.json":"33ddfe64d1019af1d83ae5ec7ee108e45b86fb0a2d2e11a670e041dd8e7d8ee4",
    "BKL046-M8-MUSE-VPHAS-Raccordo-20261208/riscontro.json":"7a0e37bf234eace65df60305f5b4458109ce35c08be5ee0f900d4416088d5d3c",
    "BKL046-M20-VPHAS-Risposta-Halpha-20261207/vega.fits":"7201cd8566d53d384430c3d5fd2ae8d8122e9a7f765711748b49336f63237672",
    "BKL046-M20-NB659-Segmento-C-20261207/segmenti.json":"893d5e55c3f32eee9e3c496f2adc720ac869db6c3fcdce87a78eec810d82eb65",
}


def need(condition,reason):
    if not condition:
        raise ValueError(reason)


def pinned(name):
    raw=(ROOT/name).read_bytes()
    need(sha256(raw).hexdigest()==PINS[name],"PIN:"+name)
    return raw


def summary(np, values):
    return [float(v) for v in np.percentile(values,[5,50,95])]


def main(cubes_dir,vphas_dir,output):
    prior=json.loads(pinned("BKL046-M8-MUSE-Risposta-Righe-20261208/riscontro.json"))
    paired=json.loads(pinned("BKL046-M8-MUSE-VPHAS-Raccordo-20261208/riscontro.json"))
    source=pinned("BKL046-M8-MUSE-Risposta-Righe-20261208/misura.py").decode("utf-8-sig")
    hook="            nominal=outcome[4]"
    need(source.count(hook)==1,"SPECTRAL_INTERFACE")
    source=source.replace(hook,hook+"\n            capture(identity,j,i,good,sky,wavelength,f,continuum)")
    context=dict(__name__="m8_muse_zero_point")
    exec(compile(source,str(PARENT/"misura.py"),"exec"),context)
    np=context["np"]
    fits=context["fits"]
    wcs=context["WCS"]
    red,scenarios=context["response_grid"]()
    detectors=context["exposure_layout"](vphas_dir)
    curves=json.loads(pinned("BKL046-M20-NB659-Segmento-C-20261207/segmenti.json"))["curves"]
    xcurve,ycurve=np.asarray(curves["B"]["points"],dtype=float).T
    with fits.open(BytesIO(pinned("BKL046-M20-VPHAS-Risposta-Halpha-20261207/vega.fits"))) as f:
        vega=f[1].data
        need(f[1].columns["FLUX"].unit=="FLAM","VEGA_UNIT")
        vx=np.asarray(vega["WAVELENGTH"],dtype=float)
        vy=np.asarray(vega["FLUX"],dtype=float)
    with fits.open(vphas_dir/"ha-sci.fz") as f:
        h=f[23].header
        p=f[0].header
        need(f[23].name=="ESO_CCD_#79" and h["PHOTSYS"]=="Vega" and h["BUNIT"]=="ADU","FRAME_CALIBRATION")
        photzp=float(h["PHOTZP"])
        area_ccd=abs(np.linalg.det(wcs(h).celestial.pixel_scale_matrix))
        time=float(p["EXPTIME"])
        magzpt=float(h["MAGZPT"])
        extinction=float(h["EXTINCT"])
        airmass=float(p["ESO TEL AIRM START"]+p["ESO TEL AIRM END"])/2
        approx=magzpt+2.5*np.log10(time)-extinction*(airmass-1)
        need(abs(approx-photzp)<.002,"ZERO_POINT_COMPATIBILITY")

    observed={}
    for cube,rows in paired["pairedApertures"].items():
        observed[cube]={(r["row"],r["column"]):r for r in rows}
    evaluated={}
    diagnostic={}

    def capture(identity,j,i,good,sky,wavelength,flux,continuum):
        row=observed[identity].get((j,i))
        if row is None:
            return
        need(int(good.sum())==row["spaxels"],"EXACT_MUSE_SUPPORT")
        area_muse=abs(np.linalg.det(sky.pixel_scale_matrix))
        geometry=area_ccd/area_muse
        output=dict(row=j,column=i,ra=row["ra"],dec=row["dec"],observedAdu=row["nb659Adu"],predicted={})
        for shift in (-6.5,0.,10.7):
            curve=xcurve+shift
            grid=np.unique(np.concatenate((curve,np.arange(curve[0],curve[-1],.125),
                                           vx[(vx>curve[0])&(vx<curve[-1])],
                                           wavelength[(wavelength>curve[0])&(wavelength<curve[-1])])))
            response=np.interp(grid,curve,ycurve)*grid
            total=np.trapezoid(response,grid)
            vega_flux=np.trapezoid(response*np.interp(grid,vx,vy),grid)
            need(total>0 and vega_flux>0,"RESPONSE_INTEGRAL")
            middle=(grid>=wavelength[0])&(grid<=wavelength[-1])
            outside=1-np.trapezoid(response[middle],grid[middle])/total
            c0=float(np.interp(6562.8,wavelength,continuum))
            slope=float((continuum[-1]-continuum[0])/(wavelength[-1]-wavelength[0]))
            model=np.interp(grid,wavelength,flux)
            predictions={}
            scale=1e-20*geometry*10**(.4*photzp)/vega_flux
            for kind in ("truncated","constant","affine"):
                ext={"constant":c0,"affine":c0+slope*(grid-6562.8)}
                # Integrate the measured interval separately to avoid endpoint trapezoids in the tails.
                integral=np.trapezoid(response[middle]*model[middle],grid[middle])
                if kind!="truncated":
                    plane=np.broadcast_to(ext[kind],grid.shape)
                    before=grid<=wavelength[0]
                    after=grid>=wavelength[-1]
                    integral+=np.trapezoid(response[before]*plane[before],grid[before])
                    integral+=np.trapezoid(response[after]*plane[after],grid[after])
                predictions[kind]=float(integral*scale)
            output["predicted"][str(shift)]=predictions
            diagnostic.setdefault(identity,{})[str(shift)]=dict(weightOutsideMuse=outside,vegaPhotonIntegral=vega_flux,
                                                                  ccdToMusePixelAreaRatio=geometry)
        evaluated.setdefault(identity,[]).append(output)

    context["capture"]=capture
    for i,entry in enumerate(context["CUBES"],1):
        cube=context["measure"](cubes_dir/f"MUSE-{i}-6500-6650.fits",entry,detectors,red,scenarios)
        need(cube==prior["cubes"][i-1],"SPECTRAL_BASELINE_REPLAY")
    names=tuple(evaluated)
    need(all(len(evaluated[name])==len(observed[name]) for name in names),"PHOTOMETRIC_SUPPORT")
    rows=[row for cube in names for row in evaluated[cube]]
    groups=np.array([i for i,cube in enumerate(names) for _ in evaluated[cube]])
    target=np.array([r["observedAdu"] for r in rows])
    pred=np.array([r["predicted"]["0.0"]["affine"] for r in rows])
    locations=np.array([[r["ra"],r["dec"]] for r in rows])
    locations=(locations-[270.9057,-24.3816])*[3600*np.cos(np.deg2rad(-24.3816)),3600]
    dist=np.linalg.norm(locations[:,None,:]-locations[None,:,:],axis=2)
    comparisons={}
    for i,name in enumerate(names):
        held=groups==i
        train=(~held)&(np.min(dist[:,held],axis=1)>=8.)
        design=np.column_stack((np.ones(len(rows)),(locations-locations[train].mean(axis=0))/locations[train].std(axis=0)))
        results={}
        for shift in (-6.5,0.,10.7):
            for tail in ("truncated","constant","affine"):
                signal=np.array([r["predicted"][str(shift)][tail] for r in rows])
                for assumed_mag in (0.,.03):
                    x=signal*10**(-.4*assumed_mag)
                    theory_c=np.linalg.lstsq(design[train],target[train]-x[train],rcond=None)[0]
                    free=np.column_stack((design,x))
                    fit=np.linalg.lstsq(free[train],target[train],rcond=None)[0]
                    delta=design[held]@theory_c+x[held]-target[held]
                    free_delta=free[held]@fit-target[held]
                    results[f"{shift}/{tail}/{assumed_mag}"]=dict(
                        rmsFixedAdu=float(np.sqrt(np.mean(delta**2))),
                        rmsFreeAdu=float(np.sqrt(np.mean(free_delta**2))),
                        medianResidualFixedAdu=float(np.median(delta)), empiricalScale=float(fit[-1]))
        local_dist=dist[np.ix_(held,held)]
        index_a,index_b=np.where(np.triu((local_dist>=7.5)&(local_dist<=12.5),k=1))
        expected=pred[held][index_a]-pred[held][index_b]
        actual=target[held][index_a]-target[held][index_b]
        selector=np.abs(expected)>=np.percentile(np.abs(expected),75)
        need(selector.sum()>=30,"LOCAL_PAIRS")
        contrasts=actual[selector]/expected[selector]
        comparisons[name]=dict(heldBins=int(held.sum()),otherPointingTrainingBins=int(train.sum()),
            modeledCountRangeAdu=summary(np,pred[held]),observedCountRangeAdu=summary(np,target[held]),
            localContrastPairs=int(selector.sum()),localContrastScaleP05P50P95=summary(np,contrasts),
            localContrastSameSign=float(np.mean(contrasts>0)),models=results)
    report=dict(schema="BKL046_M8_MUSE_VPHAS_ZERO_POINT_AUDIT_V1",pins=PINS,
                photometryHeader=dict(photzp=photzp,magzpt=magzpt,extinction=extinction,
                   airmass=airmass, exposureSeconds=time,approxPointSourceZp=approx),
                bandWeighting="photon, segment laboratory curve", weights=diagnostic,
                heldComparisons=comparisons, apertureRows=evaluated,
                scope="diffuse calibration consistency diagnostic with point-source zero point",
                vegaMagnitudeScenarios=[0.,.03], exactPsfMatchQualified=False,
                localMeasuredThroughputAccepted=False,absoluteDiffuseCalibrationAccepted=False,
                statisticalConfidenceAssessed=False, scientificClosures=0,nativeExecutions=0)
    with output.open("x",encoding="utf-8",newline="\n") as out:
        json.dump(report,out,sort_keys=True,indent=2,allow_nan=False)
        out.write("\n")


if __name__=="__main__":
    main(*(Path(x) for x in sys.argv[1:]))
