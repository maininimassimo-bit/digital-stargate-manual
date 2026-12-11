"""Separate phase diversity from other geometry in N11B drizzle coverage."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

PIN="2a192d8a57ae9532f96fa3e5705f5c3290f1f705f5d9b9edafec925cd7c6cb51"
SOURCE="BKL046-N11B-ACS-drizzle-copertura-DQ-20261203"

def checked(path, expected):
    raw=path.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=expected:
        raise ValueError(f"Digest mismatch: {path.name}")
    return raw

def main(base,runtime,engine,archive,protocol):
    plan=json.loads(checked(protocol,PIN))
    code=checked(base/SOURCE/"verifica.py",plan["baselineDriverSha256"]).decode("ascii")
    end="    def profile(image,weight,scale,phase):"
    begin='        with path.open("rb") as stream:\n            digest=file_digest(stream,"sha256").hexdigest()'
    if code.count(end)!=1 or code.count(begin)!=1:
        raise ValueError("Pinned drizzle reader interface changed")
    code=code[:code.index(end)]+"    return stamp, coadd, output_x, output_y, np\n"
    code=code.replace(begin,"        digest=verified_digest(path,file_digest)")
    cached={}
    def verified_digest(path,read_digest):
        before=path.stat()
        key=(path,before.st_size,before.st_mtime_ns,before.st_ino)
        if key not in cached:
            with path.open("rb") as stream:
                cached[key]=read_digest(stream,"sha256").hexdigest()
        after=path.stat()
        if (after.st_size,after.st_mtime_ns,after.st_ino)!=key[1:]:
            raise ValueError("Exposure changed during read")
        return cached[key]
    scope=dict(__name__="frozen_detector_inputs",verified_digest=verified_digest)
    exec(compile(code,"frozen-drizzle-coverage-loader","exec"),scope)

    evidence=[]
    skipped=[]
    args=sys.argv
    try:
        for source in plan["sources"]:
            with TemporaryDirectory() as work:
                sys.argv=[SOURCE,work,str(runtime),str(engine),str(archive),source]
                stamps,coadd,ox,oy,np=scope["main"]()
            for band in ("f658n","f660n"):
                for visit in ("01","02"):
                    frames=sorted((f for f in stamps.values()
                                   if f["meta"]["band"]==band and f["meta"]["visit"]==visit),
                                  key=lambda f:f["meta"]["name"])
                    if len(frames)!=2:
                        raise ValueError("Exposure roster differs")
                    a,b=frames
                    for alignment in plan["alignments"]:
                        if alignment=="centered" and any(np.linalg.norm(f["center"])>.045 for f in frames):
                            skipped.append(dict(source=source,filter=band,visit=visit,alignment=alignment,
                                                reason="CENTER_OUTSIDE_FROZEN_DOMAIN"))
                            continue

                        def aligned(frame):
                            sky=frame["sky"]
                            return sky-frame["center"] if alignment=="centered" else sky

                        first,second=map(aligned,frames)
                        p=second[16,16]
                        lattice=np.column_stack(((second[16,17]-second[16,15])/2,
                                                 (second[17,16]-second[15,16])/2))
                        relative=np.linalg.solve(lattice,first[16,16]-p)
                        fractional=relative-np.rint(relative)
                        sky_shift=lattice@fractional
                        repeated=dict(b,sky=b["sky"]+sky_shift)
                        corrected=np.linalg.solve(lattice,first[16,16]-aligned(repeated)[16,16])
                        if not np.allclose(corrected,np.rint(corrected),rtol=0,atol=1e-10):
                            raise ValueError("Repeated phase construction failed")
                        for scale in plan["scalesArcsec"]:
                            for phase in plan["gridPhases"]:
                                inside=np.hypot((ox-phase)*scale,(oy-phase)*scale)<=plan["coreRadiusArcsec"]
                                pixels=int(inside.sum())
                                for pixfrac in plan["pixfrac"]:
                                    blank,_weight_a,_ctx_a=coadd([a],scale,pixfrac,alignment,phase)
                                    if blank.shape!=inside.shape:
                                        raise ValueError("Unexpected output grid shape")
                                    wa=_weight_a.astype(float)
                                    model={}
                                    for name,other in (("observed",b),("repeatedLocalPhase",repeated)):
                                        _,wb,_=coadd([other],scale,pixfrac,alignment,phase)
                                        wb=wb.astype(float)
                                        count=(wa>0).astype(int)+(wb>0)
                                        denominator=wa*wa+wb*wb
                                        effective=np.zeros_like(wa)
                                        np.divide((wa+wb)**2,denominator,out=effective,where=denominator>0)
                                        one=int(np.count_nonzero(inside&(count>=1)))
                                        both=int(np.count_nonzero(inside&(count==2)))
                                        neff=int(np.count_nonzero(inside&(effective>=plan["minEffectiveExposures"])))
                                        model[name]=dict(atLeastOne=one,both=both,effectiveAtLeastThreshold=neff)
                                    evidence.append(dict(source=source,filter=band,visit=visit,alignment=alignment,
                                        outputScaleArcsec=scale,gridPhase=phase,pixfrac=pixfrac,corePixels=pixels,
                                        originalFractionalDetectorPhaseXY=fractional.tolist(),
                                        imposedSkyTranslationArcsec=sky_shift.tolist(),modes=model))
    finally:
        sys.argv=args
    summary={}
    for pixfrac in plan["pixfrac"]:
        rows=[row for row in evidence if row["pixfrac"]==pixfrac]
        metrics={}
        for name in ("atLeastOne","both","effectiveAtLeastThreshold"):
            diff=[100*(r["modes"]["observed"][name]-r["modes"]["repeatedLocalPhase"][name])/r["corePixels"] for r in rows]
            metrics[name]=dict(observedHigher=sum(x>0 for x in diff),equal=sum(x==0 for x in diff),
                observedLower=sum(x<0 for x in diff),
                medianObservedMinusRepeatedPctPoints=float(np.median(diff)),rangePctPoints=[min(diff),max(diff)])
        summary[str(pixfrac)]=dict(configurations=len(rows),metrics=metrics)
    return dict(schema="BKL046_N11B_DRIZZLE_PHASE_DIVERSITY_RESULT_V1",protocolSha256=PIN,uniqueFitsVerified=len(cached),
                summary=summary,results=evidence,skipped=skipped,scienceFluxCompared=False,
                scientificClosures=0,nativeExecutions=0)

if __name__=="__main__":
    *inputs,out=map(Path,sys.argv[1:])
    report=main(*inputs)
    with out.open("x",encoding="utf-8",newline="\n") as stream:
        json.dump(report,stream,sort_keys=True,indent=2,allow_nan=False)
        stream.write("\n")
