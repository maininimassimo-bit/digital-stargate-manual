"""Check the NB659 catalog scale on independently sampled Gaia XP spectra."""
import csv
import gzip
from hashlib import sha256
from io import BytesIO
from itertools import chain
import json
from pathlib import Path
import sys

HERE=Path(__file__).parent
ROOT=Path("O:/")
PINS={
    "roster.json":"4dbea6de7d08cb126bc82d1a78c44c5330d8e6437f94b206016414bff5446388",
    "XpSampledMeanSpectrum_462225-462254.csv.gz":"3cc3eb08d29c98b49b2ecaf8b06c4e4ea438de8e499d7707f5e164d904d7a7fc",
    "BKL046-M20-NB659-Segmento-C-20261207/segmenti.json":"893d5e55c3f32eee9e3c496f2adc720ac869db6c3fcdce87a78eec810d82eb65",
    "BKL046-M20-VPHAS-Risposta-Halpha-20261207/vega.fits":"7201cd8566d53d384430c3d5fd2ae8d8122e9a7f765711748b49336f63237672",
    "BKL046-M8-MUSE-VPHAS-PuntoZero-20261208/riscontro.json":"29e35ad0228199dfb6b7670928f817c9fc8ae09b6f4b6f94dfd0dabc5f815af0",
}
sys.path.insert(0,str(ROOT/"BKL046-ACS-WFC-runtime-7.2.0"))
import numpy as np
from astropy.io import fits


def need(condition,reason):
    if not condition:
        raise ValueError(reason)


def pinned(base,name):
    raw=(base/name).read_bytes()
    need(sha256(raw).hexdigest()==PINS[name],"PIN:"+name)
    return raw


def summary(array):
    return [float(v) for v in np.percentile(array,[5,50,95],axis=0)]


def main(output):
    roster=json.loads(pinned(HERE,"roster.json"))
    ids=set(roster["selectedIds"])
    sources={r["id"]:r for r in roster["sourceList"] if r["id"] in ids}
    need(ids==set(sources) and all(x["accepted"] for x in sources.values())
         and roster["selectionIndependentOfSpectralResponse"],"ROSTER")
    spectra={}
    block_name="XpSampledMeanSpectrum_462225-462254.csv.gz"
    raw=pinned(HERE,block_name)
    with gzip.open(BytesIO(raw),"rt",encoding="ascii") as fh:
        metadata=[]
        for line in fh:
            if not line.startswith("#"):
                first=line
                break
            metadata.append(line)
        need(any("343 values from 336" in row and "step of 2" in row for row in metadata)
             and sum("W.m**-2.nm**-1" in row for row in metadata)==2,"SPECTRA_UNITS_GRID")
        for r in csv.DictReader(chain([first],fh)):
            key=r["source_id"]
            if key not in ids:
                continue
            need(key not in spectra and int(key)>>43==462253,"SOURCE_ID")
            spectra[key]=tuple(np.array(json.loads(r[k]),dtype=float) for k in ("flux","flux_error"))
    need(set(spectra)==ids and len(ids)>=15,"COMPLETE_XP_ROSTER")
    xp=np.arange(336.,1020.1,2.)*10
    leaf="BKL046-M20-NB659-Segmento-C-20261207/segmenti.json"
    passes=json.loads(pinned(ROOT,leaf))["curves"]
    bx,by=np.asarray(passes["B"]["points"],dtype=float).T
    with fits.open(BytesIO(pinned(ROOT,"BKL046-M20-VPHAS-Risposta-Halpha-20261207/vega.fits"))) as f:
        vx,vy=f[1].data["WAVELENGTH"].astype(float),f[1].data["FLUX"].astype(float)
    cal=json.loads(pinned(ROOT,"BKL046-M8-MUSE-VPHAS-PuntoZero-20261208/riscontro.json"))
    zp=cal["photometryHeader"]["photzp"]
    output_rows={}
    variants={}
    for shift in (-6.5,0.,10.7):
        x=bx+shift
        grid=np.union1d(np.union1d(np.arange(x[0],x[-1],.2),x),xp[(xp>x[0])&(xp<x[-1])])
        response=np.interp(grid,x,by)*grid
        reference=np.trapezoid(response*np.interp(grid,vx,vy),grid)
        variants[str(shift)]=(grid,response,reference)
    for key in roster["selectedIds"]:
        star=sources[key]
        flux,error=spectra[key]
        need(len(flux)==len(error)==len(xp) and np.isfinite(flux).all() and np.isfinite(error).all(),"XP_SPECTRUM")
        record=dict(gaiaG=star["g"],ra=star["ra"],dec=star["dec"],observed2_3_4=star["photometry"]["fluxes"],ratios={})
        for shift,(grid,response,reference) in variants.items():
            standardized=100*np.trapezoid(response*np.interp(grid,xp,flux),grid)/reference
            need(standardized>0,"ZERO_OR_NEGATIVE_XP_BAND")
            expected=10**(.4*zp)*standardized
            record["ratios"][shift]=dict(expectedAdu=float(expected),observedOverExpected=[float(f/expected) for f in record["observed2_3_4"]])
        output_rows[key]=record
    by_shift={}
    for shift in variants:
        values=np.array([v["ratios"][shift]["observedOverExpected"] for v in output_rows.values()])
        by_shift[shift]=[summary(values[:,j]) for j in range(values.shape[1])]
    result=dict(schema="BKL046_M8_VPHAS_CCD79_GAIA_XP_STELLAR_ZERO_POINT_V1",pins=PINS,
                sourceCount=len(output_rows), exactRosterRecovered=True, vphasObservationDate=roster["dateObs"],
                apertureRadiiArcsec=[2,3,4], photzp=zp,syntheticVegaMagnitude=0.,
                tablesQ05Q50Q95ByShiftAndAperture=by_shift, stars=output_rows,
                xPFluxUnitConvertedToErgPerSquareCmSecAngstrom=True,
                usesAbsoluteXpBaseline=True, xPFluxCovariancePropagated=False,
                spectralLineResolutionValidated=False, absoluteDiffuseCalibrationAccepted=False,
                nativeExecutions=0,scientificClosures=0)
    with output.open("x",encoding="utf-8",newline="\n") as out:
        json.dump(result,out,sort_keys=True,indent=2,allow_nan=False)
        out.write("\n")


if __name__=="__main__":
    main(Path(sys.argv[1]))
