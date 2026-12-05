from argparse import ArgumentParser
from decimal import Decimal
from hashlib import file_digest, sha256
import json
from pathlib import Path
import sys


GRID_PIN = "454b768f2c71cfc9832ba82785a6f90c87fc3fb19e4f8eb9187a3996557e9a02"
BANDS_PIN = "ad350b78327c53c510815acea0c1a861eb8e57c8ced00cf0e7b2260ca47e0633"
CASES = {"all":[1,2,3,4]} | {f"without{i}":[n for n in range(1,5) if n!=i] for i in range(1,5)}
UNITS = ("10**(-20)*erg/s/cm**2/Angstrom","(10**(-20)*erg/s/cm**2/Angstrom)**2")


def pin_file(path, expected):
    with path.open("rb") as stream:
        if file_digest(stream,"sha256").hexdigest()!=expected:
            raise ValueError(f"{path.name}: digest differs")


def load_json(path, expected):
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=expected:
        raise ValueError(f"{path.name}: digest differs")
    return json.loads(raw)


def channel_map(grid, instructions):
    w = grid["wcs"]
    if grid["shapeZYX"]!=[11,321,319] or w["CTYPE3"]!="AWAV" or w["CUNIT3"]!="Angstrom" or w["CD3_3"]!=1.25:
        raise ValueError("Spectral layout differs")
    d = lambda x: Decimal(str(x))
    wavelengths = [d(w["CRVAL3"])+(Decimal(i+1)-d(w["CRPIX3"]))*d(w["CD3_3"]) for i in range(11)]
    if [float(wavelengths[i]) for i in grid["zeroBasedCorePlanes"]]!=grid["airWavelengthCoreAngstrom"]:
        raise ValueError("Frozen spectral channels differ")
    line = Decimal("6568.780")
    offsets = [value-line for value in wavelengths]
    result = {}
    for key,bands in instructions.items():
        indices = [[i for i,value in enumerate(offsets) if d(lo)<=value<=d(hi)] for lo,hi in bands]
        flattened = [i for band in indices for i in band]
        if not all(indices) or len(flattened)!=len(set(flattened)):
            raise ValueError(f"Unresolved or overlapping spectral bands: {key}")
        result[key] = indices
    result.update(symmetricOneChannel=[[4],[5],[6]],symmetricTwoChannels=[[3],[5],[7]])
    return wavelengths,result


def read_cube(path, expected, grid, np, fits):
    pin_file(path,expected)
    with fits.open(path,memmap=True) as hdus:
        data,stat=(hdus[key] for key in ("DATA","STAT"))
        for ext,unit in zip((data,stat),UNITS,strict=True):
            if list(ext.shape)!=grid["shapeZYX"] or ext.header["BUNIT"]!=unit:
                raise ValueError(f"{path.name}: invalid units or dimensions")
            for key,expected_value in grid["wcs"].items():
                actual=ext.header.get(key)
                matches=(actual==expected_value if isinstance(expected_value,str) else
                         actual is not None and np.isclose(actual,expected_value,rtol=0,atol=1e-12))
                if not matches or ext.header.count(key)!=1:
                    raise ValueError(f"{path.name}: WCS card differs ({key})")
        flux,variance=(ext.data.astype(float) for ext in (data,stat))
    return flux, np.isfinite(flux)&np.isfinite(variance)&(variance>0)


def summary(array,np):
    if not array.size:
        return {"n":0}
    p10,centre,p90=np.quantile(array,[.1,.5,.9])
    return {"n":int(array.size),"p10":float(p10),"median":float(centre),"p90":float(p90),
            "positive":int(np.count_nonzero(array>0)),"negative":int(np.count_nonzero(array<0))}


def metric(cube,channels,np):
    blue,core,red=(np.median(cube[indices],axis=0) for indices in channels)
    return core-.5*(blue+red)


def evaluate(cubes, channel_sets, np):
    last_shape=cubes["ESO-reference"][0].shape
    y,x=np.indices(last_shape[1:])
    distance=np.hypot(x-224,y-288)*.2
    regions={"target25":(abs(x-224)<=2)&(abs(y-288)<=2),
             "annulus1.5-6arcsec":(distance>=1.5)&(distance<6),
             "annulus6-10arcsec":(distance>=6)&(distance<10)}
    union = sorted({i for bands in channel_sets.values() for indices in bands for i in indices})
    joint=np.logical_and.reduce([mask[union].all(axis=0) for _,mask in cubes.values()])
    results={}
    for key,channels in channel_sets.items():
        maps={name:metric(flux,channels,np) for name,(flux,_) in cubes.items()}
        reference=maps["ESO-reference"]
        results[key]={}
        for region,mask in regions.items():
            shared=joint&mask
            values = {"historical":summary(reference[shared],np)}
            if "all" in maps:
                complete=maps["all"]
                values["fullMinusHistorical"]=summary((complete-reference)[shared],np)
                values["omissionDelta"]={name:summary((value-complete)[shared],np)
                                          for name,value in maps.items() if name.startswith("without")}
            results[key][region] = values
    return results


def main():
    parser = ArgumentParser()
    for name in ("runtime","grid","detectorSummary","output"):
        parser.add_argument(name,type=Path)
    parser.add_argument("--archive",type=Path)
    parser.add_argument("--receipt-sha256")
    args = parser.parse_args()
    if bool(args.archive)!=bool(args.receipt_sha256):
        parser.error("Provide archive and receipt digest together")
    sys.path.insert(0,str(args.runtime))
    import numpy as np
    from astropy.io import fits

    grid = load_json(args.grid/"ricevuta-griglia.json",GRID_PIN)
    detector = load_json(args.detectorSummary,BANDS_PIN)
    bands = detector["spectralBandsAngstromRelativeToOH"]
    wavelengths,choices = channel_map(grid,bands)
    reference = args.grid/"eso-reference-window.fits"
    history_pin = grid["products"][reference.name]["sha256"]
    cubes = {"ESO-reference":read_cube(reference,history_pin,grid,np,fits)}
    if args.archive:
        receipt = load_json(args.archive/"verifica-combinazioni.json",args.receipt_sha256)
        if receipt["verifiedMembers"]!=27 or set(receipt["cases"])!=set(CASES):
            raise ValueError("Combination archive incomplete")
        for key,order in CASES.items():
            record=receipt["cases"][key]
            if record["tableOrder"]!=order:
                raise ValueError(f"{key}: wrong pose order")
            folder=args.archive/key
            candidate=folder/"DATACUBE_FINAL.fits"
            pin=record["products"][candidate.name]["sha256"]
            compare=load_json(folder/"confronto-eso.json",record["comparisonSha256"])
            if (compare["gridReceiptSha256"]!=GRID_PIN or compare["candidateSha256"]!=pin
                or compare["historicalWindowSha256"]!=history_pin):
                raise ValueError(f"{key}: cube and comparison do not match")
            cubes[key]=read_cube(candidate,pin,grid,np,fits)
    report = {"gridSha256":GRID_PIN,"detectorBandsSha256":BANDS_PIN,
              "archiveReceiptSha256":args.receipt_sha256,"nativeCombinationsRead":len(cubes)-1,
              "wavelengthAirAngstrom":[float(w) for w in wavelengths],
              "channelsZeroBased":choices,"distinctDetectorWindowKernels":len({str(choices[k]) for k in bands}),
              "discreteSamplingOnly":True,"commonSupportAcrossEveryKernelAndCube":True,
              "scientificEquivalenceVerified":False,"results":evaluate(cubes,choices,np)}
    with args.output.open("x", encoding="utf-8", newline="\n") as out:
        print(json.dumps(report,indent=2,sort_keys=True,allow_nan=False),file=out)


if __name__=="__main__":
    main()
