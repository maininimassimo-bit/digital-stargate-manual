"""Measure flux recoverability using known sources on the N11B detector geometry."""
from collections import defaultdict
import gzip
import hashlib
import json
from pathlib import Path
import sys

PIN="57430edd80bc2450a22e5b35a7890e3f2d008c4745b3aa2ed5067216a80458cc"
SOURCE="BKL046-N11B-Drizzle-Diversita-Fasi-20261207"

def checked(path, expected):
    raw=path.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=expected:
        raise ValueError(f"Digest mismatch: {path.name}")
    return raw

def encode(data):
    return (json.dumps(data,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()

def main(base,runtime,engine,archive,protocol,output):
    plan=json.loads(checked(protocol,PIN))
    drivers=base/SOURCE
    code=checked(drivers/"verifica.py",plan["phaseDriverSha256"]).decode("ascii")
    old_protocol=drivers/"protocollo.json"
    checked(old_protocol,plan["phaseProtocolSha256"])
    old_result=json.loads(checked(drivers/"riscontro.json",plan["phaseResultSha256"]))
    target='                                    evidence.append(dict(source=source,filter=band,visit=visit,alignment=alignment,'
    if code.count(target)!=1:
        raise ValueError("Pinned phase replay interface changed")
    result=[]
    synthetic_cache={}
    aperture_cache={}

    def audit(source,band,visit,alignment,scale,phase,pixfrac,ox,oy,a,b,repeated,coadd,np):
        def synthesize(frame,fwhm,label):
            key=(source,band,visit,alignment,label,fwhm)
            if key not in synthetic_cache:
                sky=frame["sky"]
                if alignment=="centered":
                    sky=sky-frame["center"]
                dy,dx=np.gradient(sky,axis=(0,1))
                n=plan["detectorSubsamplesPerAxis"]
                subdivisions=(np.arange(n)+0.5)/n-0.5
                values=np.zeros(sky.shape[:2])
                sigma=fwhm/(2*np.sqrt(2*np.log(2)))
                for x in subdivisions:
                    for y in subdivisions:
                        values+=np.exp(-np.sum((sky+x*dx+y*dy)**2,axis=-1)/(2*sigma**2))
                area=np.abs(dx[...,0]*dy[...,1]-dx[...,1]*dy[...,0])
                if np.any(~np.isfinite(area)|(area<=0)):
                    raise ValueError("Invalid input pixel area")
                values*=area/(2*np.pi*sigma*sigma*n*n)*frame["exposure"]
                synthetic_cache[key]=values.astype("float32")
            return dict(frame,science=synthetic_cache[key])

        def drop(frame,start):
            weights=frame["weights"].copy()
            weights[:,start:start+plan["missingColumnWidth"]]=0
            return dict(frame,weights=weights)

        key=scale,phase
        if key not in aperture_cache:
            inner=np.zeros_like(ox,dtype=float)
            outer=inner.copy()
            n=plan["outputSubsamplesPerAxis"]
            steps=(np.arange(n)+0.5)/n-0.5
            for x in steps:
                for y in steps:
                    rr=np.hypot((ox-phase+x)*scale,(oy-phase+y)*scale)
                    inner+=rr<=plan["innerRadiusArcsec"]
                    outer+=rr<=plan["referenceRadiusArcsec"]
            aperture_cache[key]=inner/(n*n),outer/(n*n)
        inner,outer=aperture_cache[key]
        for fwhm in plan["gaussianFwhmArcsec"]:
            sigma=fwhm/(2*np.sqrt(2*np.log(2)))
            fraction=(1-np.exp(-plan["innerRadiusArcsec"]**2/(2*sigma**2)))/(
                       1-np.exp(-plan["referenceRadiusArcsec"]**2/(2*sigma**2)))
            first=synthesize(a,fwhm,"first")
            for phase_name,frame in (("observed",b),("repeatedLocalPhase",repeated)):
                second=synthesize(frame,fwhm,phase_name)
                readings={}
                arrangements={"originalDQ":[first,second],
                    "sameLocalColumns":[drop(first,plan["firstFrameStartColumn"]),drop(second,plan["secondFrameSameStartColumn"])],
                    "separatedLocalColumns":[drop(first,plan["firstFrameStartColumn"]),drop(second,plan["secondFrameSeparatedStartColumn"])]}
                for layout,frames in arrangements.items():
                    image,weight,_=coadd(frames,scale,pixfrac,alignment,phase)
                    valid=(weight>0)&np.isfinite(image)
                    values=np.where(valid,image,0)
                    normalizer=float(np.sum(outer*values))
                    if normalizer<=0:
                        raise ValueError("Invalid synthetic aperture flux")
                    estimate=float(np.sum(inner*values)/normalizer)
                    complete=bool(np.all(valid[outer>0]))
                    readings[layout]=dict(qualifiedForFlux=complete,
                        missingAreaFraction=float(np.sum(outer[~valid])/outer.sum()),
                        enclosedFraction=estimate if complete else None,
                        incompleteZeroFillDiagnosticFraction=None if complete else estimate)
                result.append(dict(source=source,filter=band,visit=visit,alignment=alignment,
                    scaleArcsec=scale,outputPhase=phase,pixfrac=pixfrac,fwhmArcsec=fwhm,
                    phaseMode=phase_name,analyticEnclosedFraction=float(fraction),readings=readings))

    inserted=("                                    audit(source,band,visit,alignment,scale,phase,pixfrac,"
              "ox,oy,a,b,repeated,coadd,np)\n")
    scope=dict(__name__="frozen_phase_driver",audit=audit)
    exec(compile(code.replace(target,inserted+target),"frozen-phase-driver","exec"),scope)
    actual=scope["main"](base,runtime,engine,archive,old_protocol)
    expected=len(old_result["results"])*len(plan["gaussianFwhmArcsec"])*2
    if json.loads(json.dumps(actual))!=old_result or len(result)!=expected:
        raise ValueError("Original phase geometry or model roster did not reproduce")
    np=sys.modules["numpy"]
    groups=defaultdict(list)
    for row in result:
        for name,reading in row["readings"].items():
            group=f"{row['fwhmArcsec']}/{row['pixfrac']}/{row['phaseMode']}/{name}"
            reference=row["readings"]["originalDQ"]["enclosedFraction"]
            groups[group].append((reading,reference,row["analyticEnclosedFraction"]))
    summary={}
    for name,rows in sorted(groups.items()):
        valid=[(r["enclosedFraction"],ref,truth) for r,ref,truth in rows if r["qualifiedForFlux"]]
        paired=[100*(actual-ref) for actual,ref,_ in valid if ref is not None]
        errors=[100*abs(actual-truth) for actual,_,truth in valid]
        summary[name]=dict(configurations=len(rows),fullAperture=len(valid),pairedToOriginalDQ=len(paired),
            medianAbsoluteErrorVsAnalyticPctPoints=float(np.median(errors)) if errors else None,
            gapMinusOriginalRangePctPoints=[min(paired),max(paired)] if paired else None,
            medianMissingAreaPct=float(100*np.median([r["missingAreaFraction"] for r,_,_ in rows])))
    packed=gzip.compress(encode(result),compresslevel=9,mtime=0)
    output.mkdir()
    with (output/"tutti-gli-esiti.json.gz").open("xb") as stream:
        stream.write(packed)
    with (output/"riscontro.json").open("xb") as stream:
        stream.write(encode(dict(schema="BKL046_N11B_DRIZZLE_SYNTHETIC_FLUX_GAPS_RESULT_V1",protocolSha256=PIN,
            phaseReplayReproduced=True,simulatedConfigurations=len(result),summary=summary,
            detailedArchiveSha256=hashlib.sha256(packed).hexdigest(),nativeExecutions=0,scientificClosures=0)))

if __name__=="__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
