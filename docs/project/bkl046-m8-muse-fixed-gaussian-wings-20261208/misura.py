"""Compare wings against an independently frozen compact MUSE Gaussian model."""
import csv
from hashlib import file_digest,sha256
from io import StringIO
import json
from pathlib import Path
import sys

PIN = "9e06430228fc99c8be72034f4a919628c41fc415b4493fed97e3fb1c82af9ab7"


def read(path, expected):
    data = path.read_bytes()
    if sha256(data).hexdigest() != expected:
        raise ValueError(f"SOURCE_PIN: {path}")
    return data


def extract(np, image, valid, position, scale, frozen, policy):
    dx,dy = frozen["gaiaOffsetArcsec"]
    x,y = np.asarray(position, dtype=float) + np.array([dx,dy])/scale
    ix,iy = round(x),round(y)
    outer = policy["backgroundAnnulusArcsec"][1]
    margin = int(np.ceil(outer/scale)) + 1
    if ix-margin < 0 or ix+margin >= image.shape[1] or iy-margin < 0 or iy+margin >= image.shape[0]:
        return dict(status="EDGE")
    roi = np.s_[iy-margin:iy+margin+1,ix-margin:ix+margin+1]
    xx,yy = np.meshgrid((np.arange(ix-margin,ix+margin+1)-x)*scale,
                        (np.arange(iy-margin,iy+margin+1)-y)*scale)
    observed = valid[roi]
    sub = (np.arange(policy["subpixelGrid"])+.5)/policy["subpixelGrid"]-.5
    radii2 = (xx[...,None,None]+sub[None,None,:,None]*scale)**2 + (yy[...,None,None]+sub[None,None,None,:]*scale)**2
    rings = policy["wingAnnuliArcsec"]
    borders = [policy["coreRadiusArcsec"], *(upper for _,upper in rings)]
    discs = np.stack([(radii2 <= limit**2).mean(axis=(-2,-1)) for limit in borders])
    fractions = np.concatenate((discs[:1],np.diff(discs,axis=0)))
    if not observed[discs[-1] > 0].all():
        return dict(status="MASKED_STAR_APERTURE")
    ann_min,ann_max = policy["backgroundAnnulusArcsec"]
    radius = np.hypot(xx,yy)
    annulus = (radius >= ann_min)&(radius <= ann_max)
    fit = annulus&observed
    if fit.sum() < policy["minimumBackgroundFraction"]*annulus.sum():
        return dict(status="MASKED_BACKGROUND")
    basis = np.stack((np.ones(xx.shape),xx,yy),axis=-1)
    values = image[roi]
    plane,_,rank,_ = np.linalg.lstsq(basis[fit],values[fit],rcond=None)
    if rank != 3:
        return dict(status="BACKGROUND_RANK")
    background_subtracted = np.where(observed,values-basis@plane,0)
    sigma = frozen["gaussianFwhmArcsec"]/np.sqrt(8*np.log(2))
    gaussian = np.exp(-radii2/(2*sigma**2)).mean(axis=(-2,-1))
    w = fractions[0]
    amplitude = np.sum(w*gaussian*background_subtracted)/np.sum(w*gaussian**2)
    measured = np.sum(fractions*background_subtracted,axis=(1,2))
    model = np.sum(fractions*gaussian*amplitude,axis=(1,2))
    return dict(status="EVALUATED", modelCoreFlux=float(model[0]), modelWingFlux=list(map(float,model[1:])),
                measuredCoreFlux=float(measured[0]), measuredWingFlux=list(map(float,measured[1:])),
                residualWingFlux=list(map(float,measured[1:]-model[1:])),
                backgroundValidFraction=float(fit.sum()/annulus.sum()))


def main(runtime,cube,catalog_path,held_path,output):
    policy = json.loads(read(Path(__file__).with_name("protocollo.json"),PIN))
    held = json.loads(read(held_path,policy["heldReportSha256"]))
    assert held["product"] == policy["product"] and held["heldSpectralCriterionMet"]
    with cube.open("rb") as stream:
        assert file_digest(stream,"sha256").hexdigest() == policy["cubeSha256"]
    sources = {row["source_id"]:row for row in csv.DictReader(StringIO(read(catalog_path,policy["gaiaSha256"]).decode("ascii")))}
    sys.path.insert(0,str(runtime))
    import numpy as np
    from astropy.coordinates import SkyCoord
    from astropy.io import fits
    from astropy import units as u
    from astropy.wcs import WCS

    with fits.open(cube,memmap=True) as hdus:
        meta,data,variance=hdus[0].header,hdus["DATA"],hdus["STAT"]
        header=data.header
        assert meta["ARCFILE"] == policy["product"]+".fits" and meta["INSTRUME"] == "MUSE"
        assert data.shape == variance.shape and header["CTYPE3"] == "AWAV"
        wave=header["CRVAL3"]+(np.arange(1,data.shape[0]+1)-header["CRPIX3"])*header["CD3_3"]
        planes=np.isin(wave,held["heldWavelengthsAirAngstrom"])
        assert wave[planes].tolist()==held["heldWavelengthsAirAngstrom"]
        used,variance=data.data[planes],variance.data[planes]
        valid=np.isfinite(used).all(axis=0)&np.isfinite(variance).all(axis=0)&(variance>0).all(axis=0)
        image=np.mean(np.where(np.isfinite(used),used,0),axis=0,dtype=np.float64)
        projection=WCS(header).celestial
        axes=np.linalg.svd(projection.pixel_scale_matrix,compute_uv=False)*3600
        assert axes[0]/axes[1]<1.01
        scale=float(np.sqrt(axes[0]*axes[1]))
        years=(meta["MJD-OBS"]-(2457388.5-2400000.5))/365.25

    results=[]
    for row in held["rows"]:
        if not row["agreesWithPrior"]:
            results.append(dict(sourceId=row["sourceId"],status="PRIOR_CORE_NOT_REPRODUCED"))
            continue
        frozen=row["priorPooled"]
        source=sources[row["sourceId"]]
        assert float(source["ref_epoch"])==2016.
        nominal=SkyCoord(float(source["ra"]),float(source["dec"]),unit="deg").spherical_offsets_by(
            float(source["pmra"])*years*u.mas,float(source["pmdec"])*years*u.mas)
        east,north=held["fixedOffsetEastNorthArcsec"]
        center=nominal.spherical_offsets_by(east*u.arcsec,north*u.arcsec)
        star=extract(np,image,valid,projection.world_to_pixel(center),scale,frozen,policy)
        if star["status"]=="EVALUATED":
            assert star["modelCoreFlux"]>0
            star["wingResidualPerStarModelCore"]=[value/star["modelCoreFlux"] for value in star["residualWingFlux"]]
        controls=[]
        for entry in row["controls"]:
            offset=entry["offsetEastArcsec"]
            if entry["status"]!="EVALUATED":
                controls.append(dict(offsetEastArcsec=offset,status="PRIOR_CONTROL_NOT_EVALUATED"))
                continue
            offset_center=center.spherical_offsets_by(offset*u.arcsec,0*u.arcsec)
            control=extract(np,image,valid,projection.world_to_pixel(offset_center),scale,frozen,policy)
            if control["status"]=="EVALUATED" and star["status"]=="EVALUATED":
                control["wingResidualPerStarModelCore"]=[value/star["modelCoreFlux"] for value in control["residualWingFlux"]]
            controls.append(dict(control,offsetEastArcsec=offset))
        results.append(dict(star,sourceId=row["sourceId"],controls=controls))
    result=dict(schema="BKL046_M8_MUSE_FIXED_GAUSSIAN_WINGS_V1",protocolSha256=PIN,product=policy["product"],
                rows=results,heldChannels=int(planes.sum()),exposureIndependent=False,diffusePsfVerified=False,
                scientificClosures=0,nativeExecutions=0)
    with output.open("x",encoding="utf-8",newline="\n") as stream:
        json.dump(result,stream,indent=2,sort_keys=True,allow_nan=False)
        stream.write("\n")


if __name__=="__main__":
    main(*(Path(value) for value in sys.argv[1:]))