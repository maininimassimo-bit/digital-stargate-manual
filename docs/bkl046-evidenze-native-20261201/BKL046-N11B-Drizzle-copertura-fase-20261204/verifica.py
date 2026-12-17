from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys

HERE=Path(__file__).parent
ROOT=HERE.parent
OLD=ROOT/"BKL046-N11B-ACS-drizzle-flusso-apertura-fissa-20261204"
UNC=ROOT/"BKL046-N11B-Drizzle-incertezza-centro-20261204"
UNC_CODE="277def6a5cfe04b98e6bc843a8ec899fd1f23c3f6ee8907fe5a17e237ec71514"
UNC_REPORT="6919a32e43194b4b60f162c397daabc3560bd4df5351f78c1b1f434d02d7441d"
PIXFRACS=(.7,1.)
BORDERS=(0.,.05,.25,.5,1.000001)


def primitive(x,y,r,np):
    a=np.minimum(abs(x),r)
    b=np.minimum(abs(y),r)
    z=np.minimum(a,np.sqrt(np.maximum(0,r*r-b*b)))
    def integral(t):
        return .5*(t*np.sqrt(np.maximum(0,r*r-t*t))+r*r*np.arcsin(t/r))
    return np.sign(x)*np.sign(y)*(z*b+integral(a)-integral(z))


def area(origin,end,r,np):
    x,y=np.moveaxis(origin,-1,0)
    X,Y=np.moveaxis(end,-1,0)
    ok=(X>x)&(Y>y)
    result=primitive(X,Y,r,np)-primitive(x,Y,r,np)-primitive(X,y,r,np)+primitive(x,y,r,np)
    return np.where(ok & (result>1e-14),result,0.)


def decompose(a,aw,b,bw,xy,offset,detector,scale,radius,np):
    half=scale/2
    ag=(xy-offset).reshape(-1,2)
    bg=xy.reshape(-1,2)
    aq=area(ag-half,ag+half,radius,np)>0
    bq=area(bg-half,bg+half,radius,np)>0
    ai,bi=np.flatnonzero(aq),np.flatnonzero(bq)
    ap,bp=ag[ai],bg[bi]
    origin=np.maximum(ap[:,None,:],bp[None,:,:])-half
    end=np.minimum(ap[:,None,:],bp[None,:,:])+half
    outer=area(origin,end,radius,np)
    inner=area(origin,end,.10,np)
    np.testing.assert_allclose(outer.sum(),np.pi*radius**2,rtol=0,atol=2e-12)
    np.testing.assert_allclose(inner.sum(),np.pi*.10**2,rtol=0,atol=2e-12)
    np.testing.assert_allclose(outer.sum(axis=1),area(ap-half,ap+half,radius,np),rtol=0,atol=1e-13)
    np.testing.assert_allclose(outer.sum(axis=0),area(bp-half,bp+half,radius,np),rtol=0,atol=1e-13)
    av,bv=a.ravel()[ai],b.ravel()[bi]
    xw,yw=aw.ravel()[ai],bw.ravel()[bi]
    needed=outer>0
    if not (np.all(np.isfinite(av)&(xw>0)) and np.all(np.isfinite(bv)&(yw>0))):
        raise ValueError("PHYSICAL_APERTURE_SUPPORT")
    relative=np.minimum(xw[:,None]/xw.max(),yw[None,:]/yw.max())
    delta=(bv[None,:].astype(float)-av[:,None].astype(float))*100/detector
    contrib=delta*outer
    total=contrib.sum()
    cal_a=float(av@outer.sum(axis=1))
    cal_b=float(bv@outer.sum(axis=0))
    np.testing.assert_allclose(total,100*(cal_b-cal_a)/detector,rtol=0,atol=1e-10)
    bins=[]
    for lo,hi in zip(BORDERS[:-1],BORDERS[1:],strict=True):
        select=needed&(relative>=lo)&(relative<hi)
        bins.append(dict(relativeWeight=[lo,hi],tiles=int(select.sum()),
                         apertureAreaFraction=float(outer[select].sum()/outer.sum()),
                         signedPp=float(contrib[select].sum()),absolutePp=float(abs(contrib[select]).sum())))
    np.testing.assert_allclose(sum(r["signedPp"] for r in bins),total,rtol=0,atol=1e-10)
    shell=outer-inner
    np.testing.assert_allclose((delta*inner).sum()+(delta*shell).sum(),total,rtol=0,atol=1e-10)
    contribution=abs(contrib[needed])
    n10=max(1,int(np.ceil(.1*len(contribution))))
    top=np.sort(contribution)[-n10:].sum()
    return dict(totalDifferencePp=float(total),absoluteDifferencePp=float(contribution.sum()),
                coreSignedPp=float((delta*inner).sum()),shellSignedPp=float((delta*shell).sum()),
                topDecileAbsoluteContributionFraction=float(top/contribution.sum()) if contribution.sum()>0 else 0.,
                tiles=int(needed.sum()),relativeWeightBins=bins)


def main():
    report=Path(sys.argv[1])
    raw=(UNC/"verifica.py").read_bytes()
    if sha256(raw).hexdigest()!=UNC_CODE:
        raise ValueError("LOADER_PIN")
    previous=runpy.run_path(str(UNC/"verifica.py"))
    read=previous["pinned"]
    reference=json.loads(read(UNC/"riscontro.json",UNC_REPORT))
    files,phases,scale,radius=(previous[k] for k in ("FILES","PHASES","SCALE","RADIUS"))
    protocol={"uncertaintyReferenceSha256":UNC_REPORT,"loaderSha256":previous["LOADER"],
              "files":files,"phases":phases,"scalesArcsec":[scale],"pixfrac":PIXFRACS,
              "radiusArcsec":radius,"coreRadiusArcsec":.1,"relativeWeightBinEdges":BORDERS,
              "normalization":"lower of the two weights relative to their own aperture maximum",
              "noThresholdRejection":True,"commonPhysicalGridIntersection":True}
    plan=previous["stable"](HERE/"protocollo.json",previous["encode"](protocol))
    old=read(OLD/"verifica.py",previous["LOADER"]).decode()
    once=previous["once"]
    old=once(old,"    for row in cases:\n","    for row in cases:\n        if row['file'] not in FILES:\n            continue\n")
    old=once(old,"    radii=(.10,.25,.35)\n","    radii=(.25,)\n")
    old=once(old,"    subdivisions=(24,48)\n","    subdivisions=(96,)\n")
    pre,sep,_=old.partition("    rows=[]\n    for name,frame in sorted(stamp.items()):")
    previous["need"](sep,"MEASUREMENT_BOUNDARY")
    scope={"__name__":"fixed_source","__file__":str(OLD/"verifica.py"),"FILES":files}
    exec(compile(pre+"    return np,stamp,geometry,integrate,coadd,output_x,output_y,nominal_area\n",
                 str(OLD/"verifica.py"),"exec"),scope)
    saved=sys.argv
    try:
        sys.argv=[saved[0],str(HERE),str(previous["RUNTIME"]),str(previous["ENGINE"]),str(ROOT)]
        np,stamps,geometry,integrate,coadd,ox,oy,nominal=scope["main"]()
    finally:
        sys.argv=saved
    results=[]
    for name,frame in sorted(stamps.items()):
        valid=frame["weights"]>0
        points=frame["sky"]
        x,y=np.moveaxis(points,-1,0)
        annulus=valid&(np.hypot(x,y)>=.45)&(np.hypot(x,y)<=.65)
        basis=np.stack([np.ones_like(x),x,y],axis=-1)
        bg,_,rank,_=np.linalg.lstsq(basis[annulus],frame["science"][annulus],rcond=None)
        previous["need"](rank==3,"BACKGROUND_RANK")
        signal=np.where(valid,frame["science"]-basis@bg,0).astype("float32")
        dx,dy=np.gradient(points,axis=1),np.gradient(points,axis=0)
        det_area=np.abs(dx[...,0]*dy[...,1]-dx[...,1]*dy[...,0])
        det=integrate(signal.astype("float64")/frame["exposure"],valid,det_area,geometry(points,dx,dy)[radius,96])
        previous["need"](det is not None and det>0,"REFERENCE_APERTURE")
        for p in PIXFRACS:
            for phase in phases:
                xy=np.stack([(ox-phase)*scale,(oy-phase)*scale],axis=-1)
                def reconstruct(offset):
                    return coadd([dict(frame,science=signal,sky=points-offset)],scale,p,"gaia",phase)
                a,aw=reconstruct(np.zeros(2))
                b,bw=reconstruct(frame["center"])
                values=decompose(a,aw,b,bw,xy,frame["center"],det*nominal,scale,radius,np)
                if p==.7:
                    existing=reference["byFile"][name]["results"][str(phase)]["baseline"]["phaseInteractionPp"]
                    np.testing.assert_allclose(values["totalDifferencePp"],existing,rtol=0,atol=2e-10)
                results.append(dict(file=name,pixfrac=p,phase=phase,**values))
    data=dict(schema="BKL046_N11B_DRIZZLE_PHASE_COVERAGE_DIAGNOSTIC_V1",planSha256=plan,
              rows=results,scienceClosures=0,nativeExecutions=0)
    print(previous["stable"](report,previous["encode"](data)))


if __name__=="__main__":
    main()