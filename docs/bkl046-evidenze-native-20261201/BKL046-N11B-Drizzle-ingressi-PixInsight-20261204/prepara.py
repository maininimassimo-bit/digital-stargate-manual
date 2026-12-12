from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys
import xml.etree.ElementTree as ET
import zipfile

HERE=Path(__file__).parent
ROOT=HERE.parent
OLD=ROOT/"BKL046-N11B-ACS-drizzle-flusso-apertura-fissa-20261204"
WHT=ROOT/"BKL046-N11B-Drizzle-copertura-fase-20261204"
UNC=ROOT/"BKL046-N11B-Drizzle-incertezza-centro-20261204"
BRIDGE=ROOT/"BKL046-Orion-Drizzle-riferimento-nativo-20261204"
XDRZ=ROOT/"BKL046-Orion-XDRZ-DQ-monocromatico-20261204"
PIX=Path("C:/Program Files/PixInsight")
PINS={"bridge":"5208a92d5a4603ccc259b816850e73da4a243c35ee84989be2630378d6d9f95c",
      "xdrz":"53a47f6b8807b0b2bcd0db5e2ae9a948fd18aeb62d770f84988f06c91f9dc316",
      "phase":"1887e58954ff4242422c283bfab6af3db3966917626afaacb5db35da8a5e7460",
      "uncertainty":"277def6a5cfe04b98e6bc843a8ec899fd1f23c3f6ee8907fe5a17e237ec71514",
      "stateOfArtWitness":"262afd3ea4c13defd92e7a32eebc31960a2a466606a9077fa3282b39c6625d80",
      "pixInsightExecutable":"76d2339130b58be3d112b66cafc578d9f859d80c96842b2ba2dfbbdcdc8b2943"}


def need(ok,message):
    if not ok:
        raise ValueError(message)


def digest(raw):
    return sha256(raw).hexdigest()


def read(path,pin):
    raw=path.read_bytes()
    need(digest(raw)==pin,"PIN:"+path.name)
    return raw


def verified_module(path,pin):
    read(path,pin)
    return runpy.run_path(str(path))


def main():
    report=Path(sys.argv[1])
    bridge=verified_module(BRIDGE/"verifica.py",PINS["bridge"])
    codec=verified_module(XDRZ/"verifica.py",PINS["xdrz"])
    prev=verified_module(UNC/"verifica.py",PINS["uncertainty"])
    reference=json.loads(read(WHT/"riscontro.json",PINS["phase"]))
    need(len(reference["rows"])==8,"REFERENCE_CASES")
    official=read(PIX/"src/pcl/DrizzleData.cpp",codec["PCL_CPP"])
    header=read(PIX/"include/pcl/DrizzleData.h",codec["PCL_HEADER"])
    need(b"ParseRejectionMap(" in official and b").FromBase64()" in official and b"& 0x3F" in header,
         "XDRZ_SDK_CONTRACT")
    read(PIX/"bin/PixInsight.exe",PINS["pixInsightExecutable"])
    read(XDRZ/"xdrz-maschera.zip",PINS["stateOfArtWitness"])
    files,phases,scale,radius=(prev[k] for k in ("FILES","PHASES","SCALE","RADIUS"))
    old=read(OLD/"verifica.py",prev["LOADER"]).decode()
    once=prev["once"]
    old=once(old,"    for row in cases:\n","    for row in cases:\n        if row['file'] not in FILES:\n            continue\n")
    old=once(old,"    radii=(.10,.25,.35)\n","    radii=(.25,)\n")
    old=once(old,"    subdivisions=(24,48)\n","    subdivisions=(96,)\n")
    pre,sep,_=old.partition("    rows=[]\n    for name,frame in sorted(stamp.items()):")
    need(sep,"MEASUREMENT_BOUNDARY")
    scope={"__name__":"fixed_source","__file__":str(OLD/"verifica.py"),"FILES":files}
    exec(compile(pre+"    return np,stamp,geometry,integrate,coadd,output_x,output_y,nominal_area\n",
                 str(OLD/"verifica.py"),"exec"),scope)
    saved=sys.argv
    try:
        sys.argv=[saved[0],str(HERE),str(prev["RUNTIME"]),str(prev["ENGINE"]),str(ROOT)]
        np,stamps,geometry,integrate,coadd,ox,oy,nominal=scope["main"]()
    finally:
        sys.argv=saved
    package={}
    cases=[]
    matrices=[]
    masked_count=0
    for name,frame in sorted(stamps.items()):
        root=name.removesuffix("_flc.fits")
        valid=frame["weights"]>0
        points=frame["sky"]
        x,y=np.moveaxis(points,-1,0)
        annulus=valid&(np.hypot(x,y)>=.45)&(np.hypot(x,y)<=.65)
        basis=np.stack([np.ones_like(x),x,y],axis=-1)
        bg,_,rank,_=np.linalg.lstsq(basis[annulus],frame["science"][annulus],rcond=None)
        need(rank==3,"BACKGROUND_RANK")
        signal=np.where(valid,frame["science"]-basis@bg,0).astype("float32")
        rate=signal.astype("float64")/frame["exposure"]
        unit=float(np.max(np.abs(rate))/.375)
        need(unit>0 and np.isfinite(unit),"XISF_RATE_SCALE")
        encoded=(.5+rate/unit).astype("float32")
        probe=np.where(valid,encoded,.875).astype("float32")
        quiet=bridge["xsf"](encoded,np)
        injected=bridge["xsf"](probe,np)
        np.testing.assert_array_equal(codec["decode_xisf"](quiet,np),encoded)
        np.testing.assert_array_equal(codec["decode_xisf"](injected,np),probe)
        package[f"{root}/quiet.xisf"]=quiet
        package[f"{root}/dq-probe.xisf"]=injected
        mask=np.where(valid,0,codec["REJECT"]).astype("uint8")
        masked_count+=int((~valid).sum())
        affine,matrix,fit_error=bridge["affine_fit"](points,np)
        dx,dy=np.gradient(points,axis=1),np.gradient(points,axis=0)
        det_area=np.abs(dx[...,0]*dy[...,1]-dx[...,1]*dy[...,0])
        denominator=integrate(rate,valid,det_area,geometry(points,dx,dy)[radius,96])
        need(denominator and denominator>0,"DETECTOR_NORMALIZATION")
        for f in phases:
            grid=np.stack([(ox-f)*scale,(oy-f)*scale],axis=-1)
            fixed_area=prev["circle_weights"](np,grid,frame["center"])
            shifted_area=prev["circle_weights"](np,grid,np.zeros(2))
            shifts={"reference":np.zeros(2),"registered":frame["center"]}
            names={}
            for mode,offset in shifts.items():
                direct=matrix.copy()
                direct[:2,2]+=(np.array([f,f])*scale-offset)/.05
                inverse=np.linalg.inv(direct)
                np.testing.assert_allclose(direct@inverse,np.eye(3),atol=1e-12)
                names[mode]={}
                for label in ("quiet","dq-probe"):
                    path=f"{root}/{mode}-{int(f*10)}-{label}.xdrz"
                    raw=codec["xml"](label+".xisf",inverse,mask)
                    np.testing.assert_array_equal(codec["decode_mask"](raw,np),mask)
                    parsed=ET.fromstring(raw)
                    encoded_matrix=np.array(parsed.find(codec["tag"]("AlignmentMatrix")).text.split(","),dtype=float)
                    np.testing.assert_array_equal(encoded_matrix.reshape(3,3),inverse)
                    names[mode][label]=path
                    package[path]=raw
                matrices.append(dict(source=root,phase=f,mode=mode,sourceToReference=direct.tolist(),
                                     candidateSerializedReferenceToSource=inverse.tolist()))
            for p in (.7,1.):
                def reconstructed(samples,which,offset,weight):
                    return coadd([dict(science=samples,weights=weight.astype("float32"),
                                       sky=which-offset,exposure=1.)],scale,p,"gaia",f)
                def measure(image,wht,area):
                    use=area>0
                    need(np.all(np.isfinite(image[use])&(wht[use]>0)),"PHYSICAL_APERTURE_SUPPORT")
                    return float(np.sum(image[use]*area[use])/nominal)
                def contrast(samples,grid_centres,weight,pedestal=0.,units=1.):
                    left,lw=reconstructed(samples,grid_centres,shifts["reference"],weight)
                    right,rw=reconstructed(samples,grid_centres,shifts["registered"],weight)
                    fixed=measure((left.astype(float)-pedestal)*units,lw,fixed_area)
                    shifted=measure((right.astype(float)-pedestal)*units,rw,shifted_area)
                    return 100*(shifted-fixed)/denominator
                r=next(r for r in reference["rows"] if r["file"]==name and r["pixfrac"]==p and r["phase"]==f)
                exact=contrast(rate,points,valid)
                np.testing.assert_allclose(exact,r["totalDifferencePp"],rtol=0,atol=3e-6)
                approx=contrast(rate,affine,valid)
                enc=contrast(encoded,affine,valid,.5,unit)
                control=contrast(probe,affine,valid,.5,unit)
                np.testing.assert_allclose(control,enc,rtol=0,atol=4e-9)
                need(abs(approx-exact)<=.1 and abs(enc-approx)<=.003,"BRIDGE_TOLERANCE")
                cases.append(dict(source=root,phase=f,scaleArcsec=scale,relativeScale=2,pixfrac=p,
                                  radiusArcsec=radius,sidecars=names,comparisonApertureReferenceCenter=[16,16],
                                  fixedGridApertureOffsetArcsec=frame["center"].tolist(),
                                  detectorRateAreaNormalized=denominator,ratePerXisfUnit=unit,pedestal=.5,
                                  exposureSeconds=float(frame["exposure"]),maskedInputPixels=int((~valid).sum()),
                                  exactWcsDifferencePp=exact,affineDifferencePp=approx,
                                  encodedDifferencePp=enc,dqProbeDifferencePp=control,affineMaxArcsec=fit_error))
    need(len(cases)==8 and len(matrices)==8 and masked_count>0,"NATIVE_COMPARISON_SCOPE")
    meta=dict(schema="BKL046_N11B_DRIZZLE_PIXINSIGHT_INPUTS_V1",pins=PINS,
              sdkPins=dict(cpp=codec["PCL_CPP"],header=codec["PCL_HEADER"]),
              cases=cases,matrices=matrices,plannedBuild="1.9.6 build 1719",
              conventions="0-based detector centers; XDRZ orientation and origin require native witness",
              requiresSeparateOrientationAndDqWitness=True,containsExecutableLauncher=False,
              nativeAdmitted=False,nativeExecutions=0,scientificClosures=0)
    package["piano.json"]=prev["encode"](meta)
    package["manifest.json"]=prev["encode"]({p:{"bytes":len(b),"sha256":digest(b)} for p,b in sorted(package.items())})
    archive=HERE/"N11B-Drizzle-ingressi-PixInsight.zip"
    if not archive.exists():
        with zipfile.ZipFile(archive,"x") as z:
            for path,data in sorted(package.items()):
                z.writestr(zipfile.ZipInfo(path,date_time=(2026,12,4,0,0,0)),data)
    with zipfile.ZipFile(archive) as z:
        need(sorted(z.namelist())==sorted(package) and z.testzip() is None,"ARCHIVE_SET")
        for p,data in package.items():
            need(z.read(p)==data,"ARCHIVE_READBACK")
    for p in ("piano.json","manifest.json"):
        prev["stable"](HERE/p,package[p])
    result=dict(cases=len(cases),matrixVariants=len(matrices),zipSha256=digest(archive.read_bytes()),
                maskedInputs=masked_count,membersVerified=len(package),
                maxAbsAffineEffectPp=max(abs(r["affineDifferencePp"]-r["exactWcsDifferencePp"]) for r in cases),
                maxAbsEncodingEffectPp=max(abs(r["encodedDifferencePp"]-r["affineDifferencePp"]) for r in cases),
                dqProbeRejectedNumerically=True,nativeExecutions=0)
    print(prev["stable"](report,prev["encode"](result)))


if __name__=="__main__":
    main()