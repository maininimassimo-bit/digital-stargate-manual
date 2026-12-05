"""Measure forced detector counts at Gaia 617 and fixed local comparison apertures."""
import csv
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys

from astropy.coordinates import SkyCoord
from astropy.io import fits
import numpy as np
from unlzw3 import unlzw


def read(path):
    return json.loads(path.read_bytes())


def extract(wire):
    with fits.open(BytesIO(unlzw(wire)),memmap=False) as ds:
        return ds[0].data.astype(float), ds[0].header


def forced(data, x, y, scale, radius, annulus, subsamples):
    outer = annulus[1]/scale
    xlo,xhi = int(np.floor(x-outer))-1, int(np.ceil(x+outer))+2
    ylo,yhi = int(np.floor(y-outer))-1, int(np.ceil(y+outer))+2
    if not (0 <= xlo < xhi <= data.shape[1] and 0 <= ylo < yhi <= data.shape[0]):
        raise ValueError("Aperture outside archived detector image")
    yy,xx=np.mgrid[ylo:yhi,xlo:xhi]
    counts=data[ylo:yhi,xlo:xhi]
    dist=np.hypot(xx-x,yy-y)*scale
    sky=counts[(dist>=annulus[0]) & (dist<annulus[1])]
    med=float(np.median(sky))
    offset=(np.arange(subsamples)+.5)/subsamples-.5
    fraction=np.mean(np.hypot(xx[...,None,None]-x+offset[:,None],
                             yy[...,None,None]-y+offset[None,:])*scale <= radius,axis=(-2,-1))
    return dict(rawNetAdu=float(np.sum(fraction*(counts-med))),
                skyMedianAdu=med, skyPixels=sky.size,
                skyMadAdu=float(np.median(np.abs(sky-med))), apertureEffectivePixels=float(fraction.sum()))


def baseline_record(base, registered, frame_dir, row, plan, sky_delta):
    w=(frame_dir/(row["id"].replace(":","-")+".fits.Z")).read_bytes()
    if sha256(w).hexdigest()!=row["wireSha256"]:
        raise ValueError("Original ESO file digest differs")
    image, header=extract(w)
    x,y=registered["source617PixelZeroOrigin"]
    scale=float(np.sqrt(np.prod(registered["scaleArcsecPerPixel"])))
    if "tangentAffine" in registered:
        transform=np.array(registered["tangentAffine"])
    else:
        transform=np.array(baseline_record.reference_affine)
    angles=np.arange(plan["controlSteps"])*2*np.pi/plan["controlSteps"]
    displacements=np.array([[r*np.cos(t),r*np.sin(t)] for r in plan["controlRadiiArcsec"] for t in angles])
    separation=np.min(np.linalg.norm(displacements[:,None,:]-sky_delta[None,:,:],axis=2),axis=1)
    safe=separation>=plan["minControlSeparationFromCatalogStarsArcsec"]
    offsets=displacements@np.linalg.inv(transform)
    design=[]
    for r in plan["apertureRadiiArcsec"]:
        for annulus in plan["skyAnnuliArcsec"]:
            target=forced(image,x,y,scale,r,annulus,plan["nSubpixelsPerAxis"])
            ctrl=[]
            excluded=[]
            for j,(dx,dy) in enumerate(offsets):
                if not safe[j]:
                    excluded.append(dict(id=j,nearestCatalogStarArcsec=float(separation[j])))
                    continue
                z=forced(image,x+dx,y+dy,scale,r,annulus,plan["nSubpixelsPerAxis"])
                ctrl.append(dict(id=j,netAdu=z["rawNetAdu"],nearestCatalogStarArcsec=float(separation[j])))
            values=np.array([item["netAdu"] for item in ctrl])
            med=float(np.median(values))
            tail=float((1+np.sum(values>=target["rawNetAdu"]))/(1+values.size))
            design.append(dict(radiusArcsec=r,annulusArcsec=annulus,target=target,controlMedianAdu=med,
                               upperTailRank=tail,passesPositiveDiagnostic=bool(values.size>=20 and
                               target["rawNetAdu"]>med and tail<=0.05),controls=ctrl,excluded=excluded))
    return dict(id=row["id"],object=header["OBJECT"],filter=header["ESO INS OPTI-7 NAME"],
                exposureSeconds=header["EXPTIME"],detectorScale=scale,sourcePixel=[x,y],
                apertureDesigns=design,passesAllDesigns=all(x["passesPositiveDiagnostic"] for x in design))


def main():
    directory, direct, ast, source, output=map(Path,sys.argv[1:])
    plan=read(directory/"piano.json")
    original_ast=read(ast/"riscontro.json")["directFrames"]
    new_ast=read(direct/"riscontro-bande-astrometria.json")["frames"]
    frames=read(direct/"riscontro-bande-dirette.json")["frames"]
    old_frames={r["archiveId"]:r for r in read(source/"EMMI-originali-scaricati.json")["frames"]}
    with (ast/"gaia.csv").open(newline="",encoding="utf-8-sig") as file:
        catalog=list(csv.DictReader(file))
    with (ast/"gaia-sorgente-617.csv").open(newline="",encoding="utf-8-sig") as file:
        target,=csv.DictReader(file)
    center=SkyCoord(float(target["ra"]),float(target["dec"]),unit="deg")
    coords=SkyCoord([float(row["ra"]) for row in catalog],[float(row["dec"]) for row in catalog],unit="deg")
    east,north=center.spherical_offsets_to(coords)
    selection=np.hypot(east.arcsec,north.arcsec)<50
    sky_delta=np.column_stack((east.arcsec,north.arcsec))[selection]
    baseline_record.reference_affine=next(row["tangentAffine"] for row in original_ast if row["accepted"])
    results=[]
    for record in original_ast+new_ast:
        if not record.get("accepted"):
            continue
        ident=record["id"]
        if ident in old_frames:
            files=source/"emmi-direct-fits"
            pinned=dict(old_frames[ident],id=ident)
        else:
            files=direct
            pinned,=(r for r in frames if r["id"]==ident)
        results.append(baseline_record(directory,record,files,pinned,plan,sky_delta))
    report=dict(schema="BKL046_NGC1850_EMMI_FORCED_APERTURE_V1",frames=results,
                raDecCatalogEpochUsedForControlExclusion="Gaia DR3 J2016",
                localControlOrientationForHalfaAndI="accepted V image affine",
                controlsMagnitudeLimit=plan["controlCatalogMagnitudeLimit"],
                physicalFluxQualified=False,lineOnlyFluxMeasured=False,spectrumExtracted=False)
    with output.open("x",encoding="utf-8",newline="\n") as out:
        json.dump(report,out,indent=2,allow_nan=False)
        out.write("\n")


if __name__=="__main__":
    main()
