import csv
from hashlib import sha256
import io
import json
from pathlib import Path
import sys


GAIA = "b72dd0ec53e6ca2276bd60eab696a01dbc07e89194f91cc39b0e3aae366582ad"
PEAKS = "37a8f93840e386eb5afec192be00628c6110702df8d5b5498713cbc7d1bcc658"
SCI = "ee39572e01e2e1f9bcfb3e797b1354b1f81e3e5bca5d5c25cfce11c6d9879b89"
MATCH_RADIUS = 1.7
SEARCH_RADIUS = 30.0
CONTROL_ANGLES = (37, 73, 109, 151, 199, 233, 271, 307)


def checked(path,pin):
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=pin:
        raise ValueError(f"Frozen input differs: {path.name}")
    return raw


def main():
    directory, runtime, archive=map(Path,sys.argv[1:])
    sys.path.insert(0,str(runtime))
    import numpy as np
    from astropy import units as u
    from astropy.coordinates import SkyCoord
    from astropy.io.fits import getheader
    from astropy.time import Time
    from astropy.wcs import WCS

    catalog_root=archive/"BKL046-N11B-ACS-PSF-Gaia-20261203"
    catalog=list(csv.DictReader(io.StringIO(checked(catalog_root/"gaia-dr3.csv",GAIA).decode("utf-8-sig"))))
    peaks=json.loads(checked(archive/"BKL046-N11B-ACS-PSF-campione-esteso-20261203"/"riscontro.json",PEAKS))
    cut=archive/"BKL046-N11B-HST-copertura-continuo-20261203"/"hst_9419_01_acs_wfc_f550m-SCI.fits"
    checked(cut,SCI)
    ref=WCS(getheader(cut)).celestial
    epoch=Time(52969.900886100004,format="mjd",scale="utc").jyear
    objects=[]
    for row in catalog:
        if not (row["pmra"] and row["pmdec"] and row["phot_g_mean_mag"] and row["ruwe"]):
            continue
        sky=SkyCoord(float(row["ra"])*u.deg,float(row["dec"])*u.deg)
        nominal=np.asarray(ref.world_to_pixel(sky))
        if not ((nominal>=18)&(nominal<398)).all():
            continue
        dt=epoch-float(row["ref_epoch"])
        moved=sky.spherical_offsets_by(float(row["pmra"])*dt*u.mas,float(row["pmdec"])*dt*u.mas)
        actual=np.asarray(ref.world_to_pixel(moved))
        objects.append((float(row["phot_g_mean_mag"]),row["source_id"],actual))
    objects.sort(key=lambda t:(t[0],t[1]))
    coords=np.stack([entry[2] for entry in objects])
    image=np.asarray([[p["x"],p["y"]] for p in peaks["records"] if p["measures"]["01-F550M"] is not None])
    if len(coords)!=10 or len(image)!=31:
        raise ValueError("Reference point inventory changed")

    def hits(points,shift):
        d=np.linalg.norm(points[:,None,:]+shift-image[None,:,:],axis=2)
        idx=d.argmin(axis=1)
        residual=d[np.arange(len(points)),idx]
        ok=residual<=MATCH_RADIUS
        if len(set(idx[ok])) != int(ok.sum()):
            raise ValueError("Ambiguous one-to-one match")
        return ok,idx,residual

    def fit(points,train):
        seeds=(image[None,:,:]-points[train,None,:]).reshape(-1,2)
        seeds=seeds[np.linalg.norm(seeds,axis=1)<=SEARCH_RADIUS]
        best=None
        for seed in seeds:
            ok,idx,_=hits(points[train],seed)
            if not ok.any():
                continue
            shift=np.median(image[idx[ok]]-points[train][ok],axis=0)
            if np.linalg.norm(shift)>SEARCH_RADIUS:
                continue
            ok,_,residual=hits(points[train],shift)
            rank=(-int(ok.sum()),float(np.sum(residual[ok]**2)),float(np.linalg.norm(shift)),tuple(shift))
            if best is None or rank<best[0]:
                best=rank,shift
        return np.zeros(2) if best is None else best[1]

    def evaluate(points):
        order=np.arange(len(points))
        rows=[]
        for parity in (0,1):
            train,validation=order[order%2==parity],order[order%2!=parity]
            shift=fit(points,train)
            ok,idx,residual=hits(points,shift)
            rows.append(dict(trainingParity=parity,trainingMatches=int(ok[train].sum()),
                             holdoutMatches=int(ok[validation].sum()),shiftPixels=shift.tolist(),
                             heldOutMatchedIds=[objects[i][1] for i in validation if ok[i]],
                             fittedMatches=[dict(id=objects[i][1],pixel=image[idx[i]].tolist(),
                                                 residualPixels=float(residual[i])) for i in train if ok[i]]))
        agreement=float(np.linalg.norm(np.asarray(rows[0]["shiftPixels"])-rows[1]["shiftPixels"]))
        support=all(row["trainingMatches"]>=2 and row["holdoutMatches"]>=2 for row in rows) and agreement<=MATCH_RADIUS
        return dict(folds=rows,fitAgreementPixels=agreement,predeclaredGatePassed=support)

    observed=evaluate(coords)
    centroid=coords.mean(axis=0)
    controls=[]
    for angle in CONTROL_ANGLES:
        t=np.deg2rad(angle)
        mat=np.array([[np.cos(t),-np.sin(t)],[np.sin(t),np.cos(t)]])
        result=evaluate((coords-centroid)@mat.T+centroid)
        controls.append(dict(rotationDegrees=angle,**result))
    nominal=int(hits(coords,np.zeros(2))[0].sum())
    report=dict(schema="BKL046_N11B_ACS_GAIA_ABSOLUTE_SHIFT_DIAGNOSTIC_V1",
                matchesAtNominalWcs=nominal, gaiaCandidates=len(coords), f550mFitCandidates=len(image),
                matchRadiusPixels=MATCH_RADIUS,searchRadiusPixels=SEARCH_RADIUS,observed=observed,rotatedControls=controls,
                calibrationApplied=False,empiricalPsfQualified=False,nativeExecutions=0)
    with (directory/"riscontro.json").open("x",encoding="utf-8",newline="\n") as out:
        json.dump(report,out,indent=2,allow_nan=False)
        out.write("\n")


if __name__=="__main__":
    main()