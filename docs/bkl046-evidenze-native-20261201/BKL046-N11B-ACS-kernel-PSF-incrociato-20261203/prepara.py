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
    directory,runtime,engine,archive=map(Path,sys.argv[1:5])
    engine_pins={"resample.py":"00b8d27ed5200ded69d5175b92daa3b2c7f13d5a3ec3442131c1ac62b1d1b49b",
                 "cdrizzle.cp312-win_amd64.pyd":"a6a7029c1c3c593784cf437d791bc9a536d6ff5f3ad50c7a8404e3b038845e73"}
    for file,pin in engine_pins.items():
        checked(engine/"drizzle"/file,pin)
    sys.path.insert(0,str(engine))
    sys.path.insert(0,str(runtime))
    import numpy as np
    from astropy.io import fits
    from astropy.wcs import WCS
    from drizzle.resample import Drizzle

    dqroot=archive/"BKL046-N11B-ACS-PSF-DQ-20261203"
    manifest=json.loads(checked(dqroot/"acquisizione.json","a66a8e470d4a771faba4e5306c8c684994f6de2435550fe37e4d418618469bfd"))
    detector=json.loads(checked(dqroot/"riscontro.json","5d7027be61ede5a30e44ee5103c5ef59fd0b6c7b1b3537f083941cf3ce4d558c"))
    pair_report=json.loads(checked(archive/"BKL046-N11B-ACS-profili-rivelatore-drizzle-20261203"/"riscontro.json",
                                   "ffa88606cb5f53fdd08452fd4c32046fe8227ee7b52a65819fd33546ae617a6f"))
    source_id=sys.argv[5]
    if source_id not in ("4662155977262804480","4662155977262805504","4662155977299073920"):
        raise ValueError("Source is outside the DQ-audited sample")
    files={p["name"]:p for p in manifest["products"] if p["band"] in ("f658n","f660n")}
    cases=[row for row in detector["measures"] if row["sourceId"]==source_id and row["file"] in files]
    pinned_profiles={item["file"]:item for item in pair_report["detectorProfiles"] if item["sourceId"]==source_id}
    if len(cases)!=8 or set(pinned_profiles)!=set(files):
        raise ValueError("Detector profile selection differs")

    yy,xx=np.mgrid[-16:17,-16:17]
    output_y,output_x=np.mgrid[-27:28,-27:28]
    stamp={}
    for row in cases:
        name=row["file"]
        meta=files[name]
        scan=row["scans"]["Gaia"]
        if not scan["brightPeakAtPredictedCenter"] or scan["fullWell256Radius7"] or scan["adc2048Radius7"]:
            raise ValueError("Detector center or saturation check failed")
        path=dqroot/"flc"/name
        with path.open("rb") as stream:
            digest=file_digest(stream,"sha256").hexdigest()
        if path.stat().st_size!=meta["byteLength"] or digest!=meta["sha256"]:
            raise ValueError(f"Calibrated exposure differs: {name}")
        with fits.open(path,memmap=True,do_not_scale_image_data=True) as hd:
            sci,dq=(hd[key,scan["chip"]] for key in ("SCI","DQ"))
            wcs=WCS(sci.header,hd).celestial
            if sci.header["BUNIT"].strip().upper()!="ELECTRONS":
                raise ValueError("Unexpected science units")
            px,py=scan["x"],scan["y"]
            x,y=round(px),round(py)
            index=(slice(y-16,y+17),slice(x-16,x+17))
            value=np.asarray(sci.section[index],dtype=np.float64)*sci.header.get("BSCALE",1)+sci.header.get("BZERO",0)
            flags=np.asarray(dq.section[index],dtype=np.int64)*dq.header.get("BSCALE",1)+dq.header.get("BZERO",0)
            if value.shape!=xx.shape or flags.shape!=value.shape:
                raise ValueError("Truncated stamp")
            usable=(flags==0)&np.isfinite(value)
            sky=wcs.pixel_to_world(x+xx,y+yy)
            origin=wcs.pixel_to_world(px,py)
            east,north=origin.spherical_offsets_to(sky)
            radius=np.hypot(east.arcsec,north.arcsec)
            sky_background=np.median(value[(radius>=.30)&(radius<=.50)&usable])
            center_weight=np.where((radius<=.1375)&usable,np.maximum(value-sky_background,0),0)
            if not np.isfinite(sky_background) or center_weight.sum()<=0:
                raise ValueError("Core not measurable")
            center=np.array([np.sum(center_weight*east.arcsec),np.sum(center_weight*north.arcsec)])/center_weight.sum()

            stamp[name]=dict(meta=meta,exposure=hd[0].header["EXPTIME"],science=np.where(usable,value,0).astype("float32"),
                             weights=usable.astype("float32"),sky=np.stack([east.arcsec,north.arcsec],axis=-1),center=center)

    ideal=Drizzle(kernel="square",out_shape=(17,17),fillval="NaN")
    gy,gx=np.mgrid[0:17,0:17]
    ideal.add_image(np.full((17,17),12,dtype="float32"),exptime=6,pixmap=np.stack([gx,gy],axis=-1).astype(float),
                    in_units="counts",pixfrac=1,weight_map=np.ones((17,17),dtype="float32"))
    np.testing.assert_allclose(ideal.out_img[2:-2,2:-2],2,rtol=0,atol=1e-6)

    def coadd(selected,scale,pixfrac,alignment,phase):
        dz=Drizzle(kernel="square",out_shape=output_x.shape,fillval="NaN")
        for frame in selected:
            aligned=frame["sky"]
            if alignment=="centered":
                aligned=aligned-frame["center"]
            mapping=aligned/scale+[27.+phase,27.+phase]
            dz.add_image(frame["science"],exptime=frame["exposure"],pixmap=np.ascontiguousarray(mapping),
                         pixfrac=pixfrac,in_units="counts",weight_map=frame["weights"])
        ctx=np.asarray(dz.out_ctx)
        if ctx.shape!=(1,*output_x.shape) or (ctx<0).any() or (ctx>3).any():
            raise ValueError("Unexpected drizzle input context")
        return dz.out_img,dz.out_wht,ctx[0]

    outputs={}
    for band in ("f658n","f660n"):
        selected={visit:[frame for frame in stamp.values() if frame["meta"]["band"]==band
                         and frame["meta"]["visit"]==visit] for visit in ("01","02")}
        if any(len(frames)!=2 for frames in selected.values()):
            raise ValueError("Both input exposures per visit are required")
        for alignment in ("gaia","centered"):
            if alignment=="centered" and any(
                    np.linalg.norm(frame["center"])>.045 for frames in selected.values() for frame in frames):
                raise ValueError("Measured alignment outside the bound")
            for visit,frames in selected.items():
                image,weight,ctx=coadd(frames,.05,1.,alignment,0.)
                key=f"{band}_{alignment}_{visit}"
                crop=(slice(16,39),slice(16,39))
                outputs[key]=np.asarray(image[crop],dtype=np.float64)
                outputs[key+"_valid"]=(ctx[crop]==3)&(weight[crop]>0)
    with (directory/f"immagini-{source_id}.npz").open("xb") as out:
        np.savez_compressed(out,**outputs)


if __name__=="__main__":
    main()