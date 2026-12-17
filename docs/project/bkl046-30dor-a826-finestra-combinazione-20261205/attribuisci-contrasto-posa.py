"""Measure A826 leave-one-pose-out OH effects on identical celestial support."""
import argparse
from hashlib import file_digest
import json
from pathlib import Path
import sys

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument("runtime",type=Path)
parser.add_argument("grid",type=Path)
parser.add_argument("archive",type=Path)
parser.add_argument("archive_receipt_sha256")
parser.add_argument("report",type=Path)
args=parser.parse_args()
sys.path.insert(0,str(args.runtime))
import numpy as np
from astropy.io import fits

GRID="454b768f2c71cfc9832ba82785a6f90c87fc3fb19e4f8eb9187a3996557e9a02"
CASES={"all":[1,2,3,4]} | {f"without{i}":[n for n in range(1,5) if n!=i] for i in range(1,5)}


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream,"sha256").hexdigest()


def read(path,sha):
    if digest(path)!=sha:
        raise ValueError(f"{path.name}: frozen digest differs")
    return json.loads(path.read_bytes())


def cube(path,sha,setup,units):
    if digest(path)!=sha:
        raise ValueError(f"{path.name}: data differs from readback receipt")
    with fits.open(path,memmap=True) as hdus:
        data,stat=(hdus[x] for x in ("DATA","STAT"))
        for ext,unit in zip((data,stat),units,strict=True):
            if list(ext.shape)!=setup["shapeZYX"] or ext.header["BUNIT"]!=unit:
                raise ValueError(f"{path.name}/{ext.name}: incompatible voxel layout")
            for key,expected in setup["wcs"].items():
                actual=ext.header.get(key)
                matches=(actual==expected if isinstance(expected,str) else
                         actual is not None and np.isclose(actual,expected,rtol=0,atol=1e-12))
                if not matches or ext.header.count(key)!=1:
                    raise ValueError(f"{path.name}/{ext.name}: changed WCS key {key}")
        indices=setup["zeroBasedCorePlanes"]
        flux=data.data[indices].astype(float)
        variance=stat.data[indices].astype(float)
    valid=(np.isfinite(flux)&np.isfinite(variance)&(variance>0)).all(axis=0)
    return flux,valid


def summary(values):
    if not values.size:
        return {"n":0}
    p10,med,p90=np.quantile(values,[.1,.5,.9])
    return {"n":int(values.size),"p10":float(p10),"median":float(med),"p90":float(p90),
            "positive":int(np.count_nonzero(values>0)),"negative":int(np.count_nonzero(values<0))}


def contrast(values,side):
    return values[2]-.5*(values[2-side]+values[2+side])


setup=read(args.grid/"ricevuta-griglia.json",GRID)
if setup["shapeZYX"]!=[11,321,319] or setup["zeroBasedCorePlanes"]!=[3,4,5,6,7]:
    raise ValueError("Unexpected frozen OH grid")
ref=args.grid/"eso-reference-window.fits"
historical_sha=setup["products"][ref.name]["sha256"]
unit_reference=("10**(-20)*erg/s/cm**2/Angstrom","(10**(-20)*erg/s/cm**2/Angstrom)**2")
history,historical_valid=cube(ref,historical_sha,setup,unit_reference)
receipt=read(args.archive/"verifica-combinazioni.json",args.archive_receipt_sha256)
if receipt["verifiedMembers"]!=27 or set(receipt["cases"])!=set(CASES):
    raise ValueError("Expected five structurally verified comparisons")
samples={}
for name,order in CASES.items():
    record=receipt["cases"][name]
    if record["tableOrder"]!=order:
        raise ValueError(f"{name}: wrong pose order")
    folder=args.archive/name
    candidate=folder/"DATACUBE_FINAL.fits"
    candidate_sha=record["products"][candidate.name]["sha256"]
    compare=read(folder/"confronto-eso.json",record["comparisonSha256"])
    if (compare["gridReceiptSha256"]!=GRID or compare["candidateSha256"]!=candidate_sha
            or compare["historicalWindowSha256"]!=historical_sha):
        raise ValueError(f"{name}: comparison does not bind this cube and historical grid")
    samples[name]=cube(candidate,candidate_sha,setup,unit_reference)

y,x=np.indices(setup["shapeZYX"][1:])
distance=np.hypot(x-224,y-288)*.2
regions={"target25":(abs(x-224)<=2)&(abs(y-288)<=2),
         "annulus1.5-6arcsec":(distance>=1.5)&(distance<6),
         "annulus6-10arcsec":(distance>=6)&(distance<10)}
baseline,baseline_valid=samples["all"]
shared=historical_valid.copy()
for _,valid in samples.values():
    shared &= valid
results={}
for region_name,region in regions.items():
    shared_area=region&shared
    base_area=region&baseline_valid&historical_valid
    report={"baselineValid":int(base_area.sum()),"allSixValid":int(shared_area.sum()),"bySides":{}}
    for side in (1,2):
        historical_contrast=contrast(history,side)
        residual=contrast(baseline,side)-historical_contrast
        subsets={}
        for i in range(1,5):
            without,valid=samples[f"without{i}"]
            pair=base_area&valid
            loss=base_area&~valid
            alternative=contrast(without,side)-historical_contrast
            shift=alternative-residual
            abs_change=np.abs(alternative)-np.abs(residual)
            subsets[str(i)]={"pairValid":int(pair.sum()),"lostRelativeToAll":int(loss.sum()),
                "signedShiftOnPair":summary(shift[pair]),"signedShiftOnShared":summary(shift[shared_area]),
                "absoluteEsoResidualChangeOnShared":summary(abs_change[shared_area])}
        report["bySides"][str(side)]={"fullEsoResidualOnShared":summary(residual[shared_area]),
                                    "exclude":subsets}
    results[region_name]=report

result={"gridReceiptSha256":GRID,"archiveReceiptSha256":args.archive_receipt_sha256,
        "historicalWindowSha256":historical_sha,"regions":results,
        "absoluteResidualChangeConvention":"negative means closer to historical ESO on shared voxels",
        "scope":"descriptive paired contrasts, with no inference about independence or causality",
        "scientificEquivalenceVerified":False}
with args.report.open("x",encoding="utf-8",newline="\n") as out:
    json.dump(result,out,sort_keys=True,indent=2)
    out.write("\n")