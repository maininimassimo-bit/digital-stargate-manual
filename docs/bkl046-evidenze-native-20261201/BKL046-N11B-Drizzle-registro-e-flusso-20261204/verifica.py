from hashlib import sha256
import json
from pathlib import Path
import sys

HERE=Path(__file__).parent
ROOT=HERE.parent
N11B=ROOT/"BKL046-N11B-ACS-drizzle-flusso-apertura-fissa-20261204"
ORION=ROOT/"BKL046-Orion-Drizzle-registro-e-flusso-20261204"
LOADER_PIN="e9f2a4b06da78db8f15bd2b676c86d439b4b895fb060353d9f2f52044b72ec9b"
REFERENCE_PIN="e6c2b9b29051dcac85f1977bba434b5d58a8ec6560c8756ce74cc857d826b45e"
ORION_PIN="b175eb1d9121d939cf18c2912f76233a8730cd111590c4f34d36e44b6c2832f1"
RUNTIME=Path("O:/BKL046-ACS-WFC-runtime-7.2.0")
ENGINE=Path("O:/BKL046-Orion-Drizzle-runtime-registrazione-2.2.0")
CONFIG=[(r,p,s,f) for r,p in ((.1,1.),(.25,.7)) for s in (.05,.025) for f in (0.,.5)]


def need(ok,message):
    if not ok:
        raise ValueError(message)


def encode(row):
    return (json.dumps(row,indent=2,sort_keys=True,allow_nan=False)+"\n").encode()


def pinned(path,wanted):
    raw=path.read_bytes()
    need(sha256(raw).hexdigest()==wanted,"PIN:"+path.name)
    return raw


def once(text,old,new):
    need(text.count(old)==1,"LOADER_ANCHOR")
    return text.replace(old,new,1)


def stable(path,raw):
    if path.exists():
        need(raw==path.read_bytes(),"PLAN_DIFFERS")
    else:
        with path.open("xb") as file:
            file.write(raw)
    return sha256(raw).hexdigest()


def main():
    report=Path(sys.argv[1])
    baseline=json.loads(pinned(N11B/"riscontro.json",REFERENCE_PIN))
    orion=json.loads(pinned(ORION/"riscontro.json",ORION_PIN))
    challenge=max((r for r in orion["rows"] if r["complete"]),key=lambda r:abs(r["gridPhaseInteractionPp"]))
    need(challenge["root"]=="j8oc01sxq" and challenge["anchor"]==[2,3580,585],"ORION_DISCRIMINANT")
    rule={"inputReportSha256":REFERENCE_PIN,"loaderSha256":LOADER_PIN,"orionReportSha256":ORION_PIN,
          "orionOffsetArcsec":challenge["offsetArcsec"],"configurations":CONFIG,"subdivisions":[48,96],
          "detectorSource":baseline["detectorSource"],
          "comparison":"move physical aperture on fixed grid vs translate pixmap before reconstruction",
          "centres":["offset from Gaia to measured centroid","same nominal angular shift as Orion stress case"],
          "usesJacobianAreaOnDetector":True,"backgroundFixed":True,"completeSupportRequired":True}
    plan=stable(HERE/"protocollo.json",encode(rule))
    program=pinned(N11B/"verifica.py",LOADER_PIN).decode()
    program=once(program,"    radii=(.10,.25,.35)\n","    radii=(.10,.25)\n")
    program=once(program,"    subdivisions=(24,48)\n","    subdivisions=(48,96)\n")
    prefix,separator,_=program.partition("    rows=[]\n    for name,frame in sorted(stamp.items()):")
    need(separator,"MEASUREMENT_BOUNDARY")
    program=prefix+"    return np,stamp,geometry,integrate,coadd,output_x,output_y,nominal_area\n"
    scope={"__file__":str(N11B/"verifica.py"),"__name__":"fixed_n11b_loader"}
    exec(compile(program,str(N11B/"verifica.py"),"exec"),scope)
    saved=sys.argv
    try:
        sys.argv=[saved[0],str(HERE),str(RUNTIME),str(ENGINE),str(ROOT)]
        np,stamps,geometry,integrate,coadd,output_x,output_y,nominal_area=scope["main"]()
    finally:
        sys.argv=saved
    maps={(s,f):np.stack([(output_x-f)*s,(output_y-f)*s],axis=-1) for _,_,s,f in CONFIG}
    aperture=lambda xy,s: geometry(xy,np.broadcast_to([s,0],xy.shape),np.broadcast_to([0,s],xy.shape))
    normal={(s,f):aperture(xy,s) for (s,f),xy in maps.items()}
    old={(r["file"],r["radius"],r["pixfrac"],r["scale"],r["phase"]):r for r in baseline["rows"]}
    observed=[]
    for name,frame in sorted(stamps.items()):
        valid=frame["weights"]>0
        points=frame["sky"]
        dx,dy=np.gradient(points,axis=1),np.gradient(points,axis=0)
        input_area=np.abs(dx[...,0]*dy[...,1]-dx[...,1]*dy[...,0])
        x,y=np.moveaxis(points,-1,0)
        dist=np.hypot(x,y)
        annulus=valid&(dist>=.45)&(dist<=.65)
        basis=np.stack([np.ones_like(x),x,y],axis=-1)
        bg,_,rank,_=np.linalg.lstsq(basis[annulus],frame["science"][annulus],rcond=None)
        need(rank==3 and annulus.sum()>=30,"DETECTOR_BACKGROUND")
        net=np.where(valid,frame["science"]-basis@bg,0).astype("float32")
        rate=net.astype("float64")/frame["exposure"]
        input_geom=geometry(points,dx,dy)
        shifts={"measuredCentroid":frame["center"],"orionMatchedShift":np.array(challenge["offsetArcsec"])}
        for r,p,s,f in CONFIG:
            def raster(shift):
                return coadd([dict(frame,science=net,sky=points-shift)],s,p,"gaia",f)
            image,weights=raster(np.zeros(2))
            out_area=np.full(image.shape,s*s)
            measure=lambda im,w,geom:integrate(im,(w>0)&np.isfinite(im),out_area,geom)
            dr0={n:measure(image,weights,normal[s,f][r,n]) for n in (48,96)}
            det0={n:integrate(rate,valid,input_area,input_geom[r,n]) for n in (48,96)}
            original=old[name,r,p,s,f]
            np.testing.assert_allclose(dr0[48],original["reconstructionAreaNormalizedRate"][1],rtol=0,atol=2e-8)
            np.testing.assert_allclose(det0[48],original["detectorAreaNormalizedRate"][1],rtol=0,atol=2e-8)
            for variant,shift in shifts.items():
                det=integrate(rate,valid,input_area,geometry(points-shift,dx,dy)[r,96])
                same=aperture(maps[s,f]-shift,s)
                translated,mapped=raster(shift)
                fixed={n:measure(image,weights,same[r,n]) for n in (48,96)}
                new={n:measure(translated,mapped,normal[s,f][r,n]) for n in (48,96)}
                complete=all(z is not None for z in (*fixed.values(),*new.values(),det,det0[96],*dr0.values()))
                denominator=det0[96]
                observed.append(dict(file=name,band=frame["meta"]["band"],radius=r,pixfrac=p,scale=s,
                    phase=f,variant=variant,complete=complete,offsetArcsec=shift.tolist(),
                    detectorChangePp=100*(det-denominator)/denominator if det is not None else None,
                    fixedGridChangePp=100*(fixed[96]-dr0[96])/denominator if complete else None,
                    translationGridChangePp=100*(new[96]-dr0[96])/denominator if complete else None,
                    gridPhaseInteractionPp=100*(new[96]-fixed[96])/denominator if complete else None,
                    quadratureCheckPp=100*max(abs((fixed[48]-dr0[48])-(fixed[96]-dr0[96])),
                          abs((new[48]-dr0[48])-(new[96]-dr0[96])))/denominator if complete else None,
                    support=dict(detector=det is not None,fixedGrid48=fixed[48] is not None,
                                 fixedGrid96=fixed[96] is not None,translated48=new[48] is not None,
                                 translated96=new[96] is not None)))
    need(len(observed)==128,"OBSERVED_COUNT")
    raw=encode({"schema":"BKL046_N11B_DRIZZLE_REGISTRATION_PHOTOMETRY_V1","planSha256":plan,
                "sourceCount":1,"exposureCount":len(stamps),"rows":observed,
                "nativeExecutions":0,"scientificClosures":0})
    print(stable(report,raw))


if __name__=="__main__":
    main()