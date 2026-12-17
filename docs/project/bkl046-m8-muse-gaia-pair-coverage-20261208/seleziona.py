"""Identify bright Gaia sources with support in two independent MUSE footprints."""
import csv
from hashlib import sha256
from io import StringIO
from itertools import combinations
import json
from pathlib import Path
import sys

PIN="2b788eedb594c03ae3a9ae3884492a41cfc2f4a6f15c722d6e556772550ba4cd"


def read(path, expected):
    data=path.read_bytes()
    if sha256(data).hexdigest()!=expected:
        raise ValueError(f"SOURCE_PIN: {path}")
    return data


def clearance(np, polygon, targets):
    edges=np.roll(polygon,-1,axis=0)-polygon
    length=np.linalg.norm(edges,axis=1)
    assert (length>0).all()
    orient=np.sign(np.sum(polygon[:,0]*np.roll(polygon[:,1],-1)-polygon[:,1]*np.roll(polygon[:,0],-1)))
    assert orient!=0
    delta=targets[:,None,:]-polygon[None,:,:]
    distance=orient*(edges[None,:,0]*delta[:,:,1]-edges[None,:,1]*delta[:,:,0])/length
    return np.min(distance,axis=1)


def main(runtime,archive,catalog,older,newer,output):
    policy=json.loads(read(Path(__file__).with_name("protocollo.json"),PIN))
    products=list(csv.DictReader(StringIO(read(archive,policy["archiveCsvSha256"]).decode("utf-8-sig"))))
    gaia=list(csv.DictReader(StringIO(read(catalog,policy["catalogSha256"]).decode("ascii"))))
    old=json.loads(read(older,policy["olderAttemptsSha256"]))
    new=json.loads(read(newer,policy["newerSelectionSha256"]))
    previously={row["sourceId"] for item in old["byCube"].values() for row in item["rows"]}
    previously.update(row["sourceId"] for item in new["pointings"].values() for row in item["rows"] if row["selected"])
    assert len({row["dp_id"] for row in products})==len(products)==9
    assert len({row["source_id"] for row in gaia})==len(gaia)
    sys.path.insert(0,str(runtime))
    import numpy as np
    from astropy.coordinates import SkyCoord
    from astropy import units as u
    from astropy.wcs import WCS

    projection=WCS(naxis=2)
    projection.wcs.crval=policy["projectionCenterDegrees"]
    projection.wcs.crpix=[1.,1.]
    projection.wcs.cdelt=[1/3600,1/3600]
    projection.wcs.ctype=["RA---TAN","DEC--TAN"]
    positions=SkyCoord([float(row["ra"]) for row in gaia],[float(row["dec"]) for row in gaia],unit="deg")
    min_g,max_g=policy["magnitudeG"]
    known_motion=np.array([bool(row["pmra"] and row["pmdec"]) for row in gaia])
    candidates=np.array([i for i,row in enumerate(gaia) if known_motion[i] and min_g<=float(row["phot_g_mean_mag"])<=max_g])
    motions=np.array([[float(row[key]) if row[key] else 0. for key in ("pmra","pmdec")] for row in gaia])
    for i in candidates:
        assert float(gaia[i]["ref_epoch"])==2016.
    info=[]
    for product in products:
        flag,system,*raw=product["s_region"].split()
        assert flag=="POLYGON" and system=="J2000"
        poly=np.asarray(raw,dtype=float).reshape(-1,2)
        assert len(poly)==4 and product["obs_collection"]=="MUSE"
        vertices=np.column_stack(projection.world_to_pixel(SkyCoord(poly[:,0],poly[:,1],unit="deg")))
        center=vertices.mean(axis=0).reshape(1,2)
        assert clearance(np,vertices,center)[0]>0
        start,end=float(product["t_min"]),float(product["t_max"])
        years=((start+end)/2-(2457388.5-2400000.5))/365.25
        current=positions.spherical_offsets_by(motions[:,0]*years*u.mas,motions[:,1]*years*u.mas)
        points=np.column_stack(projection.world_to_pixel(current[candidates]))
        margin=clearance(np,vertices,points)
        selection={}
        for local in np.flatnonzero(margin>=0):
            i=candidates[local]
            distances=current[i].separation(current).arcsec
            distances[i]=np.inf
            close=float(np.min(distances))
            if close>=policy["minimumGaiaIsolationArcsec"]:
                selection[gaia[i]["source_id"]]=dict(edgeArcsec=float(margin[local]),nearestGaiaArcsec=close)
        info.append(dict(product=product["dp_id"],observation=product["obs_id"],time=[start,end],selection=selection))

    pairs=[]
    for left,right in combinations(info,2):
        if left["observation"]==right["observation"]:
            continue
        if not (left["time"][1]<right["time"][0] or right["time"][1]<left["time"][0]):
            continue
        geometry=[]
        for sid in sorted(left["selection"].keys() & right["selection"].keys()):
            a,b=left["selection"][sid],right["selection"][sid]
            geometry.append(dict(sourceId=sid,priorSource=sid in previously,left=a,right=b))
        selected=[row for row in geometry
                  if min(row["left"]["edgeArcsec"],row["right"]["edgeArcsec"])>=policy["minimumNominalEdgeClearanceArcsec"]
                  and not row["priorSource"]]
        counts=[dict(edgeMarginArcsec=margin,all=sum(min(row["left"]["edgeArcsec"],row["right"]["edgeArcsec"])>=margin for row in geometry),
                    previouslyUnselected=sum(min(row["left"]["edgeArcsec"],row["right"]["edgeArcsec"])>=margin and not row["priorSource"]
                                             for row in geometry)) for margin in policy["comparisonMarginsArcsec"]]
        pairs.append(dict(left=left["product"],right=right["product"],coverage=counts,geometry=geometry,
                          selectedNewIds=[row["sourceId"] for row in selected],
                          prioritized=len(selected)>=policy["minimumSourcesToPrioritizePair"]))
    result=dict(schema="BKL046_M8_MUSE_GAIA_PAIR_GEOMETRY_V1",protocolSha256=PIN,productCount=len(info),pairs=pairs,
                qualifiedDataSupport=False,scienceImagesRead=False,scientificClosures=0,nativeExecutions=0)
    with output.open("x",encoding="utf-8",newline="\n") as f:
        json.dump(result,f,indent=2,sort_keys=True,allow_nan=False)
        f.write("\n")


if __name__=="__main__":
    main(*(Path(value) for value in sys.argv[1:]))