from hashlib import file_digest,sha256
import json
from pathlib import Path
import sys


def checked(path,pin):
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=pin:
        raise ValueError(f"Frozen input differs: {path.name}")
    return raw


def main():
    directory,runtime,support,archive=map(Path,sys.argv[1:])
    sys.path.insert(0,str(support))
    sys.path.insert(0,str(runtime))
    import numpy as np
    from astropy import units as u
    from astropy.coordinates import SkyCoord
    from astropy.io import fits
    from astropy.wcs import NoConvergence,WCS
    from scipy.ndimage import gaussian_filter,map_coordinates

    dqroot=archive/"BKL046-N11B-ACS-PSF-DQ-20261203"
    manifest=json.loads(checked(dqroot/"acquisizione.json","a66a8e470d4a771faba4e5306c8c684994f6de2435550fe37e4d418618469bfd"))
    fiber_root=archive/"BKL046-N11B-spettroscopia-riferimento-20261203"
    spec=fiber_root/"t30-giraffe.fits"
    checked(spec,"859eed2f05cd5725760cce59b277f366d45023fe5de3d952bd09420d44fac4a4")
    ph=fits.getheader(spec,0)
    fiber=SkyCoord(ph["RA"]*u.deg,ph["DEC"]*u.deg)
    diameter=float(fits.getheader(spec,1)["APERTURE"]*3600)
    scale=.05
    ay,ax=np.mgrid[-13:14,-13:14]*scale
    use=np.hypot(ax,ay)<=diameter/2
    yy,xx=np.mgrid[-6:7,-6:7]
    science_center=SkyCoord(74.2*u.deg,-66.405*u.deg)
    extra=fiber.spherical_offsets_to(science_center)
    offsets=np.concatenate([np.column_stack([xx.ravel(),yy.ravel()]),
                            [[extra[0].arcsec,extra[1].arcsec]]],axis=0)
    east=offsets[:,0,None]+ax[use][None,:]
    north=offsets[:,1,None]+ay[use][None,:]
    coords=fiber.spherical_offsets_by(east*u.arcsec,north*u.arcsec).flatten()
    inputs=[p for p in manifest["products"] if p["band"] in ("f658n","f660n")]
    if len(inputs)!=8:
        raise ValueError("Unexpected FLC inventory")

    mosaic_root=archive/"BKL046-N11B-HST-copertura-continuo-20261203"
    acquisition=json.loads(checked(mosaic_root/"acquisizione.json","1c6f22073eb77e8f171debc524366f69d71c330a2b1d657e61966c72505b2405"))
    old={}
    for name in sorted({p["combined"] for p in inputs}):
        path=mosaic_root/name
        expected=next(row for row in acquisition if row["name"]==name)
        with path.open("rb") as stream:
            digest=file_digest(stream,"sha256").hexdigest()
        if path.stat().st_size!=expected["bytes"] or digest!=expected["sha256"]:
            raise ValueError(f"Original mosaic differs: {name}")
        with fits.open(path,memmap=True) as hd:
            for row in hd["HDRTAB"].data:
                key=str(row["ROOTNAME"]).strip().lower()
                value=float(row["MDRIZSKY"])
                if key in old and old[key]["mdrizsky"]!=value:
                    raise ValueError("Different chip sky metadata within one exposure")
                old[key]=dict(mdrizsky=value,calVersion=str(row["CAL_VER"]).strip())

    science={}
    meta={}
    seeing_choices=(1.,)
    for p in inputs:
        name=p["name"]
        path=dqroot/"flc"/name
        with path.open("rb") as stream:
            digest=file_digest(stream,"sha256").hexdigest()
        if path.stat().st_size!=p["byteLength"] or digest!=p["sha256"]:
            raise ValueError(f"Calibrated exposure differs: {name}")
        with fits.open(path,memmap=True,do_not_scale_image_data=True) as hd:
            ph=hd[0].header
            candidates=[]
            for chip in (1,2):
                sci,dq=hd["SCI",chip],hd["DQ",chip]
                wcs=WCS(sci.header,hd).celestial
                try:
                    px,py=map(float,wcs.world_to_pixel(fiber))
                except NoConvergence:
                    continue
                x,y=round(px),round(py)
                if 24<=x<sci.header["NAXIS1"]-24 and 24<=y<sci.header["NAXIS2"]-24:
                    candidates.append((chip,x,y,wcs,sci,dq,px,py))
            if len(candidates)!=1:
                raise ValueError(f"Fiber not sufficiently covered by one chip: {name}")
            chip,x,y,wcs,sci,dq,px,py=candidates[0]
            x0=max(0,x-400)
            x1=min(sci.header["NAXIS1"],x+401)
            y0=max(0,y-400)
            y1=min(sci.header["NAXIS2"],y+401)
            cut=(slice(y0,y1),slice(x0,x1))
            value=np.asarray(sci.section[cut],dtype=float)*sci.header.get("BSCALE",1)+sci.header.get("BZERO",0)
            flags=np.asarray(dq.section[cut],dtype=np.int64)*dq.header.get("BSCALE",1)+dq.header.get("BZERO",0)
            if value.shape!=(y1-y0,x1-x0) or flags.shape!=value.shape or sci.header["BUNIT"].strip().upper()!="ELECTRONS":
                raise ValueError("Unusable detector units or coverage")
            at=wcs.pixel_to_world(px,py)
            dx,dy=(at.spherical_offsets_to(wcs.pixel_to_world(px+1,py)),
                   at.spherical_offsets_to(wcs.pixel_to_world(px,py+1)))
            matrix=np.asarray([[dx[0].arcsec,dy[0].arcsec],[dx[1].arcsec,dy[1].arcsec]])
            area=abs(np.linalg.det(matrix))
            if not (.035**2<area<.065**2):
                raise ValueError("Unexpected ACS WFC plate scale")
            flam=float(sci.header.get("PHOTFLAM",ph.get("PHOTFLAM")))
            converter=flam/float(ph["EXPTIME"]*area)
            nx,ny=wcs.world_to_pixel(coords)
            loc=[ny-y0,nx-x0]
            good=np.isfinite(value)&(flags==0)
            for seeing in seeing_choices:
                sigma=seeing/2.354820045/np.linalg.norm(matrix,axis=0)[::-1]
                denominator=gaussian_filter(good.astype(float),sigma,mode="constant",truncate=5.)
                smooth=gaussian_filter(np.where(good,value,0),sigma,mode="constant",truncate=5.)
                filtered=np.divide(smooth,denominator,out=np.full_like(smooth,np.nan),where=denominator>0)*converter
                support=map_coordinates(denominator,loc,order=1,mode="constant",cval=0,prefilter=False)
                intensities=map_coordinates(filtered,loc,order=1,mode="constant",cval=np.nan,prefilter=False)
                science[name,seeing]=(intensities.reshape(east.shape),support.reshape(east.shape))
            meta[name]=dict(visit=p["visit"],filter=p["band"],exposureSeconds=float(ph["EXPTIME"]),chip=chip,
                            photflam=flam,detectorAreaArcsec2=float(area),newCalVersion=ph["CAL_VER"],
                            oldHlaProvenance=old[name.split("_")[0]])

    names=[p["name"] for p in inputs]
    seeing=seeing_choices[0]
    values=np.stack([science[name,seeing][0] for name in names])
    support=np.stack([science[name,seeing][1] for name in names])
    rows=[]
    for i,offset in enumerate(offsets):
        patch=values[:,i,:]
        covered=(support[:,i,:]>=.95).all(axis=0)&np.isfinite(patch).all(axis=0)
        data=None
        if covered.mean()>=.8:
            numbers={name:float(item[covered].mean()) for name,item in zip(names,patch,strict=True)}
            visits={band:{visit:float(np.mean([numbers[name] for name in names
                        if meta[name]["filter"]==band and meta[name]["visit"]==visit]))
                        for visit in ("01","02")} for band in ("f658n","f660n")}
            ratios={band:(pair["02"]/pair["01"] if pair["01"]>0 else None) for band,pair in visits.items()}
            data=dict(byVisit=visits,ratio02Over01=ratios,perExposure=numbers)
        rows.append(dict(offsetEastNorthArcsec=offset.tolist(),isMainScienceCenter=i==len(offsets)-1,
                         coverage=float(covered.mean()),data=data))
    grid_rows=[row for row in rows if not row["isMainScienceCenter"] and row["data"]]
    if len(grid_rows)<80:
        raise ValueError(f"Spatial coverage below threshold: {len(grid_rows)}")

    quadrants=np.asarray([2*(row["offsetEastNorthArcsec"][0]>=0)+(row["offsetEastNorthArcsec"][1]>=0)
                          for row in grid_rows])
    models=[]
    for band in ("f658n","f660n"):
        obs=np.asarray([[row["data"]["byVisit"][band][v] for v in ("01","02")] for row in grid_rows])
        unit=float(np.median(obs[:,0]))
        x,y=(obs/unit).T
        for holdout in range(4):
            training=quadrants!=holdout
            held=~training
            if min(training.sum(),held.sum())<8:
                raise ValueError("Too few positions in a quadrant")
            for model in ("noChange","additive","scale","affine"):
                if model=="noChange":
                    m,b=1.,0.
                elif model=="additive":
                    m,b=1.,float(np.mean(y[training]-x[training]))
                elif model=="scale":
                    m,b=float(np.sum(x[training]*y[training])/np.sum(x[training]**2)),0.
                else:
                    m,b=np.linalg.lstsq(np.column_stack([x[training],np.ones(training.sum())]),
                                        y[training],rcond=None)[0]
                residual=y[held]-(m*x[held]+b)
                models.append(dict(filter=band,heldOutQuadrant=holdout,model=model,scale=float(m),
                                   offsetInVisit01MedianUnits=float(b),heldOutCount=int(held.sum()),
                                   heldOutRmsInVisit01MedianUnits=float(np.sqrt(np.mean(residual**2)))))
    result=dict(schema="BKL046_N11B_F660N_FLC_SPATIAL_DIAGNOSTIC_V1",fiberDiameterArcsec=diameter,
                gaussianSeeingAdded=seeing,gridRowsWithCommonSupport=len(grid_rows),exposures=meta,
                heldOutModels=models,rows=rows,calibrationOriginEstablished=False,nativeExecutions=0)
    with (directory/"riscontro.json").open("x",encoding="utf-8",newline="\n") as out:
        json.dump(result,out,indent=2,allow_nan=False)
        out.write("\n")


if __name__=="__main__":
    main()