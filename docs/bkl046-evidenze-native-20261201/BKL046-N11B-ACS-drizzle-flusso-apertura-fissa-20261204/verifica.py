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
    directory,runtime,engine,archive=map(Path,sys.argv[1:])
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
    source_id="4662155977262805504"
    files={p["name"]:p for p in manifest["products"] if p["band"] in ("f658n","f660n")}
    cases=[row for row in detector["measures"] if row["sourceId"]==source_id and row["file"] in files]
    pinned_profiles={item["file"]:item for item in pair_report["detectorProfiles"] if item["sourceId"]==source_id}
    if len(cases)!=8 or set(pinned_profiles)!=set(files) or not all(item["profile"] for item in pinned_profiles.values()):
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
            if np.linalg.norm(center)>.045:
                raise ValueError("Measured center differs from Gaia")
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
        return dz.out_img,dz.out_wht


    radii=(.10,.25,.35)
    subdivisions=(24,48)
    nominal_area=.05**2
    configs=[(s,p,f) for s in (.05,.025) for p in (.7,1.) for f in (0.,.5)]

    def geometry(points,dx,dy):
        result={}
        distance=np.linalg.norm(points,axis=-1)
        reach=(np.linalg.norm(dx,axis=-1)+np.linalg.norm(dy,axis=-1))*.5
        for radius in radii:
            use=distance<=radius+reach+1e-12
            for n in subdivisions:
                offsets=(np.arange(n)+.5)/n-.5
                sy,sx=np.meshgrid(offsets,offsets,indexing="ij")
                samples=(points[use,None,:]+dx[use,None,:]*sx.reshape(1,-1,1)
                         +dy[use,None,:]*sy.reshape(1,-1,1))
                fraction=(np.sum(samples**2,axis=-1)<=radius**2).mean(axis=-1)
                result[radius,n]=(use,fraction)
        return result

    def integrate(data,valid,area,geometry):
        support,fraction=geometry
        contributing=fraction>0
        if not valid[support][contributing].all():
            return None
        return float(np.sum(data[support][contributing]*area[support][contributing]
                            *fraction[contributing])/nominal_area)

    grids={}
    for scale,_,phase in configs:
        if (scale,phase) not in grids:
            points=np.stack([(output_x-phase)*scale,(output_y-phase)*scale],axis=-1)
            grids[scale,phase]=geometry(points,np.broadcast_to([scale,0.],points.shape),
                                        np.broadcast_to([0.,scale],points.shape))

    rows=[]
    for name,frame in sorted(stamp.items()):
        points=frame["sky"]
        dx=np.gradient(points,axis=1)
        dy=np.gradient(points,axis=0)
        area=np.abs(dx[...,0]*dy[...,1]-dx[...,1]*dy[...,0])
        if not (np.isfinite(area).all() and (area>0).all()):
            raise ValueError("Invalid local WCS area")
        valid=frame["weights"]>0
        px,py=np.moveaxis(points,-1,0)
        distance=np.hypot(px,py)
        annulus=valid&(distance>=.45)&(distance<=.65)
        basis=np.stack([np.ones_like(px),px,py],axis=-1)
        fit,_,rank,_=np.linalg.lstsq(basis[annulus],frame["science"][annulus],rcond=None)
        if rank!=3 or annulus.sum()<30:
            raise ValueError("Insufficient detector background")
        net=np.where(valid,frame["science"]-basis@fit,0).astype("float32")
        rate=net.astype("float64")/frame["exposure"]
        input_geom=geometry(points,dx,dy)
        input_measure={k:integrate(rate,valid,area,g) for k,g in input_geom.items()}
        for scale,pixfrac,phase in configs:
            image,weight=coadd([dict(frame,science=net)],scale,pixfrac,"gaia",phase)
            good=(weight>0)&np.isfinite(image)
            grid=grids[scale,phase]
            out_area=np.full(image.shape,scale**2)
            flat=dict(frame,science=np.where(valid,2*frame["exposure"],0).astype("float32"))
            flat_image,flat_weight=coadd([flat],scale,pixfrac,"gaia",phase)
            np.testing.assert_array_equal(flat_weight>0,good)
            np.testing.assert_allclose(flat_image[good],2.,rtol=0,atol=2e-6)
            for radius in radii:
                raw_values=[input_measure[radius,n] for n in subdivisions]
                out_values=[integrate(image,good,out_area,grid[radius,n]) for n in subdivisions]
                status="OK"
                deltas=None
                uniform_errors=None
                if any(value is None for value in raw_values):
                    status="INCOMPLETE_INPUT_DQ"
                elif any(value is None for value in out_values):
                    status="INCOMPLETE_DRIZZLE_SUPPORT"
                elif min(raw_values)<=0:
                    status="NONPOSITIVE_BASELINE"
                else:
                    deltas=[100*(observed/reference-1)
                            for reference,observed in zip(raw_values,out_values)]
                    a=integrate(np.ones_like(rate),valid,area,input_geom[radius,48])
                    b=integrate(np.ones_like(image),good,out_area,grid[radius,48])
                    ideal_area=np.pi*radius**2/nominal_area
                    uniform_errors=[100*(a/ideal_area-1),100*(b/ideal_area-1)]
                    if max(map(abs,uniform_errors))>.20:
                        raise ValueError("Aperture area quadrature control outside 0.20 percent")
                rows.append(dict(file=name,band=frame["meta"]["band"],visit=frame["meta"]["visit"],
                                 scale=scale,pixfrac=pixfrac,phase=phase,radius=radius,status=status,
                                 detectorAreaNormalizedRate=raw_values,reconstructionAreaNormalizedRate=out_values,
                                 changePercent=deltas,uniformAreaErrorPercent=uniform_errors))
    if len(rows)!=192:
        raise ValueError("Unexpected comparison count")
    report=dict(schema="BKL046_N11B_ACS_SAME_APERTURE_AREA_NORMALIZED_V1",
                detectorSource=source_id,enginePins=engine_pins,rateNormalizationAreaArcsec2=nominal_area,
                quadratureSubdivisions=subdivisions,rows=rows,nativeExecutions=0,
                absolutePhotometryQualified=False,scientificClosures=0)
    with (directory/"riscontro.json").open("x",encoding="utf-8",newline="\n") as out:
        json.dump(report,out,indent=2,allow_nan=False)
        out.write("\n")


if __name__=="__main__":
    main()

