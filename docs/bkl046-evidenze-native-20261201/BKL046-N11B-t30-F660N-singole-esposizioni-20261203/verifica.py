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
    ay,ax=np.mgrid[-45:46,-45:46]*scale
    rad=np.hypot(ax,ay)
    mask_on=rad<=diameter/2
    mask_off=(rad>=1.40)&(rad<=2.10)
    used=mask_on|mask_off
    on,off=mask_on[used],mask_off[used]
    coords=fiber.spherical_offsets_by(ax[used]*u.arcsec,ay[used]*u.arcsec)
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
    seeing_choices=(.6,1.,1.4)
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
                if 96<=x<sci.header["NAXIS1"]-96 and 96<=y<sci.header["NAXIS2"]-96:
                    candidates.append((chip,x,y,wcs,sci,dq,px,py))
            if len(candidates)!=1:
                raise ValueError(f"Fiber not sufficiently covered by one chip: {name}")
            chip,x,y,wcs,sci,dq,px,py=candidates[0]
            cut=(slice(y-96,y+97),slice(x-96,x+97))
            value=np.asarray(sci.section[cut],dtype=float)*sci.header.get("BSCALE",1)+sci.header.get("BZERO",0)
            flags=np.asarray(dq.section[cut],dtype=np.int64)*dq.header.get("BSCALE",1)+dq.header.get("BZERO",0)
            if value.shape!=(193,193) or flags.shape!=value.shape or sci.header["BUNIT"].strip().upper()!="ELECTRONS":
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
            loc=[ny-(y-96),nx-(x-96)]
            good=np.isfinite(value)&(flags==0)
            for seeing in seeing_choices:
                sigma=seeing/2.354820045/np.linalg.norm(matrix,axis=0)[::-1]
                denominator=gaussian_filter(good.astype(float),sigma,mode="constant",truncate=5.)
                smooth=gaussian_filter(np.where(good,value,0),sigma,mode="constant",truncate=5.)
                filtered=np.divide(smooth,denominator,out=np.full_like(smooth,np.nan),where=denominator>0)*converter
                support=map_coordinates(denominator,loc,order=1,mode="constant",cval=0,prefilter=False)
                intensities=map_coordinates(filtered,loc,order=1,mode="constant",cval=np.nan,prefilter=False)
                science[name,seeing]=(intensities,support)
            meta[name]=dict(visit=p["visit"],filter=p["band"],exposureSeconds=float(ph["EXPTIME"]),chip=chip,
                            photflam=flam,detectorAreaArcsec2=float(area),newCalVersion=ph["CAL_VER"],
                            oldHlaProvenance=old[name.split("_")[0]])

    comparisons=[]
    for band in ("f658n","f660n"):
        names=[p["name"] for p in inputs if p["band"]==band]
        for seeing in seeing_choices:
            flux=np.stack([science[name,seeing][0] for name in names])
            support=np.stack([science[name,seeing][1] for name in names])
            for threshold in (.95,.98,.995):
                common=(support>=threshold).all(axis=0)&np.isfinite(flux).all(axis=0)
                cov=[float(common[on].mean()),float(common[off].mean())]
                if min(cov)<.8:
                    comparisons.append(dict(filter=band,seeing=seeing,supportThreshold=threshold,coverage=cov,
                                            status="INCOMPLETE_COMMON_SUPPORT"))
                    continue
                both={}
                for name,row in zip(names,flux,strict=True):
                    central=float(np.mean(row[common&on]))
                    background=float(np.median(row[common&off]))
                    both[name]=dict(apertureMean=central,annularMedian=background,contrast=central-background)
                by_visit={}
                for visit in ("01","02"):
                    current=[values for name,values in both.items() if meta[name]["visit"]==visit]
                    by_visit[visit]={key:float(np.mean([row[key] for row in current]))
                                     for key in ("apertureMean","annularMedian","contrast")}
                ratios={key:(by_visit["02"][key]/by_visit["01"][key] if abs(by_visit["01"][key])>1e-30 else None)
                        for key in by_visit["01"]}
                comparisons.append(dict(filter=band,seeing=seeing,supportThreshold=threshold,coverage=cov,
                                        exposureValues=both,visitMeans=by_visit,visit02DividedBy01=ratios,
                                        status="MEASURED"))
    result=dict(schema="BKL046_N11B_T30_FLAT_FIELD_EXPOSURE_COMPARISON_V1",fiberDiameterArcsec=diameter,
                annulusArcsec=[1.40,2.10],exposures=meta,comparisons=comparisons,
                currentFLCRecalibrated=True,calibrationOriginEstablished=False,nativeExecutions=0)
    with (directory/"riscontro.json").open("x",encoding="utf-8",newline="\n") as out:
        json.dump(result,out,indent=2,allow_nan=False)
        out.write("\n")


if __name__=="__main__":
    main()