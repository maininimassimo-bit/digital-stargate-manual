import ast
from collections import Counter, defaultdict
from contextlib import contextmanager
import hashlib
import io
import json
from pathlib import Path
import sys
import warnings

root,runtime,parent,out=map(Path,sys.argv[1:])
sys.path.insert(0,str(runtime))
import astropy
from astropy.io import fits
from astropy.wcs import WCS,FITSFixedWarning
import numpy as np


def sha(data):
    return hashlib.sha256(data).hexdigest()


def read(path,pin):
    data=path.read_bytes()
    if sha(data)!=pin:
        raise ValueError(f"Changed {path.name}")
    return data


def counts(q,good,shape,sat):
    flags=Counter(map(int,q[shape].tolist()))
    invalid=shape&~good
    return dict(pixels=int(shape.sum()),good=int((shape&good).sum()),
                saturationFlagged=int((shape&sat).sum()),
                nonSaturationRejected=int((invalid&~sat).sum()),
                exactFlags={str(key):value for key,value in sorted(flags.items())})


def diagnostic(field,records,ops,expected,original,cfg):
    by_position=defaultdict(list)
    for case in field["rows"]:
        if case["status"]=="SHORT_CORE_FLAGGED":
            by_position[(case["shortChip"],*case["shortXY"])].append(case)
    report=[]
    open_frame,klass=ops
    with open_frame(records[field["short"]],klass,expected,original) as (chips,used):
        cap=max(original["shortSupportRadiiPx"])
        yy,xx=np.mgrid[-cap:cap+1,-cap:cap+1]
        rr=xx*xx+yy*yy
        bitmask=sum(cfg["saturationFlags"])
        core=rr<=cfg["coreRadius"]**2
        aperture=rr<=cap**2
        for (chip,x,y),cases in sorted(by_position.items()):
            sci,dq,wcs=chips[chip]
            window=np.s_[y-cap:y+cap+1,x-cap:x+cap+1]
            signal=sci.section[window]
            quality=dq.section[window]
            if quality.shape!=core.shape or signal.shape!=core.shape:
                raise ValueError("Unexpected stamp geometry")
            good=np.isin(quality,original["acceptableCleanFlags"])&np.isfinite(signal)
            sat=(quality&bitmask)!=0
            c=counts(quality,good,core,sat)
            a=counts(quality,good,aperture,sat)
            for case in cases:
                previous=case["support"][str(cfg["coreRadius"])]
                other=case["support"][str(cap)]
                if (previous["clean"]!=c["good"] or other["clean"]!=a["good"]
                        or previous["total"]!=c["pixels"] or other["total"]!=a["pixels"]):
                    raise ValueError("Original support not reproduced")
            category="SATURATION_AND_OTHER" if c["saturationFlagged"] and c["nonSaturationRejected"] else (
                "SATURATION_ONLY" if c["saturationFlagged"] else "NON_SATURATION_ONLY")
            report.append(dict(chip=chip,shortXY=[x,y],projectedRows=len(cases),
                               longFrames=sorted({row["long"] for row in cases}),category=category,
                               peakFlag=int(quality[cap,cap]),core=c,aperture=a,
                               has97PctAperture=a["good"]/a["pixels"]>=cfg["minimumApertureCoverage"]))
        if any(expected[key]!=v for key,v in used.items()):
            raise ValueError("Unexpected range bytes")
    per_count=Counter()
    for r in report:
        per_count[r["category"]]+=r["projectedRows"]
    nominal=sum(r["projectedRows"] for r in report if r["has97PctAperture"])
    return dict(field=field["target"],shortRoot=field["short"],categories=dict(per_count),
                distinctShortPositions=len(report),distinctRecurringPositions=sum(len(r["longFrames"])>=2 for r in report),
                originalRejectedProjections=sum(per_count.values()),hypothetical97PctApertureProjections=nominal,
                details=report)


def main():
    raw=(root/"protocollo.json").read_bytes()
    cfg=json.loads(raw)
    if (astropy.__version__,np.__version__)!=("7.2.0","2.3.5"):
        raise ValueError("Runtime changed")
    data={name:read(parent/name,pin) for name,pin in cfg["pins"].items()}
    original=json.loads(data["protocollo.json"])
    receipt=json.loads(data["riscontro.json"])
    expected=json.loads(data["range-sha256.json"])
    if sha(data["protocollo.json"])!=receipt["protocolSha256"] or sha(data["range-sha256.json"])!=receipt["rangeManifestSha256"]:
        raise ValueError("Parent receipt detached")
    node=next(x for x in ast.parse(data["pinned-reader.py"]).body if isinstance(x,ast.ClassDef) and x.name=="FitsRanges")
    klass=dict(io=io,hashlib=hashlib)
    exec(compile(ast.Module(body=[node],type_ignores=[]),"pinned_range_reader.py","exec"),klass)
    frame=next(x for x in ast.parse(data["verifica.py"]).body if isinstance(x,ast.FunctionDef) and x.name=="open_frame")
    scope=dict(root=parent,mode="replay",contextmanager=contextmanager,fits=fits,warnings=warnings,
               hashlib=hashlib,WCS=WCS,FITSFixedWarning=FITSFixedWarning)
    exec(compile(ast.Module(body=[frame],type_ignores=[]),"pinned_frame.py","exec"),scope)
    records={m["root"]:m for m in json.loads(data["manifest.json"])}
    result=[diagnostic(field,records,(scope["open_frame"],klass["FitsRanges"]),expected,original,cfg)
            for field in receipt["fields"]]
    if sum(r["originalRejectedProjections"] for r in result)!=cfg["expectedFlaggedProjections"]:
        raise ValueError("Projection scope changed")
    with out.open("x",encoding="utf-8",newline="\n") as f:
        json.dump(dict(schema=cfg["schema"],protocolSha256=sha(raw),results=result,
                       changedEligibility=False,nativeExecutions=0,scientificClosures=0),
                  f,indent=2,sort_keys=True,allow_nan=False)
        f.write("\n")


if __name__=="__main__":
    main()
