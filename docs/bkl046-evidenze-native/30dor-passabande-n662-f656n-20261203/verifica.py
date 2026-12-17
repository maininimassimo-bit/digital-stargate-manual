"""Response-only diagnostic for three optical lines, independent of image calibration."""
from bisect import bisect_right
from hashlib import sha256
import json
from pathlib import Path
import sys
import xml.etree.ElementTree as ET


folder, output = map(Path, sys.argv[1:])
manifest = json.loads((folder/"ingressi.json").read_bytes())


def load(name):
    row = next(item for item in manifest if item["name"]==name)
    raw = (folder/name).read_bytes()
    assert len(raw)==row["bytes"] and sha256(raw).hexdigest()==row["sha256"]
    return raw


def table(rows):
    # Keep only the optical interval covering every tested line, including guards.
    x,y=map(tuple,zip(*sorted((x,y) for x,y in rows if 6500 <= x <= 6650),strict=True))
    assert len(x)>1 and all(a<b for a,b in zip(x,x[1:]))
    assert min(y)>=0 and max(y)>0
    return x,y


def interp(curve, wavelength, zero_outside=False):
    x,y=curve
    if wavelength<x[0] or wavelength>x[-1]:
        if zero_outside:
            return 0
        raise ValueError(f"Outside the supplied curve: {wavelength}")
    i=min(bisect_right(x,wavelength)-1,len(x)-2)
    return y[i]+(y[i+1]-y[i])*(wavelength-x[i])/(x[i+1]-x[i])


reduced=table(tuple(map(float,line.split())) for line in load("n662.txt").decode().splitlines()[2:])
original=table((float(x)*10,float(y)) for line in load("orig_n662.txt").decode().splitlines()
               if len(parts:=line.split())==2 for x,y in [parts])
root=ET.fromstring(load("f656n.vot"))
assert any(e.attrib.get("name")=="Wavelength" and e.attrib.get("unit")=="Angstrom"
           for e in root.findall(".//{*}FIELD"))
f656n=table(tuple(float(cell.text) for cell in row.findall("{*}TD"))
            for row in root.findall(".//{*}TR"))
filters={"DECamN662":reduced,"HSTF656N":f656n}
conventions={"airAssumption":(6562.80,6548.05,6583.45),"vacuumAssumption":(6564.61,6549.86,6585.27)}
velocity=(0,150,200,250,300,350,400)
mixes=(0,.1,.3,1)
diagnostics={}
for name, rest in conventions.items():
    rows=[]
    for v in velocity:
        wave=tuple(w*(1+v/299792.458) for w in rest)
        assert all(abs(interp(reduced,t)-interp(original,t))<1e-10 for t in wave)
        per_filter={}
        for label, curve in filters.items():
            a=interp(curve,wave[0])*wave[0]
            b,c=(interp(curve,w,zero_outside=label=="HSTF656N")*w for w in wave[1:])
            assert a>0
            per_filter[label]=dict(haResponseRelativeToZeroVelocity=a/(interp(curve,rest[0])*rest[0]),
                                   n6548ResponseRelativeToHa=b/a,n6583ResponseRelativeToHa=c/a,
                                   inTabulatedSupport=[curve[0][0]<=w<=curve[0][-1] for w in wave])
        ratios={}
        for mix in mixes:
            def bias(label):
                row=per_filter[label]
                return 1+mix*(row["n6583ResponseRelativeToHa"]+row["n6548ResponseRelativeToHa"]/3)
            ratios[str(mix)]=bias("DECamN662")/bias("HSTF656N")-1
        rows.append(dict(velocityKmS=v,shiftedAngstrom=wave,relativeLineResponses=per_filter,
                         decamToHstExtraRatioAfterPureHaNormalization=ratios))
    diagnostics[name]=rows

report=dict(schema="BKL046_30DOR_BANDPASS_LINE_MIXTURE_V1",
    sourceSha256={row["name"]:row["sha256"] for row in manifest},
    HstOutsideTabulatedSupportAssumedZeroForNitrogen=True,
    hstTabulatedIntervalAngstrom=[f656n[0][0],f656n[0][-1]],
    detectorWeighted=True,n6548ToN6583FluxRatioAssumed=1/3,
    n6583ToHaHypotheticalRatios=mixes,diagnosticVelocityKmS=velocity,
    responseAcrossWavelengthConventionAssumptions=diagnostics, actualLineRatiosMeasured=False,
    photometricTransferQualified=False, nativeExecutions=0, scientificClosures=0)
with output.open("x",encoding="utf-8",newline="\n") as stream:
    json.dump(report,stream,sort_keys=True,indent=2,allow_nan=False)
    stream.write("\n")

