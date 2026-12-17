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
    directory,runtime,archive=map(Path,sys.argv[1:])
    sys.path.insert(0,str(runtime))
    import numpy as np
    from astropy.io import fits
    from astropy.wcs import WCS

    pam_file=directory/"wfc1_newpam.fits"
    pam_pin="025d0f14433531e68eb855f478d3728b6ed4a345dbfd2afb71277140baa31f9c"
    with pam_file.open("rb") as stream:
        if file_digest(stream,"sha256").hexdigest()!=pam_pin:
            raise ValueError("Official WFC1 area map differs")
    pam=fits.getdata(pam_file)
    if pam.shape!=(2048,4096) or not np.isfinite(pam).all() or pam.min()<=0:
        raise ValueError("Unexpected PAM format")

    dqroot=archive/"BKL046-N11B-ACS-PSF-DQ-20261203"
    manifest=json.loads(checked(dqroot/"acquisizione.json","a66a8e470d4a771faba4e5306c8c684994f6de2435550fe37e4d418618469bfd"))
    detector=json.loads(checked(dqroot/"riscontro.json","5d7027be61ede5a30e44ee5103c5ef59fd0b6c7b1b3537f083941cf3ce4d558c"))
    combined=json.loads(checked(archive/"BKL046-N11B-ACS-profili-senza-saturazione-20261203"/"riscontro.json",
                                "3fb94b3a356d9efed0ff95ba2fa713e3a55e285dd2c735d9285aefe646b88229"))
    if detector["pilotOnly"]:
        raise ValueError("Detector manifest is a pilot")
    inputs={p["name"]:p for p in manifest["products"] if p["band"] in ("f658n","f660n")}
    measurements=[m for m in detector["measures"] if m["file"] in inputs]
    if len(inputs)!=8 or len(measurements)!=24:
        raise ValueError("Unexpected narrowband input inventory")
    yy,xx=np.mgrid[-11:12,-11:12]
    corners=np.stack([xx.ravel(),yy.ravel()],axis=-1)
    plane_basis=np.stack([np.ones_like(xx),xx,yy],axis=-1)
    radii=np.array([.05,.10,.15,.20,.25])

    def distance(matrix,x,y):
        return np.linalg.norm(np.stack([xx-x,yy-y],axis=-1)@matrix.T,axis=-1)

    def integrate(signal,jacobian,cx,cy,subdivision):
        axis=(np.arange(subdivision)+.5)/subdivision-.5
        oy,ox=np.meshgrid(axis,axis)
        offsets=np.stack([ox.ravel(),oy.ravel()],axis=-1)
        pos=(corners[:,None,:]+offsets[None,:,:]-[cx,cy])@jacobian.T
        dist=np.sum(pos**2,axis=2)
        weights=np.stack([(dist<=radius*radius).mean(axis=1) for radius in radii])
        return np.sum(weights*signal.ravel(),axis=-1)

    def profiles(image,dq,jacobian,px,py):
        radius=distance(jacobian,px,py)
        if ((dq!=0)&(radius<=.27)).any():
            return None,"NONZERO_DQ_WITHIN_0.27_ARCSEC"
        outer=(radius>=.30)&(radius<=.50)&(dq==0)&np.isfinite(image)
        if np.count_nonzero(outer)<30 or not np.isfinite(image[radius<=.27]).all():
            return None,"INSUFFICIENT_VALID_SUPPORT"
        annular=image[outer]
        design=plane_basis[outer]
        fixed=np.linalg.lstsq(design,annular,rcond=None)[0]
        errors=annular-design@fixed
        med=np.median(errors)
        mad=1.4826*np.median(np.abs(errors-med))
        good=np.abs(errors-med)<=3*mad if mad>0 else np.ones(len(errors),dtype=bool)
        if good.sum()<30:
            return None,"BACKGROUND_REJECTION"
        plane=plane_basis@np.linalg.lstsq(design[good],annular[good],rcond=None)[0]
        results={}
        for label,background in (("constant",np.median(annular)),("plane",plane)):
            light=image-background
            inner=np.where(radius<=.1375,np.maximum(light,0),0)
            if inner.sum()<=0:
                return None,"NONPOSITIVE_CORE"
            cx=float(np.sum(inner*xx)/inner.sum())
            cy=float(np.sum(inner*yy)/inner.sum())
            center_error=float(np.linalg.norm(jacobian@np.array([cx-px,cy-py])))
            if center_error>.045:
                return None,"CENTER_ERROR"
            final_radius=distance(jacobian,cx,cy)
            if ((dq!=0)&(final_radius<=.28)).any():
                return None,"NONZERO_DQ_NEAR_REFINED_APERTURE"
            exact=integrate(light,jacobian,cx,cy,32)
            approximate=integrate(light,jacobian,cx,cy,16)
            if min(exact[-1],approximate[-1])<=0:
                return None,"NONPOSITIVE_REFERENCE_FLUX"
            fraction=exact/exact[-1]
            error=float(np.max(np.abs(fraction-approximate/approximate[-1])))
            if error>.02:
                raise ValueError("Subpixel integration did not converge")
            results[label]=dict(fraction=fraction.tolist(),aperturePamCorrectedElectrons=float(exact[-1]),centerShiftArcsec=center_error,precision=error)
        return results,None

    rows=[]
    for name,p in inputs.items():
        path=dqroot/"flc"/name
        with path.open("rb") as stream:
            actual=file_digest(stream,"sha256").hexdigest()
        if path.stat().st_size!=p["byteLength"] or actual!=p["sha256"]:
            raise ValueError(f"Detector file differs: {name}")
        with fits.open(path,memmap=True,do_not_scale_image_data=True) as hd:
            for m in measurements:
                if m["file"]!=name:
                    continue
                scan=m["scans"].get("Gaia")
                if not scan or not scan["brightPeakAtPredictedCenter"]:
                    raise ValueError("Detector source association required")
                chip,px,py=scan["chip"],scan["x"],scan["y"]
                x,y=round(px),round(py)
                sci,dq=hd["SCI",chip],hd["DQ",chip]
                wcs=WCS(sci.header,hd).celestial
                center=wcs.pixel_to_world(px,py)
                dx,dy=(center.spherical_offsets_to(wcs.pixel_to_world(px+1,py)),
                       center.spherical_offsets_to(wcs.pixel_to_world(px,py+1)))
                transform=np.asarray([[dx[0].arcsec,dy[0].arcsec],[dx[1].arcsec,dy[1].arcsec]])
                if not (.035**2<abs(np.linalg.det(transform))<.065**2):
                    raise ValueError("Unexpected ACS WFC plate scale")
                section=(slice(y-11,y+12),slice(x-11,x+12))
                image=np.asarray(sci.section[section],dtype=float)*sci.header.get("BSCALE",1)+sci.header.get("BZERO",0)
                flags=np.asarray(dq.section[section],dtype=np.int64)*dq.header.get("BSCALE",1)+dq.header.get("BZERO",0)
                if image.shape!=xx.shape or flags.shape!=image.shape:
                    raise ValueError("Detector stamp incomplete")
                if sci.shape!=pam.shape or sci.header["CCDCHIP"]!=1 or any(sci.header.get(key)!=expected for key,expected in
                        (("LTV1",0.),("LTV2",0.),("LTM1_1",1.),("LTM2_2",1.))):
                    raise ValueError("PAM detector coordinates do not match")
                if sci.header["BUNIT"].strip().upper()!="ELECTRONS":
                    raise ValueError("Unexpected detector photometry unit")
                profile,reason=profiles(image*pam[section],flags,transform,px-x,py-y)
                if profile:
                    for part in profile.values():
                        part["apertureFluxDensity"]=part["aperturePamCorrectedElectrons"]*float(sci.header["PHOTFLAM"])/float(hd[0].header["EXPTIME"])
                rows.append(dict(file=name,visit=p["visit"],filter=p["band"],sourceId=m["sourceId"],
                                 localScaleArcsec=float(np.sqrt(abs(np.linalg.det(transform)))),
                                 profile=profile,excluded=reason))
    mosaic_root=archive/"BKL046-N11B-HST-copertura-continuo-20261203"
    entries=json.loads(checked(mosaic_root/"ritagli.json","11da0b95904ab8157920d4a87afb9749bcb9fe051aaa031dae583a88ec1494b2"))
    cuts={row["dataset"]:row for row in entries if row["extension"]=="SCI"}
    factor={}
    pairs=[]
    for pair in combined["pairs"]:
        band,source=pair["filter"],pair["sourceId"]
        if band not in ("f658n","f660n"):
            continue
        sampled={visit:[row for row in rows if row["sourceId"]==source and row["filter"]==band
                        and row["visit"]==visit and row["profile"]] for visit in ("01","02")}
        drizzled={row["visit"]:row for row in combined["rows"] if row["sourceId"]==source and row.get("filter")==band}
        if len(drizzled)!=2:
            raise ValueError("HLA stellar profile is incomplete")
        for visit,row in drizzled.items():
            dataset=Path(row["mosaic"]).stem
            if dataset not in factor:
                entry=cuts[dataset]
                path=mosaic_root/entry["name"]
                checked(path,entry["sha256"])
                factor[dataset]=float(fits.getheader(path)["PHOTFLAM"])
        checks={}
        for mode in ("constant","plane"):
            group={visit:[item["profile"][mode]["apertureFluxDensity"] for item in measurements]
                   for visit,measurements in sampled.items()}
            hla={visit:row["profile"][mode]["apertureFlux"]*factor[Path(row["mosaic"]).stem]
                 for visit,row in drizzled.items()}
            det_ratio=(float(np.mean(group["02"])/np.mean(group["01"])) if all(len(values)==2 for values in group.values())
                       else None)
            checks[mode]=dict(detector=group,detectorRatio=det_ratio,hla=hla,hlaRatio=float(hla["02"]/hla["01"]))
        pairs.append(dict(sourceId=source,filter=band,acceptedByVisit={key:len(value) for key,value in sampled.items()},
                          modes=checks))
    result=dict(schema="BKL046_N11B_STELLAR_PHOTOMETRY_WFC1_PAM_V1",apertureRadiusArcsec=.25,pamSha256=pam_pin,
                detectorProfiles=rows,pairs=pairs,unknownApertureCorrection=True,nativeExecutions=0)
    with (directory/"riscontro-stelle.json").open("x",encoding="utf-8",newline="\n") as out:
        json.dump(result,out,indent=2,allow_nan=False)
        out.write("\n")


if __name__=="__main__":
    main()