"""Use the recorded change of adapter angle to seed blinded Gaia validation."""
import csv
from hashlib import sha256
import json
from pathlib import Path
import sys

from astropy.coordinates import SkyCoord
from astropy.io import fits
from astropy.time import Time
import numpy as np
from scipy.spatial import cKDTree

from importlib.util import module_from_spec, spec_from_file_location
spec=spec_from_file_location("wfi_traces",Path(__file__).with_name("registra-tracce.py"))
module=module_from_spec(spec)
spec.loader.exec_module(module)
trace_catalog=module.trace_catalog


def main():
    directory, common, science, output = map(Path,sys.argv[1:])
    sys.path.insert(0,str(common))
    from registra import pairs, fit_affine, propagate
    p=directory/"riscontro-tracce-lmc4b.json"
    baseline=json.loads(p.read_bytes())["registration"]
    if baseline["status"]!="TRACE_CENTER_PLATE_MATCH":
        raise ValueError("Reference registration not accepted")
    anchor=SkyCoord(77.16,-68.86,unit="deg")
    with (directory/"gaia-wfi.csv").open(newline="",encoding="utf-8-sig") as f:
        rows=[r for r in csv.DictReader(f) if r["duplicated_source"]=="0"
              and float(r["ruwe"])<1.6 and all(np.isfinite(float(r[k])) for k in ("pmra","pmdec"))]
    with (common/"gaia-sorgente-617.csv").open(newline="",encoding="utf-8-sig") as f:
        target_row,=csv.DictReader(f)
    with fits.open(science,memmap=True,do_not_scale_image_data=True) as images:
        h=images[0].header
        ident=h["ARCFILE"].removesuffix(".fits")
        center=SkyCoord(float(h["RA"]),float(h["DEC"]),unit="deg")
        angle=float(h["ESO ADA POSANG"])
        year=Time(ident.removeprefix("WFI."),format="isot",scale="utc").jyear
        points,chips=trace_catalog(images)
    with fits.open(directory/"WFI.2002-09-25T05-14-19.947.fits",memmap=True) as images:
        old_h=images[0].header
        old_angle=float(old_h["ESO ADA POSANG"])
        old_center=SkyCoord(float(old_h["RA"]),float(old_h["DEC"]),unit="deg")
    sky=SkyCoord([float(r["ra"]) for r in rows],[float(r["dec"]) for r in rows],unit="deg")
    rows=[row for row,sep in zip(rows,center.separation(sky).deg) if sep<=.43]
    xy=propagate(rows,anchor,year)
    train=np.array([sha256(r["source_id"].encode("ascii")).digest()[0]%4!=0 for r in rows])
    gt,gv=xy[train],xy[~train]
    ids=[r["source_id"] for r,t in zip(rows,train) if t]
    held=[r["source_id"] for r,t in zip(rows,train) if not t]
    tree=cKDTree(gt)
    a0,b0=(np.array(baseline[key]) for key in ("tangentAffine","tangentOffset"))
    east,north=old_center.spherical_offsets_to(center)
    sky_shift=np.array([east.arcsec,north.arcsec])
    pivot=np.array([4140,4140])
    best=None
    for direction in [-1,1]:
        for correction in [-.25,0,.25]:
            theta=np.deg2rad(direction*(angle-old_angle)+correction)
            rotation=np.array([[np.cos(theta),-np.sin(theta)],[np.sin(theta),np.cos(theta)]])
            a=a0@rotation
            b=b0+pivot@(a0-a)+sky_shift
            guess=points[:200]@a+b
            for shift_step in (2,4):
                candidates=tree.query_ball_point(guess,100)
                delta=np.concatenate([gt[js]-point for point,js in zip(guess,candidates) if js])
                boxes,n=np.unique(np.rint(delta/shift_step),axis=0,return_counts=True)
                for box in boxes[np.argsort(-n,kind="stable")[:16]]:
                    t=(a,b+box*shift_step)
                    hits=pairs(points[:200],gt,tree,t,3.8)
                    score=(len(hits),-sum(i[2]**2 for i in hits))
                    if best is None or score>best[0]:
                        best=(score,t,direction)
    quality=best[0][0]
    diagnostics=dict(status="NO_CREDIBLE_TRACE_REGISTRATION",seededTrainCount=quality)
    if quality>=18:
        _, fit, direction=best
        for tolerance in (4.0,2.4,1.8,1.6):
            rr=pairs(points,gt,tree,fit,tolerance)
            fit=fit_affine(points[[x[0] for x in rr]],gt[[x[1] for x in rr]])
        a,b=fit
        near_tr,_=tree.query(points@a+b)
        sample=np.flatnonzero(near_tr>2.6)
        check=pairs(points[sample],gv,cKDTree(gv),fit,2.1)
        chk=[dict(sourceId=held[j],pixel=points[sample[i]].tolist(),residualArcsec=err)
             for i,j,err in check]
        r=np.array([x["residualArcsec"] for x in chk])
        good=(len(r)>=15 and np.median(r)<=.8 and max(r)<=2.1)
        target=propagate([target_row],anchor,year)[0]
        pix=(target-b)@np.linalg.inv(a)
        where=[]
        for name,(offset,step,size) in chips.items():
            pos=(pix-offset)/step
            if np.all(pos>=0) and np.all(pos<size):
                where.append(dict(chip=name,pixelZeroOrigin=pos.tolist(),rawBounds=size.tolist()))
        diagnostics=dict(status="TRACE_CENTER_PLATE_MATCH" if good else "HELD_OUT_INSUFFICIENT",
                         seededTrainCount=quality,seedSign=direction,independentAstrometricFit=True,
                         trainingMatches=[dict(sourceId=ids[j],pixel=points[i].tolist(),residualArcsec=err)
                                          for i,j,err in rr],
                         heldOutMatches=chk,scaleArcsecPerPixel=np.linalg.svd(a,compute_uv=False).tolist(),
                         source617ApproximateTraceCenterMosaic=pix.tolist(),source617ChipCandidates=where,
                         tangentAffine=a.tolist(),tangentOffset=b.tolist())
    report=dict(schema="BKL046_NGC1850_WFI_ANGLE_SEEDED_ASTROMETRY_V1",archiveId=ident,
                originalBlindAttemptFailed=True,adapterAngleChange=angle-old_angle,
                detections=len(points),gaiaStars=len(rows),registration=diagnostics,
                wavelengthAt617Qualified=False,spectrumExtracted=False)
    with output.open("x",encoding="utf-8",newline="\n") as out:
        json.dump(report,out,indent=2,allow_nan=False)
        out.write("\n")


if __name__=="__main__":
    main()
