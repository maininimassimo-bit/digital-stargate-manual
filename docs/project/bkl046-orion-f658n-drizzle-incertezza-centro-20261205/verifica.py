"""Stress the archived Orion Drizzle phase reversal with observed registration vectors."""
from ast import FunctionDef, parse
from hashlib import file_digest
import json
from pathlib import Path
import runpy
import sys
import textwrap
from zipfile import ZipFile
from xml.etree import ElementTree as ET

root, work, runtime, engine, output = map(Path, sys.argv[1:])
sys.path[:0] = [str(runtime),str(engine)]
import numpy as np

PLAN="f409a07e6e4968e0cd45e1201b41da2a6f9d00dc5fa0366ae66f41ecc3f2ffb8"


def pinned(path, expected):
    with path.open("rb") as stream:
        if file_digest(stream,"sha256").hexdigest()!=expected:
            raise ValueError(f"Hash differs for {path.name}")
    return path


plan=json.loads(pinned(work/"protocollo.json",PLAN).read_bytes())
prior=root/"BKL046-Orion-F658N-XDRZ-traslazione-20261204"
reference=json.loads(pinned(prior/"riscontro.json",plan["referenceSha256"]).read_bytes())
series=root/"BKL046-Orion-F658N-registrazione-LOO-20261204/riscontro.json"
observed=json.loads(pinned(series,plan["registrationSha256"]).read_bytes())["pairs"]["short"]
bridge=root/"BKL046-Orion-Drizzle-riferimento-nativo-20261204/verifica.py"
base=runpy.run_path(str(pinned(bridge,"5208a92d5a4603ccc259b816850e73da4a243c35ee84989be2630378d6d9f95c")))
for name,expected in base["ENGINE"].items():
    pinned(engine/"drizzle"/name,expected)
from drizzle.resample import Drizzle

codec_path=root/"BKL046-Orion-XDRZ-DQ-monocromatico-20261204/verifica.py"
codec=runpy.run_path(str(pinned(codec_path,"53a47f6b8807b0b2bcd0db5e2ae9a948fd18aeb62d770f84988f06c91f9dc316")))
source_path=root/"BKL046-N11B-ACS-drizzle-flusso-apertura-fissa-20261204/verifica.py"
source=pinned(source_path,"e9f2a4b06da78db8f15bd2b676c86d439b4b895fb060353d9f2f52044b72ec9b").read_text(encoding="utf-8")
main=next(node for node in parse(source).body if isinstance(node,FunctionDef) and node.name=="main")
scale=reference["pixelScaleArcsec"]
radius=reference["apertureRadiusArcsec"]
pixfrac=reference["pixfrac"]
offset=np.array(reference["offsetArcsec"])
yy,xx=np.mgrid[-27:28,-27:28]
context=dict(np=np,Drizzle=Drizzle,output_x=xx,output_y=yy,radii=(radius,),
             subdivisions=tuple(plan["subdivisions"]),nominal_area=scale**2)
for node in main.body:
    if isinstance(node,FunctionDef) and node.name in ("coadd","geometry","integrate"):
        body=textwrap.dedent("".join(source.splitlines(keepends=True)[node.lineno-1:node.end_lineno]))
        exec(compile(body,str(source_path),"exec"),context)
coadd,geometry,integrate=(context[key] for key in ("coadd","geometry","integrate"))

archive=pinned(prior/"Orione-F658N-XDRZ.zip",reference["packageSha256"])
sy,sx=np.mgrid[:33,:33]
coords=np.stack([sx,sy,np.ones_like(sx)],axis=-1)
phases={}
with ZipFile(archive) as packet:
    samples=codec["decode_xisf"](packet.read("quiet.xisf"),np)
    for phase in plan["phases"]:
        prefix=f"phase-{int(10*phase)}"
        def load(mode):
            raw=packet.read(f"{prefix}-{mode}-quiet.xdrz")
            element=ET.fromstring(raw)
            matrix=np.array(element.find(codec["tag"]("AlignmentMatrix")).text.split(","),dtype=float).reshape(3,3)
            plane=(coords@np.linalg.inv(matrix).T)[...,:2]
            return (plane-np.array([16.+phase,16.+phase]))*scale,codec["decode_mask"](raw,np)==0
        fixed,valid=load("fixed")
        aligned,aligned_valid=load("registered")
        np.testing.assert_array_equal(valid,aligned_valid)
        np.testing.assert_allclose(aligned,fixed-offset,atol=1e-12,rtol=0)
        if int((~valid).sum())!=reference["maskedSamples"]:
            raise ValueError("Frozen DQ samples differ")
        grid=np.stack([(xx-phase)*scale,(yy-phase)*scale],axis=-1)
        phases[phase]=(fixed,valid,grid)


def reconstruct(points,valid,phase):
    image,weights=coadd([dict(science=samples,weights=valid.astype("float32"),
                             sky=points,exposure=1.)],scale,pixfrac,"gaia",phase)
    return (image.astype(float)-reference["pedestal"])*reference["ratePerXisfUnit"],(weights>0)&np.isfinite(image)


def aperture(grid,centre):
    shape=grid.shape
    return geometry(grid-centre,np.broadcast_to([scale,0.],shape),
                    np.broadcast_to([0.,scale],shape))


pixel_area=np.full(xx.shape,scale**2)
fixed_rasters={phase: reconstruct(points,valid,phase) for phase,(points,valid,_) in phases.items()}
centre_apertures={phase:aperture(grid,np.zeros(2)) for phase,(_,_,grid) in phases.items()}
normalization=reference["detectorRateAreaNormalized"]


def evaluate(perturbation):
    shift=offset+perturbation
    rows=[]
    for phase,(points,valid,grid) in phases.items():
        fixed,valid_fixed=fixed_rasters[phase]
        shifted,valid_shifted=reconstruct(points-shift,valid,phase)
        moved_apertures=aperture(grid,shift)
        values=[]
        for n in plan["subdivisions"]:
            a=integrate(fixed,valid_fixed,pixel_area,moved_apertures[radius,n])
            b=integrate(shifted,valid_shifted,pixel_area,centre_apertures[phase][radius,n])
            values.append(None if a is None or b is None else 100*(b-a)/normalization)
        margin=None if any(value is None for value in values) else 2*abs(values[1]-values[0])
        rows.append({"phase":phase,"contrastPpBySubdivision":values,"marginPp":margin})
    levels=[row["contrastPpBySubdivision"][1] for row in rows]
    valid=all(row["marginPp"] is not None for row in rows)
    reversal=valid and levels[0]*levels[1]<0 and all(abs(v)>row["marginPp"] for v,row in zip(levels,rows,strict=True))
    return {"phases":rows,"complete":valid,"oppositeSignsWithMargin":reversal}


nominal=evaluate(np.zeros(2))
for expected,row in zip(reference["cases"],nominal["phases"],strict=True):
    if abs(expected["serializedContrastPp"]-row["contrastPpBySubdivision"][1])>2e-5:
        raise ValueError("Nominal XDRZ result differs")
omitted=evaluate(-offset)
if not nominal["oppositeSignsWithMargin"] or not omitted["complete"] or omitted["oppositeSignsWithMargin"]:
    raise ValueError("Nominal/omitted control no longer discriminates the phase reversal")
others=[row for row in observed["rows"] if
        [row[key] for key in ("anchorExtension","anchorX","anchorY")]!=reference["anchor"]]
if len(others)!=16 or reference["source"]!=observed["roots"][1]:
    raise ValueError("Observed short-pair controls changed")
cases=[]
for star in others:
    residual=np.array(star["measuredEastNorthArcsec"])-np.array(star["leaveOneOutCorrectionArcsec"])
    if abs(np.linalg.norm(residual)-star["leaveOneOutErrorArcsec"])>1e-9:
        raise ValueError("Observed residual direction differs")
    for sign in (-1,1):
        vector=sign*residual
        result=evaluate(vector)
        cases.append({"sourceAnchor":[star[key] for key in ("anchorExtension","anchorX","anchorY")],
                      "directionSign":sign,"perturbationArcsec":vector.tolist(),
                      "radiusArcsec":float(np.linalg.norm(vector)),**result})
report={"protocolSha256":PLAN,"nominal":nominal,"omittedShift":omitted,"cases":cases,
        "maximumResidualArcsec":max(row["radiusArcsec"] for row in cases),
        "reversals":sum(row["oppositeSignsWithMargin"] for row in cases),
        "completeCases":sum(row["complete"] for row in cases),
        "nativeExecutions":0,"scientificClosures":0}
with output.open("x",encoding="utf-8",newline="\n") as out:
    json.dump(report,out,sort_keys=True,indent=2,allow_nan=False)
    out.write("\n")
print(json.dumps({key:report[key] for key in ("maximumResidualArcsec","reversals","completeCases")}))
