"""Project HST-resolved neighbours into WFI slitless trace coordinates."""
import csv
from hashlib import sha256
import json
from pathlib import Path
import sys

from astropy.coordinates import SkyCoord
from astropy.time import Time
import numpy as np


POSES=("riscontro-tracce-lmc7b.json","riscontro-tracce-lmc4b.json",
       "riscontro-angolo-lmc4-prima.json","riscontro-angolo-lmc4-seconda.json")
HST_SHA="8eeeec9f8ade1b010dc6a03f1744b2a8bfdaae8839ca10afc6d4f40237e7e7cf"
GAIA_SHA="444af0b3a46b9d25bbbda241d7c329f73bc3d43bd5cc3adb5efd2cb4d96164f1"
TARGET_SHA="2845c003c11ccfe8a79b96cae268df3b9e117a1da2cbf92453526db7a82168bf"


def pin(path, expected=None):
    raw=path.read_bytes()
    h=sha256(raw).hexdigest()
    if expected and h!=expected:
        raise ValueError(f"{path.name}: pinned input differs")
    return raw,h


def hst_offsets(hst):
    cases=[row for row in hst["crossBandMatches"] if row["filters"]==["F502N","F673N"]]
    if len(cases)!=3:
        raise ValueError("HST paired source count differs")
    offsets=[]
    for row in cases:
        a,b=[row[key]["offsetArcsec"] for key in ("first","second")]
        midpoint=np.mean([a,b],axis=0)
        offsets.append(dict(eastNorthArcsec=midpoint.tolist(),
                            discoveryFilters=row["filters"],
                            filterSpecificOffsets=[a,b],
                            existingRelativeApertureCounts=[row[k]["relativeToTargetAperture"] for k in ("first","second")]))
    return offsets


def projected_gaia(cat,target,ident):
    center=SkyCoord(float(target["ra"]),float(target["dec"]),unit="deg")
    coords=SkyCoord([float(r["ra"]) for r in cat],[float(r["dec"]) for r in cat],unit="deg")
    east,north=center.spherical_offsets_to(coords)
    displacement=np.column_stack((east.arcsec,north.arcsec))
    when=Time(ident.removeprefix("WFI."),format="isot",scale="utc").jyear
    pm_t=np.array([float(target[k]) for k in ("pmra","pmdec")])
    result=[]
    for row, y in zip(cat,displacement):
        if row["source_id"]==target["source_id"] or np.linalg.norm(y)>40:
            continue
        pm=np.array([float(row[k]) for k in ("pmra","pmdec")])
        has_pm=np.isfinite(pm).all()
        delta=y+(when-2016)*(pm-pm_t)/1000 if has_pm else y
        result.append(dict(id=row["source_id"],g=float(row["phot_g_mean_mag"]),
                           properMotionApplied=bool(has_pm),eastNorthArcsec=delta.tolist()))
    return result


def main():
    directory, ast, source, hst_path, output=map(Path,sys.argv[1:])
    hst_raw,hst_sha=pin(hst_path,HST_SHA)
    neighbours=hst_offsets(json.loads(hst_raw))
    cat_path=ast/"gaia.csv"
    target_path=ast/"gaia-sorgente-617.csv"
    pin(cat_path,GAIA_SHA)
    pin(target_path,TARGET_SHA)
    with cat_path.open(newline="",encoding="utf-8-sig") as file:
        catalog=list(csv.DictReader(file))
    with target_path.open(newline="",encoding="utf-8-sig") as file:
        target,=csv.DictReader(file)
    frames=[]
    for name in POSES:
        raw,sha=pin(source/name)
        result=json.loads(raw)
        plate=result["registration"]
        if plate["status"]!="TRACE_CENTER_PLATE_MATCH" or len(plate["source617ChipCandidates"])!=1:
            raise ValueError("Unqualified input plate")
        a=np.array(plate["tangentAffine"])
        inv=np.linalg.inv(a)
        hst_projected=[]
        for row in neighbours:
            dx,dy=np.array(row["eastNorthArcsec"])@inv
            hst_projected.append(dict(source=row,detectorOffsetXYPix=[float(dx),float(dy)],
                           centerInsideForcedCore=bool(abs(dx)<=12 and abs(dy)<=3),
                           spectralTemplateOverlap=[dict(crossFwhm=width,unitGaussianCorrelation=float(
                                np.exp(-.25*((dx/(6.3/2.354820045))**2+(dy/(width/2.354820045))**2))))
                                for width in (3.5,6.3,9)]))
        gaia=[]
        for r in projected_gaia(catalog,target,result["archiveId"]):
            dx,dy=np.array(r["eastNorthArcsec"])@inv
            if abs(dx)<=24 and abs(dy)<=12:
                gaia.append(dict(**r,detectorOffsetXYPix=[float(dx),float(dy)],
                                 centerInsideForcedCore=bool(abs(dx)<=12 and abs(dy)<=3)))
        frames.append(dict(id=result["archiveId"],plateSha256=sha,knownHstNeighbours=hst_projected,
                           gaiaCorridorSources=gaia,
                           corridorHalfSizePixel=[24,12],forcedCoreHalfSizePixel=[12,3]))
    report=dict(schema="BKL046_WFI_HST_PROJECTED_CROWDING_V1",hstSha256=hst_sha,
                gaiaSha256=GAIA_SHA,targetGaiaSha256=TARGET_SHA,frames=frames,
                hstOffsetsTransportedWithoutNeighbourProperMotion=True,gaiaColumnMagnitudeLimit=18.5,
                contemporaneousFluxInferred=False,contaminationDisentangled=False,independentSpectrumQualified=False)
    with output.open("x",encoding="utf-8",newline="\n") as out:
        json.dump(report,out,indent=2,allow_nan=False)
        out.write("\n")


if __name__=="__main__":
    main()
