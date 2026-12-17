"""Fold confirmed line centers and fluxes through the available instrument curves."""
from bisect import bisect_right
from hashlib import sha256
import itertools
import json
from pathlib import Path
import sys

runtime, archive, decam_folder, muse_folder, hst_folder, output = map(Path, sys.argv[1:])
sys.path.insert(0,str(runtime))
import numpy as np
from astropy.coordinates import get_body_barycentric_posvel, SkyCoord
from astropy.io.fits import getheader
from astropy.time import Time
import astropy.units as u


def pinned(path, expected):
    raw=path.read_bytes()
    assert sha256(raw).hexdigest()==expected
    return raw


def table(rows):
    x,y=map(tuple,zip(*sorted((x,y) for x,y in rows if 6500<=x<=6650),strict=True))
    assert min(y)>=0 and max(y)>0
    return x,y


def transmission(curve,wave):
    x,y=curve
    if not x[0]<=wave<=x[-1]:
        raise ValueError(f"Wavelength outside throughput source: {wave}")
    i=min(bisect_right(x,wave)-1,len(x)-2)
    return y[i]+(y[i+1]-y[i])*(wave-x[i])/(x[i+1]-x[i])


stsci=pinned(archive/"wfc3_uvis2_f656n.txt","8b9274e985268cdc807409fcbeaca9d61659ca45177e9c01c514994d4aae59c3")
kred=pinned(decam_folder/"n662.txt","5e47fc9e5674e00861e941bd106fab202dd47379f81a84761248e3ef5aa77ee6")
muse_raw=pinned(muse_folder/"riscontro.json","a7e6a4e3f35bfe8caf20e24a3b512e8798484a202551790875e00f65a7bf543d")
hst_curve=table(tuple(map(float,line.split())) for line in stsci.decode().splitlines() if not line.startswith("#"))
decam_curve=table(tuple(map(float,line.split())) for line in kred.decode().splitlines()[2:])
report=json.loads(muse_raw)
assert report["headerSemantics"]["wavelengthHduType"]=="AWAV"
assert report["headerSemantics"]["spectralReferenceSystem"]=="BARYCENT"
rest_air={"n6548":6548.05,"ha":6562.80,"n6583":6583.45}
rest_vacuum={"n6548":6549.86,"ha":6564.61,"n6583":6585.27}
c=299792.458


def line_factors(curve, fits, rest, observer, width):
    out={}
    for name in rest:
        center=rest[name]*(1+(fits[name]["barycentricVelocityKmS"]-observer)/c)
        if width:
            sample=center+width*np.arange(-4,4.01,.25)
            weight=np.exp(-.5*((sample-center)/width)**2)
            out[name]=float(sum(w*t*transmission(curve,t) for w,t in zip(weight,sample))/sum(weight))
        else:
            out[name]=center*transmission(curve,center)
    return out


def mixture(fits, factors):
    ha=fits["ha"]["integratedFluxInCubeUnits"]*factors["ha"]
    return 1+sum(fits[name]["integratedFluxInCubeUnits"]*factors[name]/ha for name in ("n6548","n6583"))


space={}
for item in json.loads((hst_folder/"ingressi.json").read_bytes()):
    header=getheader(hst_folder/item["file"])
    assert header["FILTER"]=="F656N" and header["ROOTNAME"].lower()==item["root"]
    midpoint=Time((header["EXPSTART"]+header["EXPEND"])/2,format="mjd",scale="utc")
    space[item["root"]]=get_body_barycentric_posvel("earth",midpoint,ephemeris="builtin")[1].xyz.to_value(u.km/u.s)

rows=[]
for patch in report["rows"]:
    fits=patch["fits"]
    if any(row["status"]!="MEASURED" for row in fits.values()):
        rows.append(dict(musePixel=patch["musePixel"],status="MISSING_LINE_FIT"))
        continue
    unit=SkyCoord(ra=patch["ra"]*u.deg,dec=patch["dec"]*u.deg).cartesian.xyz.value
    for root, earth_velocity in space.items():
        los=float(np.dot(unit,earth_velocity))
        base_hst=line_factors(hst_curve,fits,rest_vacuum,los,0)
        base_decam=line_factors(decam_curve,fits,rest_air,0,0)
        base=mixture(fits,base_decam)/mixture(fits,base_hst)-1
        samples=[]
        for orbital, ground, width, convention in itertools.product(
                (-8,0,8),(-31,0,31),(0,1.3),("air","vacuum")):
            hst_factors=line_factors(hst_curve,fits,rest_vacuum,los+orbital,width)
            decam_factors=line_factors(decam_curve,fits,rest_air if convention=="air" else rest_vacuum,ground,width)
            samples.append(mixture(fits,decam_factors)/mixture(fits,hst_factors)-1)
        rows.append(dict(musePixel=patch["musePixel"],status="MEASURED",hstId=root,
                         geocentricProjectedVelocityKmS=los,
                         hstNiiExtraFractionAtCentralAssumptions=mixture(fits,base_hst)-1,
                         decamNiiExtraFractionAtCentralAssumptions=mixture(fits,base_decam)-1,
                         decamToHstExtraAfterHaNormalization=base,
                         scenarioMin=min(samples),scenarioMax=max(samples)))
scored=[row for row in rows if row["status"]=="MEASURED"]
assert len(scored)==20
with output.open("x",encoding="utf-8",newline="\n") as stream:
    json.dump(dict(schema="BKL046_30DOR_MEASURED_LINES_BANDPASS_DIAGNOSTIC_V1",
         museMeasurementSha256=sha256(muse_raw).hexdigest(), measuredPatchVisitEvaluations=len(scored),
         nominalExtraRange=[min(row["decamToHstExtraAfterHaNormalization"] for row in scored),
                            max(row["decamToHstExtraAfterHaNormalization"] for row in scored)],
         extremesAcrossScenarios=[min(row["scenarioMin"] for row in scored),
                                  max(row["scenarioMax"] for row in scored)],
         scope=dict(hstOrbitalScenarioKmS=[-8,0,8],decamObserverScenarioKmS=[-31,0,31],
                    GaussianWidthScenarioAngstrom=[0,1.3],decamCurveWavelengthConventions=["air","vacuum"]),
         rows=rows, fluxFitUncertaintiesPropagated=False,
         noSpatialOrPhotometricCalibrationPerformed=True, nativeExecutions=0),
         stream,sort_keys=True,indent=2,allow_nan=False)
    stream.write("\n")

