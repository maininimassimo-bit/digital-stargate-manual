"""Quantify voxel and OH contrast differences on the frozen A826 grid."""
import argparse
from hashlib import file_digest
import json
from pathlib import Path
import sys

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument("runtime",type=Path)
parser.add_argument("grid",type=Path)
parser.add_argument("candidate",type=Path)
parser.add_argument("candidate_sha256")
parser.add_argument("report",type=Path)
args=parser.parse_args()
sys.path.insert(0,str(args.runtime))
import numpy as np
from astropy.io import fits


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream,"sha256").hexdigest()


def summary(values):
    if not values.size:
        return {"n":0}
    p10,med,p90=np.quantile(values,[.1,.5,.9])
    return {"n":int(values.size),"p10":float(p10),"median":float(med),
            "p90":float(p90),"maxAbs":float(np.max(np.abs(values)))}


def check_grid(hdu):
    if tuple(hdu.shape)!=tuple(shape):
        raise ValueError(f"{hdu.name}: cube shape differs from frozen grid")
    for key,value in keys.items():
        card=hdu.header.get(key)
        if isinstance(value,str):
            matches=card==value
        else:
            matches=card is not None and np.isclose(card,value,rtol=0,atol=1e-12)
        if not matches or hdu.header.count(key)!=1:
            raise ValueError(f"{hdu.name}: WCS card differs ({key})")


receipt=args.grid/"ricevuta-griglia.json"
setup=json.loads(receipt.read_bytes())
shape,keys,planes=(setup[key] for key in ("shapeZYX","wcs","zeroBasedCorePlanes"))
if shape!=[11,321,319] or planes!=[3,4,5,6,7]:
    raise ValueError("Invalid A826 comparison grid")
ref=args.grid/"eso-reference-window.fits"
historical_digest=digest(ref)
if historical_digest!=setup["products"][ref.name]["sha256"] or digest(args.candidate)!=args.candidate_sha256:
    raise ValueError("Reference or candidate byte digest differs")

with fits.open(ref,memmap=True) as historical, fits.open(args.candidate,memmap=True) as candidate:
    difference={}
    for leaf in ("DATA","STAT"):
        old,new=historical[leaf],candidate[leaf]
        check_grid(old)
        check_grid(new)
        if old.header["BUNIT"]!=new.header["BUNIT"]:
            raise ValueError(f"{leaf}: units differ")
    r,rv=(historical[x].data[planes].astype(float) for x in ("DATA","STAT"))
    c,cv=(candidate[x].data[planes].astype(float) for x in ("DATA","STAT"))
    valid=np.isfinite(r)&np.isfinite(rv)&(rv>0)
    comparable=np.isfinite(c)&np.isfinite(cv)&(cv>0)
    common=valid&comparable
    diff=c-r
    vardiff=cv-rv
    for i,ang in enumerate(setup["airWavelengthCoreAngstrom"]):
        difference[str(ang)]={"historicalValid":int(valid[i].sum()),
                              "candidateValid":int(comparable[i].sum()),
                              "maskDifferent":int((valid[i]^comparable[i]).sum()),
                              "dataDelta":summary(diff[i][common[i]]),
                              "statDelta":summary(vardiff[i][common[i]])}

y,x=np.indices(shape[1:])
distance=np.hypot(x-224,y-288)*.2
regions={"target25":(abs(x-224)<=2)&(abs(y-288)<=2),
         "annulus1.5-6arcsec":(distance>=1.5)&(distance<6),
         "annulus6-10arcsec":(distance>=6)&(distance<10)}
joint=common.all(axis=0)
contrasts={}
for name,region in regions.items():
    paired=region&joint
    contrasts[name]={}
    for side in (1,2):
        before=r[2]-.5*(r[2-side]+r[2+side])
        after=c[2]-.5*(c[2-side]+c[2+side])
        contrasts[name][str(side)]={"reference":summary(before[paired]),
                                    "candidate":summary(after[paired]),
                                    "difference":summary((after-before)[paired])}
report={"gridReceiptSha256":digest(receipt),"historicalWindowSha256":historical_digest,
        "candidateSha256":args.candidate_sha256,"byWavelengthAngstrom":difference,
        "contrastByRegionAndSideChannel":contrasts,
        "scientificEquivalenceVerified":False}
with args.report.open("x",encoding="utf-8",newline="\n") as out:
    json.dump(report,out,sort_keys=True,indent=2)
    out.write("\n")