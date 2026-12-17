"""Measure compact MUSE continuum profiles at archived Gaia target positions."""
import ast
import csv
from hashlib import file_digest,sha256
from io import StringIO
import json
from pathlib import Path
import sys

PIN="847ef88ec90baba53724aa58a87d3cca9948bf5c8a3f1a110b091c4a7e7dc420"


def read(path,pin):
    blob=path.read_bytes()
    if sha256(blob).hexdigest()!=pin:
        raise ValueError(f"SOURCE_PIN: {path.name}")
    return blob


def cuba_manifest(source):
    tree=ast.parse(source)
    (value,)=[node.value for node in tree.body if isinstance(node,ast.Assign)
              and any(isinstance(k,ast.Name) and k.id=="CUBES" for k in node.targets)]
    return ast.literal_eval(value)


def kernel_grid(np, x, y, scale, policy):
    offsets=np.array(policy["centroidGridArcsec"])
    start,end,step=policy["sigmaGridArcsec"]
    sigma=np.linspace(start,end,round((end-start)/step)+1)
    dx,dy,width=(item.ravel() for item in np.meshgrid(offsets,offsets,sigma,indexing="ij"))
    sub=(np.arange(3)+.5)/3-.5
    def projected(coordinates,center):
        r=coordinates[None,:,None]+sub[None,None,:]*scale-center[:,None,None]
        return np.exp(-.5*(r/width[:,None,None])**2).mean(axis=-1)
    columns=projected(x,dx)*projected(y,dy)
    return columns,dict(dx=dx,dy=dy,width=width,offsets=offsets,sigma=sigma)


def measure(np,image,valid,pixel,scale,policy):
    cx,cy=map(float,pixel)
    if not np.isfinite([cx,cy]).all():
        return dict(status="REJECT_NONFINITE_POSITION")
    lo,hi=policy["annulusArcsec"]
    ix,iy=round(cx),round(cy)
    padding=int(np.ceil(hi/scale))+1
    if ix-padding<0 or iy-padding<0 or ix+padding>=image.shape[1] or iy+padding>=image.shape[0]:
        return dict(status="REJECT_EDGE")
    roi=np.s_[iy-padding:iy+padding+1,ix-padding:ix+padding+1]
    xx,yy=np.meshgrid((np.arange(ix-padding,ix+padding+1)-cx)*scale,
                      (np.arange(iy-padding,iy+padding+1)-cy)*scale)
    radius=np.hypot(xx,yy)
    core=radius<=policy["fittingRadiusArcsec"]
    ann=(radius>=lo)&(radius<=hi)
    observed=valid[roi]&np.isfinite(image[roi])
    population=int(ann.sum())
    selected=ann&observed
    if not observed[core].all():
        return dict(status="REJECT_CORE_MASK")
    if selected.sum()<policy["minValidAnnulusFraction"]*population:
        return dict(status="REJECT_ANNULUS_MASK")
    values=image[roi]
    basis=np.stack((np.ones(xx.shape),xx,yy),axis=-1)
    plane,_,rank,_=np.linalg.lstsq(basis[selected],values[selected],rcond=None)
    if rank!=3:
        return dict(status="REJECT_BACKGROUND_RANK")
    residual=values-basis@plane
    ann_values=residual[selected]
    noise=float(1.4826*np.median(abs(ann_values-np.median(ann_values))))
    if noise<=0:
        return dict(status="REJECT_UNDEFINED_NOISE")
    observed_core=residual[core]
    design,details=kernel_grid(np,xx[core],yy[core],scale,policy)
    power=np.sum(design*design,axis=1)
    amplitudes=np.maximum(0,(design@observed_core)/power)
    loss=np.sum((design*amplitudes[:,None]-observed_core[None,:])**2,axis=1)
    i=int(np.argmin(loss))
    peak=float(amplitudes[i])
    dx,dy,sigma=(float(details[name][i]) for name in ("dx","dy","width"))
    shape_loss=float(np.sqrt(loss[i]/len(observed_core))/peak) if peak else None
    status="EVALUATED"
    if peak/noise<policy["minPeakOverRobustAnnulus"]:
        status="REJECT_SIGNAL"
    elif abs(dx)==max(abs(details["offsets"])) or abs(dy)==max(abs(details["offsets"])) or (
            np.hypot(dx,dy)>policy["maxCoreCentroidArcsec"]):
        status="REJECT_CENTROID_BOUND"
    elif sigma in (details["sigma"][0],details["sigma"][-1]):
        status="REJECT_WIDTH_BOUND"
    elif shape_loss is None or shape_loss>policy["maxFitRmsOverPeak"]:
        status="REJECT_GAUSSIAN_SHAPE"
    return dict(status=status, gaussianFwhmArcsec=sigma*float(np.sqrt(8*np.log(2))),
                peakOverRobustAnnulus=peak/noise,fitRmsOverPeak=shape_loss,gaiaOffsetArcsec=[dx,dy],
                corePixels=int(core.sum()),annulusValidFraction=float(selected.sum()/population))


def stable(results,policy):
    if any(row["status"]!="EVALUATED" for row in results.values()):
        return False
    widths=[row["gaussianFwhmArcsec"] for row in results.values()]
    return max(widths)-min(widths)<=policy["sidebandWidthAgreementArcsec"]


def main(runtime,cubes,gaia,reference,producer,output):
    policy=json.loads(read(Path(__file__).with_name("protocollo.json"),PIN))
    prior=json.loads(read(reference,policy["prevGaiaAttemptsSha256"]))
    catalog=list(csv.DictReader(StringIO(read(gaia,policy["gaiaSha256"]).decode("ascii"))))
    manifest=cuba_manifest(read(producer,policy["museProducerSha256"]))
    sys.path.insert(0,str(runtime))
    import numpy as np
    from astropy.coordinates import SkyCoord
    from astropy.io import fits
    from astropy.wcs import WCS
    from astropy import units as u
    candidates={row["source_id"]:row for row in catalog}
    assert len(candidates)==len(catalog)
    region=SkyCoord([float(row["ra"]) for row in catalog],[float(row["dec"]) for row in catalog],unit="deg")
    pointings={}
    for i,(name,digest) in enumerate(manifest,1):
        path=cubes/f"MUSE-{i}-6500-6650.fits"
        with path.open("rb") as stream:
            assert file_digest(stream,"sha256").hexdigest()==digest
        with fits.open(path,memmap=True) as f:
            headers, data, variance=f[0].header,f["DATA"],f["STAT"]
            header=data.header
            assert headers["ARCFILE"]==name+".fits" and headers["INSTRUME"]=="MUSE"
            assert headers["DATE-OBS"]==prior["byCube"][name]["museObservationDate"]
            assert data.shape==variance.shape and header["CTYPE3"]=="AWAV"
            projection=WCS(header).celestial
            scales=np.linalg.svd(projection.pixel_scale_matrix,compute_uv=False)*3600
            assert scales[0]/scales[1]<1.01
            scale=float(np.sqrt(scales[0]*scales[1]))
            wave=header["CRVAL3"]+(np.arange(1,data.shape[0]+1)-header["CRPIX3"])*header["CD3_3"]
            windows=[(wave>=a)&(wave<=b) for a,b in policy["continuumWindowsAirAngstrom"]]
            windows.append(windows[0]|windows[1])
            assert min(k.sum() for k in windows)>=16
            bands={}
            for label,mask in zip(("blue","red","pooled"),windows,strict=True):
                used,vars_=data.data[mask],variance.data[mask]
                valid=np.isfinite(used).all(axis=0)&np.isfinite(vars_).all(axis=0)&(vars_>0).all(axis=0)
                image=np.mean(np.where(np.isfinite(used),used,0),axis=0,dtype=np.float64)
                bands[label]=(image,valid)
            rows=[]
            for sample in prior["byCube"][name]["rows"]:
                ident=sample["sourceId"]
                found=candidates[ident]
                assert float(found["ref_epoch"])==2016. and float(found["phot_g_mean_mag"])==sample["g"]
                years=(headers["MJD-OBS"]-(2457388.5-2400000.5))/365.25
                origin=SkyCoord(float(found["ra"]),float(found["dec"]),unit="deg").spherical_offsets_by(
                    float(found["pmra"])*years*u.mas,float(found["pmdec"])*years*u.mas)
                pix=projection.world_to_pixel(origin)
                assert 0<=pix[0]<data.shape[2] and 0<=pix[1]<data.shape[1]
                tested={tag:measure(np,image,mask,pix,scale,policy) for tag,(image,mask) in bands.items()}
                controls=[]
                for off in policy["controlOffsetsEastArcsec"]:
                    blank=origin.spherical_offsets_by(off*u.arcsec,0*u.arcsec)
                    if np.any(blank.separation(region).arcsec<=policy["fittingRadiusArcsec"]):
                        controls.append(dict(offsetEastArcsec=off,status="REJECT_CATALOGUE_SOURCE"))
                        continue
                    check={tag:measure(np,image,mask,projection.world_to_pixel(blank),scale,policy)
                           for tag,(image,mask) in bands.items()}
                    usable=all(row["status"] not in ("REJECT_EDGE","REJECT_CORE_MASK","REJECT_ANNULUS_MASK",
                                                       "REJECT_BACKGROUND_RANK","REJECT_NONFINITE_POSITION",
                                                       "REJECT_UNDEFINED_NOISE") for row in check.values())
                    controls.append(dict(offsetEastArcsec=off,status="EVALUATED" if usable else "INSUFFICIENT_SUPPORT",
                                         passbands=check,stableControl=stable(check,policy)))
                rows.append(dict(sourceId=ident,previousCrossInstrumentRejections=sample["reasons"],
                                 passbands=tested,stableSource=stable(tested,policy),controls=controls))
            stars=[row for row in rows if row["stableSource"]]
            assert len({row["sourceId"] for row in rows})==len(rows)
            checked_controls=[entry for row in rows for entry in row["controls"] if entry["status"]=="EVALUATED"]
            false_controls=sum(item["stableControl"] for item in checked_controls)
            qualifies=len(stars)>=policy["minIndependentSourcesPerCube"] and len(checked_controls)>=3 and not false_controls
            pointings[name]=dict(mjd=headers["MJD-OBS"],pixelScaleArcsec=scale,sourceAttempts=len(rows),rows=rows,
                independentStableSources=len(stars),evaluatedControls=len(checked_controls),stableControls=false_controls,
                pointingCoreProfileQualified=qualifies)
    report=dict(schema="BKL046_M8_MUSE_GAIA_EMPIRICAL_CORE_V1",pointings=pointings,policySha256=PIN,
                qualifiedPointings=sum(row["pointingCoreProfileQualified"] for row in pointings.values()),
                empiricallyMatchedDiffusePsf=False, absoluteCalibrationAccepted=False,
                scientificClosures=0,nativeExecutions=0)
    with output.open("x", encoding="utf-8", newline="\n") as f:
        json.dump(report,f,indent=2,sort_keys=True,allow_nan=False)
        f.write("\n")


if __name__=="__main__":
    main(*(Path(x) for x in sys.argv[1:]))