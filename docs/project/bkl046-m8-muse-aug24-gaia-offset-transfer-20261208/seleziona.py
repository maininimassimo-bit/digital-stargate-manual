"""Freeze an Aug-24 pointing offset and choose disjoint Gaia sources without their flux."""
import csv
from hashlib import file_digest,sha256
from io import StringIO
import json
from pathlib import Path
from statistics import mean
import sys

PIN="cf7d4caf366b34d3c6437c2def538c33af1e772d7040fe483fd5a2cb2f7f2002"


def read(path, expected):
    data=path.read_bytes()
    if sha256(data).hexdigest()!=expected:
        raise ValueError(f"SOURCE_PIN: {path}")
    return data


def main(runtime,parent,archive,prior,older,newer,output):
    policy=json.loads(read(Path(__file__).with_name("protocollo.json"),PIN))
    gaia=list(csv.DictReader(StringIO(read(parent/"sorgenti"/"gaia.csv",policy["catalogSha256"]).decode("ascii"))))
    products=list(csv.DictReader(StringIO(read(archive,policy["archiveCsvSha256"]).decode("utf-8-sig"))))
    previous=json.loads(read(prior/"riscontro.json",policy["earlierPairReportSha256"]))
    old=json.loads(read(older,policy["excludedOlderIdsReportSha256"]))
    new=json.loads(read(newer,policy["excludedNewerIdsReportSha256"]))
    previous_ids={row["sourceId"] for item in old["byCube"].values() for row in item["rows"]}
    previous_ids.update(row["sourceId"] for item in new["pointings"].values() for row in item["rows"] if row["selected"])
    product=policy["product"]
    (record,)=[row for row in products if row["dp_id"]==product]
    epoch=float(record["t_min"])
    target=[entry for pair in previous["pairs"] for entry in pair["exposures"] if entry["product"]==product]
    assert len(target)==2 and all(abs(entry["mjd"]-epoch)<1e-6 for entry in target)
    previous_ids.update(entry["sourceId"] for entry in target)
    sys.path.insert(0,str(runtime))
    import numpy as np
    from astropy.coordinates import SkyCoord
    from astropy.io import fits
    from astropy import units as u
    from astropy.wcs import WCS

    years=(epoch-(2457388.5-2400000.5))/365.25
    nominal=SkyCoord([float(row["ra"]) for row in gaia],[float(row["dec"]) for row in gaia],unit="deg")
    motion=np.array([[float(row[k]) if row[k] else 0. for k in ("pmra","pmdec")] for row in gaia])
    now=nominal.spherical_offsets_by(motion[:,0]*years*u.mas,motion[:,1]*years*u.mas)
    indices={row["source_id"]:i for i,row in enumerate(gaia)}
    derived=[]
    for leaf,expected,entry in zip(("bordo-b.fits","ampio-b.fits"),policy["derivationCutoutSha256"],target,strict=True):
        i=indices[entry["sourceId"]]
        assert float(gaia[i]["ref_epoch"])==2016.
        file=prior/leaf
        with file.open("rb") as stream:
            assert file_digest(stream,"sha256").hexdigest()==expected
        with fits.open(file,memmap=True) as hdus:
            assert hdus[0].header["ARCFILE"]==product+".fits"
            wcs=WCS(hdus["DATA"].header).celestial
        scale=float(np.sqrt(abs(np.linalg.det(wcs.pixel_scale_matrix)))*3600)
        assert np.isclose(scale,0.2,rtol=0.01)
        anchor=now[i]
        px,py=wcs.world_to_pixel(anchor)
        dx,dy=entry["profiles"]["held"]["gaiaOffsetArcsec"]
        measured=wcs.pixel_to_world(px+dx/scale,py+dy/scale)
        east,north=anchor.spherical_offsets_to(measured)
        derived.append(dict(sourceId=entry["sourceId"],eastNorthArcsec=[float(east.arcsec),float(north.arcsec)]))
    fixed=[mean(axis) for axis in zip(*(row["eastNorthArcsec"] for row in derived),strict=True)]

    plane=WCS(naxis=2)
    plane.wcs.crval=[float(record["s_ra"]),float(record["s_dec"])]
    plane.wcs.crpix=[1.,1.]
    plane.wcs.cdelt=[1/3600,1/3600]
    plane.wcs.ctype=["RA---TAN","DEC--TAN"]
    shape,system,*raw=record["s_region"].split()
    assert shape=="POLYGON" and system=="J2000"
    vertices=np.array(raw,dtype=float).reshape(-1,2)
    polygon=np.column_stack(plane.world_to_pixel(SkyCoord(vertices[:,0],vertices[:,1],unit="deg")))
    edges=np.roll(polygon,-1,axis=0)-polygon
    length=np.linalg.norm(edges,axis=1)
    orient=np.sign(np.sum(polygon[:,0]*np.roll(polygon[:,1],-1)-polygon[:,1]*np.roll(polygon[:,0],-1)))
    assert orient!=0 and (length>0).all()
    points=np.column_stack(plane.world_to_pixel(now))
    delta=points[:,None,:]-polygon[None,:,:]
    clearance=(orient*(edges[None,:,0]*delta[:,:,1]-edges[None,:,1]*delta[:,:,0])/length).min(axis=1)
    low,high=policy["gaiaMagnitudeG"]
    eligible=[]
    for i in np.flatnonzero(clearance>=policy["selectionMinimumEdgeArcsec"]):
        source=gaia[i]
        sid=source["source_id"]
        magnitude=float(source["phot_g_mean_mag"])
        if sid in previous_ids or not low<=magnitude<=high or not (source["pmra"] and source["pmdec"]):
            continue
        assert float(source["ref_epoch"])==2016.
        distances=now[i].separation(now).arcsec
        distances[i]=np.inf
        nearest=float(distances.min())
        if nearest>=policy["selectionMinimumIsolationArcsec"]:
            eligible.append(dict(sourceId=sid,gaiaG=magnitude,raDeg=float(now[i].ra.deg),decDeg=float(now[i].dec.deg),
                                 nearestGaiaArcsec=nearest,edgeArcsec=float(clearance[i])))
    eligible.sort(key=lambda row:(row["gaiaG"],row["sourceId"]))
    chosen=eligible[:policy["maximumHeldSources"]]
    result=dict(schema="BKL046_M8_MUSE_AUG24_OFFSET_FROZEN_V1",protocolSha256=PIN,product=product,epochMjd=epoch,
                fixedEastNorthArcsec=fixed,derived=derived,eligible=eligible,chosen=chosen,
                heldImageRead=False,cutoutRadiusArcsec=policy["cutoutRadiusArcsec"])
    with output.open("x",encoding="utf-8",newline="\n") as f:
        json.dump(result,f,indent=2,sort_keys=True,allow_nan=False)
        f.write("\n")


if __name__=="__main__":
    main(*(Path(value) for value in sys.argv[1:]))