"""Freeze disjoint Gaia source IDs from MUSE geometry, without reading image flux."""
import csv
from hashlib import file_digest,sha256
from io import StringIO
import json
from pathlib import Path
import sys

PIN="ccb4fbbac2ecda6b8f5a727c93ca9a81177fb73cbd9f7b5f54aecc6ae81763ee"


def read(path,pin):
    blob=path.read_bytes()
    if sha256(blob).hexdigest()!=pin:
        raise ValueError(f"SOURCE_PIN: {path.name}")
    return blob


def main(runtime,cubes,gaia,reference,producer,parent,output):
    policy=json.loads(read(Path(__file__).with_name("protocollo.json"),PIN))
    parent_policy=json.loads(read(parent/"protocollo.json",policy["parentProtocolSha256"]))
    parent_code=read(parent/"misura.py",policy["parentCodeSha256"])
    context=dict(__file__=str(parent/"misura.py"),__name__="m8_pinned_parent")
    exec(compile(parent_code,context["__file__"],"exec"),context)
    known=json.loads(read(reference,policy["previousAttemptSha256"]))
    parent_result=json.loads(read(parent/"riscontro.json",policy["parentResultSha256"]))
    previous={row["sourceId"] for field in known["byCube"].values() for row in field["rows"]}
    assert previous=={row["sourceId"] for field in parent_result["pointings"].values() for row in field["rows"]}
    catalog=list(csv.DictReader(StringIO(read(gaia,policy["gaiaSha256"]).decode("ascii"))))
    manifest=context["cuba_manifest"](read(producer,policy["producerSha256"]))
    sys.path.insert(0,str(runtime))
    import numpy as np
    from astropy.coordinates import SkyCoord
    from astropy.io import fits
    from astropy.wcs import WCS
    from astropy import units as u

    ids=np.array([row["source_id"] for row in catalog])
    assert len(set(ids))==len(ids)
    pos=SkyCoord([float(row["ra"]) for row in catalog],[float(row["dec"]) for row in catalog],unit="deg")
    mag=np.array([float(row["phot_g_mean_mag"]) for row in catalog])
    motion=np.array([(float(row["pmra"] or "nan"),float(row["pmdec"] or "nan")) for row in catalog])
    motion_known=np.isfinite(motion).all(axis=1)&np.array([float(row["ref_epoch"])==2016. for row in catalog])
    included=(mag>=policy["gMagnitudeRange"][0])&(mag<policy["gMagnitudeRange"][1])&motion_known
    seen=np.isin(ids,list(previous))
    valid_motion=np.where(motion_known[:,None],motion,0.)
    pointings={}
    for i,(name,digest) in enumerate(manifest,1):
        path=cubes/f"MUSE-{i}-6500-6650.fits"
        with path.open("rb") as stream:
            assert file_digest(stream,"sha256").hexdigest()==digest
        with fits.open(path,memmap=True) as f:
            headers, ext=f[0].header,f["DATA"]
            assert headers["ARCFILE"]==name+".fits" and headers["INSTRUME"]=="MUSE"
            date=headers["DATE-OBS"]
            assert date==known["byCube"][name]["museObservationDate"]
            wcs=WCS(ext.header).celestial
            scales=np.linalg.svd(wcs.pixel_scale_matrix,compute_uv=False)*3600
            assert scales[0]/scales[1]<1.01
            scale=float(np.sqrt(scales[0]*scales[1]))
            years=(headers["MJD-OBS"]-(2457388.5-2400000.5))/365.25
            moving=pos.spherical_offsets_by(valid_motion[:,0]*years*u.mas,valid_motion[:,1]*years*u.mas)
            x,y=wcs.world_to_pixel(moving)
            inside=np.isfinite(x)&np.isfinite(y)&(0<=x)&(0<=y)&(x<ext.shape[2])&(y<ext.shape[1])
            pad=int(np.ceil(parent_policy["annulusArcsec"][1]/scale))+1
            inset=(np.rint(x)>=pad)&(np.rint(y)>=pad)&(np.rint(x)+pad<ext.shape[2])&(np.rint(y)+pad<ext.shape[1])
            possible=inside&included&(~seen)&inset
            rows=[]
            for j in np.flatnonzero(possible):
                separations=moving[j].separation(moving).arcsec
                separations[j]=np.inf
                nearest=float(separations.min())
                rows.append(dict(sourceId=str(ids[j]),g=float(mag[j]),catalogueNearestArcsec=nearest,
                                 selected=nearest>=policy["isolationArcsec"]))
            rows.sort(key=lambda row:row["sourceId"])
            pointings[name]=dict(mjd=headers["MJD-OBS"],museObservationDate=date,inside=int(inside.sum()),
                                  brightnessMotionQualified=int((inside&included).sum()),
                                  removedPreviousIds=int((inside&included&seen).sum()),
                                  removedEdge=int((inside&included&~seen&~inset).sum()),
                                  afterGeometry=len(rows),selected=sum(row["selected"] for row in rows),rows=rows)
    report=dict(schema="BKL046_M8_MUSE_NEW_GAIA_COHORT_GEOMETRY_V1",pointings=pointings,protocolSha256=PIN,
                imageFluxReadForSelection=False,reusedPreviousSourceIds=False,
                scientificClosures=0,nativeExecutions=0)
    with output.open("x", encoding="utf-8", newline="\n") as f:
        json.dump(report,f,indent=2,sort_keys=True,allow_nan=False)
        f.write("\n")


if __name__=="__main__":
    main(*(Path(x) for x in sys.argv[1:]))