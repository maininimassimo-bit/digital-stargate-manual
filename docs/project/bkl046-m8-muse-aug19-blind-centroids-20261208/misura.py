"""Find independent continuum maxima before matching Gaia in the August 19 MUSE pointing."""
import csv
from hashlib import file_digest,sha256
from io import StringIO
import json
from pathlib import Path
import sys

PIN="a26763578b7bac5532da824c159f7fe385d6ef9047956c5cb26552e4b364b721"


def read(path, expected):
    data=path.read_bytes()
    if sha256(data).hexdigest()!=expected:
        raise ValueError(f"SOURCE_PIN: {path}")
    return data


def response(np,image,valid,scale,policy):
    radius=int(np.ceil(policy["templateRadiusArcsec"]/scale))
    x=np.arange(-radius,radius+1)*scale
    size=len(x)
    maps=np.where(valid,image,np.nan)
    filtered=[]
    for sigma in policy["templateSigmasArcsec"]:
        w=np.exp(-.5*(x/sigma)**2)
        w/=w.sum()
        along=np.einsum("yxk,k->yx",np.lib.stride_tricks.sliding_window_view(maps,size,axis=1),w)
        filtered.append(np.einsum("yxk,k->yx",np.lib.stride_tricks.sliding_window_view(along,size,axis=0),w))
    result=np.full_like(image,np.nan)
    result[radius:-radius,radius:-radius]=filtered[0]-filtered[1]
    return result


def peaks(np,values,common,policy):
    safe=np.where(common,values,-np.inf)
    finite=values[common]
    if not finite.size:
        return [],dict(support=0,threshold=None,noise=None)
    middle=float(np.median(finite))
    noise=float(1.4826*np.median(np.abs(finite-middle)))
    if noise<=0:
        return [],dict(support=int(finite.size),threshold=None,noise=noise)
    cut=max(0.,middle+policy["minResponseOverRobustMad"]*noise)
    pad=policy["maximaRadiusPixels"]
    windows=np.lib.stride_tricks.sliding_window_view(np.pad(safe,pad,constant_values=-np.inf),(2*pad+1,2*pad+1))
    maxima=windows.max(axis=(-2,-1))
    found=np.argwhere(common&(values>cut)&(safe==maxima))
    assert len({float(values[y,x]) for y,x in found})==len(found)
    ranked=sorted(found.tolist(),key=lambda row:(-values[tuple(row)],row))
    return [dict(y=y,x=x,responseOverRobustMad=float((values[y,x]-middle)/noise)) for y,x in ranked], \
        dict(support=int(finite.size),threshold=cut,noise=noise)


def mutual(np,dist,radius):
    if not dist.size:
        return []
    closest_col=np.argmin(dist,axis=1)
    closest_row=np.argmin(dist,axis=0)
    return [(i,int(j),float(dist[i,j])) for i,j in enumerate(closest_col) if closest_row[j]==i and dist[i,j]<=radius]


def main(runtime,cube,gaia_path,output):
    policy=json.loads(read(Path(__file__).with_name("protocollo.json"),PIN))
    with cube.open("rb") as stream:
        assert file_digest(stream,"sha256").hexdigest()==policy["cubeSha256"]
    sys.path.insert(0,str(runtime))
    import numpy as np
    from astropy.coordinates import SkyCoord
    from astropy.io import fits
    from astropy import units as u
    from astropy.wcs import WCS

    with fits.open(cube,memmap=True) as hdus:
        meta,data,var=hdus[0].header,hdus["DATA"],hdus["STAT"]
        header=data.header
        assert meta["ARCFILE"]==policy["product"]+".fits" and meta["INSTRUME"]=="MUSE"
        assert data.shape==var.shape and header["CTYPE3"]=="AWAV"
        projection=WCS(header).celestial
        axes=np.linalg.svd(projection.pixel_scale_matrix,compute_uv=False)*3600
        assert axes[0]/axes[1]<1.01
        scale=float(np.sqrt(axes[0]*axes[1]))
        wave=header["CRVAL3"]+(np.arange(1,data.shape[0]+1)-header["CRPIX3"])*header["CD3_3"]
        maps=[]
        for lo,hi in policy["discoveryAirAngstrom"]:
            sel=(wave>=lo)&(wave<=hi)
            assert sel.sum()>=policy["minDiscoveryPlanes"]
            flux,variance=data.data[sel],var.data[sel]
            valid=np.isfinite(flux).all(axis=0)&np.isfinite(variance).all(axis=0)&(variance>0).all(axis=0)
            image=np.mean(np.where(np.isfinite(flux),flux,0),axis=0,dtype=np.float64)
            maps.append(response(np,image,valid,scale,policy))
        epoch,date=meta["MJD-OBS"],meta["DATE-OBS"]
    common=np.isfinite(maps[0])&np.isfinite(maps[1])
    (blue,bs),(red,rs)=[peaks(np,one,common,policy) for one in maps]
    positions=lambda rows: np.asarray([[row["x"],row["y"]] for row in rows],dtype=float).reshape(-1,2)
    a,b=positions(blue),positions(red)
    differences=np.linalg.norm(a[:,None,:]-b[None,:,:],axis=-1)*scale
    matched=mutual(np,differences,policy["concordanceRadiusArcsec"])
    detections=[]
    for i,j,gap in matched:
        center=(a[i]+b[j])/2
        detections.append(dict(blue=blue[i],red=red[j],centerPixel=center.tolist(),bandSeparationArcsec=gap))
    gaia=list(csv.DictReader(StringIO(read(gaia_path,policy["catalogSha256"]).decode("ascii"))))
    assert len(gaia)==len({row["source_id"] for row in gaia})
    nominal=SkyCoord([float(row["ra"]) for row in gaia],[float(row["dec"]) for row in gaia],unit="deg")
    years=(epoch-(2457388.5-2400000.5))/365.25
    motion=np.asarray([[float(row[k]) if row[k] else 0. for k in ("pmra","pmdec")] for row in gaia])
    current=nominal.spherical_offsets_by(motion[:,0]*years*u.mas,motion[:,1]*years*u.mas)
    lo,hi=policy["gaiaMagnitudeG"]
    associations=[]
    if detections:
        xy=np.array([row["centerPixel"] for row in detections])
        found=projection.pixel_to_world(*xy.T)
        dist=found[:,None].separation(current[None,:]).arcsec
        for i,j,distance in mutual(np,dist,policy["maxInitialMatchRadiusArcsec"]):
            row=gaia[j]
            magnitude=float(row["phot_g_mean_mag"])
            neighbors=current[j].separation(current).arcsec
            neighbors[j]=np.inf
            separation=float(neighbors.min())
            meets=lo<=magnitude<=hi and bool(row["pmra"] and row["pmdec"]) and separation>=policy["minGaiaIsolationArcsec"]
            offset=current[j].spherical_offsets_to(found[i])
            associations.append(dict(sourceId=row["source_id"],distanceArcsec=distance,gaiaG=magnitude,
                                     nearestGaiaArcsec=separation,eligible=meets,detected=detections[i],
                                     eastNorthArcsec=[float(value.arcsec) for value in offset]))
    matches=[row for row in associations if row["eligible"]]
    held=[]
    for row in matches:
        other=[p for p in matches if p["sourceId"]!=row["sourceId"]]
        test=dict(heldId=row["sourceId"],trainingIds=[r["sourceId"] for r in other],nominalDistanceArcsec=row["distanceArcsec"])
        if len(other)<policy["minimumOtherMatches"]:
            test["status"]="INSUFFICIENT_OTHER_MATCHES"
        else:
            offset=np.median([p["eastNorthArcsec"] for p in other],axis=0)
            remaining=float(np.linalg.norm(np.asarray(row["eastNorthArcsec"])-offset))
            passed=remaining<=policy["maxHeldShiftResidualArcsec"]
            test.update(translationEastNorthArcsec=offset.tolist(),heldResidualArcsec=remaining,
                        status="WITHIN_HELD_RADIUS" if passed else "HELD_RESIDUAL_TOO_LARGE")
        held.append(test)
    result=dict(schema="BKL046_M8_MUSE_AUG19_BLIND_ASTROMETRY_V1",protocolSha256=PIN,product=policy["product"],date=date,
                mjd=epoch,blueMaxima=blue,redMaxima=red,blueResponse=bs,redResponse=rs,concordantDetections=detections,
                candidateAssociations=associations,heldCases=held,gaiaUsedForDetection=False,
                measuredPsf=False,nativeExecutions=0,scientificClosures=0)
    with output.open("x",encoding="utf-8",newline="\n") as f:
        json.dump(result,f,indent=2,sort_keys=True,allow_nan=False)
        f.write("\n")


if __name__=="__main__":
    main(*(Path(value) for value in sys.argv[1:]))