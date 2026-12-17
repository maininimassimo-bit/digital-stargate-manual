from collections import defaultdict
from hashlib import file_digest,sha256
from io import BytesIO
import itertools
import json
from pathlib import Path
import re
import sys
from zipfile import ZipFile


STEMS={
    728257:("campi-estesi-v1-input/Orion-science.fits","campi-estesi-v1-input/Orion-dq.fits",
            "af989450b559c9bde11703dd3529351d326d8a685026c2dbac0bd5b44e167fcd","5178f96edb9ae3febdf3c793cef8881a0c21e52a1103ca98e5793e0ca0527f9a"),
    728258:("dither-v1-input/Orion-science.fits","dither-v1-input/Orion-dq.fits",
            "f0b1edbec7918a0f3efc5a416e293259c9bb7f0be786a5862320f0a59271a28a","20d024c81f22d6a2fd764537c75e8320d82965a5a83325688ed30eefc675c6f8"),
    819786:("supporto-SCI-v1-input/Orion-3-sci.fits","supporto-comune-v1-input/Orion-3-dq.fits",
            "908a366e9ffd928e6dd047d9ca551356c4d0d1b09e6feb291a19e9d025b4e05d","107f076ac7da3b4c47e2fb37d5180cb85b30b6763dd6c92406106fee66fd2953"),
    819787:("supporto-SCI-v1-input/Orion-4-sci.fits","supporto-comune-v1-input/Orion-4-dq.fits",
            "8d501330ff07e8b397f45365e5bfc2e07975399e563c7ea22e9ce448a4be0bcf","731319ea533b87e1450943682fbe900bfd5991cb4e5e7dfb555b9a3d522aa181"),
}


def check(path,pin):
    with path.open("rb") as f:
        if file_digest(f,"sha256").hexdigest()!=pin:
            raise ValueError(f"Different content at {path}")
    return path


def section(text):
    m=re.fullmatch(r"\[(\d+):(\d+),(\d+):(\d+)\]",text)
    if not m:
        raise ValueError(f"Invalid DET section {text}")
    x0,x1,y0,y1=map(int,m.groups())
    if not (x0<=x1 and y0<=y1):
        raise ValueError("Reversed sections need an independent orientation check")
    return slice(y0-1,y1),slice(x0-1,x1)


def main():
    directory,runtime,archive=map(Path,sys.argv[1:])
    sys.path.insert(0,str(runtime))
    import numpy as np
    from astropy.io import fits
    from astropy.io.votable import parse_single_table
    from astropy.time import Time
    from astropy.wcs import WCS

    capture_sha="b1a5ae8c9adc02991d124099ce19247f4d5b015d9ce461bdd41cd6eaf5202f05"
    raw_dir=archive/"BKL046-MARS-Orion-DECam-raw-instcal-20261203"
    capture=json.loads(check(raw_dir/"acquisizione-verificata.json",capture_sha).read_bytes())
    master_dir=archive/"BKL046-MARS-Orion-DECam-master-provenienza-20261203"
    master_pin="1e9e41fefc22b2d8888ade3072d6224e65fe853053a6224d1a6ee628059a3272"
    master_manifest=json.loads(check(master_dir/"master-verificati.json",master_pin).read_bytes())
    products={a["label"]:a for a in master_manifest["assets"]}
    geometry_pin="a318db9afa98e322d3c0acccda826adb8b536cf6679ed119dc9c1446785fc85c"
    master_geometry=json.loads(check(archive/"BKL046-MARS-Orion-DECam-registrazione-master-20261203"/"geometria.json",geometry_pin).read_bytes())
    baseline_pin="a4b759b1616f630dd2e83b113d432222316d3e66d2a87125a16263059e164a32"
    baseline_report=json.loads(check(raw_dir/"confronto.json",
                                     baseline_pin).read_bytes())

    previous_calibrated_pin="aac1200d647dd70ac0cd39647a9ce1293fb2c1137376e86ac3a3969213bb3d37"
    calibration_report=json.loads(check(archive/"BKL046-MARS-Orion-DECam-registrazione-master-20261203"/
                                        "confronto-master.json",previous_calibrated_pin).read_bytes())

    def contrast(source, reduced, quality, xx, yy, amp, chipamp, radial):
        box=(slice(yy,yy+96),slice(xx,xx+96))
        a=np.asarray(source[box],float)
        b=np.asarray(reduced[box],float)
        valid=quality[box]&np.isfinite(a)&np.isfinite(b)&(chipamp[box]==amp)
        vector=[]
        target=[]
        for axis in (0,1):
            c,d=(a,b) if axis==0 else (a.T,b.T)
            ready=valid if axis==0 else valid.T
            allowed=ready[2:,:]&ready[:-2,:]&ready[1:-1,:]
            vector.extend((c[2:,:]-c[:-2,:])[allowed].tolist())
            target.extend((d[2:,:]-d[:-2,:])[allowed].tolist())
        x,y=np.asarray(vector),np.asarray(target)
        if len(x)<400:
            return dict(state="MASKED",validDifferences=len(x))
        typical=float(np.median(np.abs(x-np.median(x))))
        threshold=max(float(np.quantile(np.abs(x),.90)),5*typical)
        ii=np.abs(x)>=threshold
        if int(ii.sum())<35:
            return dict(state="LOW_SUPPORT",validDifferences=len(x),retained=int(ii.sum()))
        x,y=x[ii],y[ii]
        ratio=y/x
        slope=float(np.median(ratio))
        scatter=float(np.median(np.abs(ratio-slope)))
        rho=float(np.corrcoef(x,y)[0,1])
        if not (np.isfinite(rho) and slope>0 and rho>=.90 and scatter/slope<=.20):
            return dict(state="UNSTABLE_TRANSFER",slope=slope,retained=len(x),pearson=rho,
                        ratioMad=scatter) if np.isfinite(rho) else dict(state="CONSTANT")
        return dict(state="MEASURED",slope=slope,retained=len(x),pearson=rho,ratioMad=scatter,
                    scoreGroup=radial)

    def gain_fit(model,inst,dq,raw_valid,amps,sky):
        px,py=WCS(inst.header).celestial.world_to_pixel(sky)
        if not np.isfinite(px).all() or not np.isfinite(py).all():
            raise ValueError("Invalid Orion aperture WCS")
        base_valid=(dq==0)&raw_valid
        in_x=(float(px.min())-4,float(px.max())+4)
        in_y=(float(py.min())-4,float(py.max())+4)
        info={}
        gains=[]
        for amplifier,axis in enumerate(((128,304,480,656,832),(1120,1296,1472,1648,1824))):
            stamps=[]
            for j,(xx,yy) in enumerate(itertools.product(axis,(240,592,944,1296,1648,2144,2704,3296,3664))):
                if xx<=in_x[1] and xx+96>=in_x[0] and yy<=in_y[1] and yy+96>=in_y[0]:
                    continue
                q=contrast(model,inst.data,base_valid,xx,yy,amplifier,amps,
                           "train" if j%2==0 else "test")
                stamps.append(dict(x=xx,y=yy,split="train" if j%2==0 else "test",**q))
            train=[r["slope"] for r in stamps if r["split"]=="train" and r["state"]=="MEASURED"]
            test=[r["slope"] for r in stamps if r["split"]=="test" and r["state"]=="MEASURED"]
            if len(train)<2 or len(test)<2:
                raise ValueError(f"No independent high-contrast transfer {amplifier} {stamps}")
            scale=float(np.median(train))
            change=[(z-scale)/scale for z in test]
            gains.append(scale)
            info[str(amplifier)]=dict(trainMedianScale=scale,trainCount=len(train),testCount=len(test),
                                     testRelativeOffsets=change,stamps=stamps)
        return gains,info


    def aggregate(label, chip, raw_header, inst_header, inst_shape, raw_offset, amp):
        item=products[label]
        qual=master_geometry["results"][label]["detectors"][chip]
        if not qual["qualified"]:
            return None
        px,py,fx,fy=qual["rawPlacementDxDyFlipXFlipY"]
        if fx or fy:
            raise ValueError("Reversed master requires a separate detector model")
        dx,dy=px-raw_offset[0],py-raw_offset[1]
        path=check(master_dir/item["file"],item["sha256"])
        with fits.open(path,memmap=False) as ff:
            if ff[0].header["FILENAME"]!=item["master"]["primaryFilename"]:
                raise ValueError("Master primary identity differs")
            h=ff[chip]
            suffix="_"+str(raw_header["CCDNUM"])+".fits"
            target=inst_header[label.split("-",1)[1]].removesuffix(suffix)
            if ff[0].header["FILENAME"].removesuffix("_ci")!=target:
                raise ValueError("InstCal does not cite this exact master")
            if h.header["DETECTOR"]!=raw_header["DETECTOR"] or h.header["CCDNUM"]!=raw_header["CCDNUM"]:
                raise ValueError("Master detector differs")
            a=np.asarray(h.data,dtype=float)
        if min(dx,dy)<0 or dx+a.shape[1]>inst_shape[1] or dy+a.shape[0]>inst_shape[0]:
            raise ValueError("Master area does not fit inside InstCal")
        attached=np.full(inst_shape,np.nan)
        attached[dy:dy+a.shape[0],dx:dx+a.shape[1]]=a
        if label.endswith("BIASFIL"):
            attached*=np.where(amp==0,raw_header["GAINA"],raw_header["GAINB"])
        else:
            attached[attached<=0]=np.nan
        return attached,(dx,dy)

    gaia=check(archive/"BKL046-MARS-DECam-maschera-Gaia-v1.zip",
               "2d4da4e4ca71984079b01db8cee26f29ee69a037c57d9ea62f1b3415c898f819")
    with ZipFile(gaia) as z:
        entry,=json.loads(z.read("cataloghi.json"))["fields"]["Orion"]["parts"]
        raw=z.read(entry["name"]+".vot")
        if sha256(raw).hexdigest()!=entry["sha256"]:
            raise ValueError("Different Gaia rows")
        table=parse_single_table(BytesIO(raw)).to_table(use_names_over_ids=True)
        helper=z.read("analisi.py").decode("utf-8-sig")
    method,found,_=helper.partition("\ndef main():")
    if not found:
        raise ValueError("Gaia propagation boundary missing")
    ns={"__name__":"archived_gaia","__file__":str(directory/"confronta.py")}
    exec(compile(method,"Gaia-pinned-helper","exec"),ns)

    def geometry(region):
        outer=region=="outer20"
        size=63 if outer else 21
        x,y=[v.ravel() for v in np.meshgrid(np.arange(size),np.arange(size))]
        if outer:
            ii=(x//21==2)&(y//21==0)
            x,y=x[ii],y[ii]
        w=WCS(naxis=2)
        w.wcs.crval=(83.72164378886836,-5.416999259161917) if outer else (83.94765024759708,-5.192042308305871)
        w.wcs.crpix=[1,1]
        w.wcs.cdelt=[1,1]
        w.wcs.ctype=["RA---TAN","DEC--TAN"]
        return w.pixel_to_world((x-size//2)*(.6/257),(y-size//2)*(.6/257)).icrs,x%21,y%21

    def lap(tile):
        c=tile[1:-1,1:-1]
        return 4*c-tile[:-2,1:-1]-tile[2:,1:-1]-tile[1:-1,:-2]-tile[1:-1,2:]

    def normalized(tile):
        data=lap(tile).ravel()
        center=np.median(data)
        limit=np.quantile(np.abs(data-center),.99)
        out=np.clip(data-center,-limit,limit)
        return out/np.linalg.norm(out)

    def align(raw,inst):
        ny,nx=inst.shape
        my,mx=raw.shape[0]-ny,raw.shape[1]-nx
        if not (0<=mx<=8 and 0<=my<=8):
            raise ValueError("Unexpected active-area difference")
        support=[(y,x) for x in (160,1400) for y in (320,1440,2600,3400)]
        truth=[normalized(inst[y:y+96,x:x+96]) for y,x in support]
        scored=[[] for _ in truth]
        for fy,fx in itertools.product((False,True),repeat=2):
            oriented=raw[::(-1 if fy else 1),::(-1 if fx else 1)]
            for dy,dx in itertools.product(range(my+1),range(mx+1)):
                for rank,(truth_patch,(y,x)) in enumerate(zip(truth,support,strict=True)):
                    slice_=oriented[y+dy:y+dy+96,x+dx:x+dx+96]
                    scored[rank].append((float(truth_patch@normalized(slice_)),dx,dy,fx,fy))
        top=[sorted(v,reverse=True)[:2] for v in scored]
        accepted=[i for i,r in enumerate(top) if r[0][0]>=.15 and r[0][0]-r[1][0]>=.04]
        locations={top[i][0][1:] for i in accepted}
        if len(locations)!=1 or len({support[i][1] for i in accepted})!=2:
            raise ValueError(f"Detector registration ambiguous {top}")
        dx,dy,fx,fy=locations.pop()
        if fx or fy:
            raise ValueError("Unexpected detector flip")
        return dx,dy,[dict(y=y,x=x,accepted=i in accepted,topTwo=top[i]) for i,(y,x) in enumerate(support)]

    def active(raw):
        header=raw.header
        data=np.asarray(raw.data)
        footprint=section(header["DATASEC"])
        y0,x0=footprint[0].start,footprint[1].start
        ny,nx=data[footprint].shape
        scalar=np.full((ny,nx),np.nan)
        rows=scalar.copy()
        ok=np.zeros((ny,nx),dtype=bool)
        amps=np.full((ny,nx),-1,dtype=np.int8)
        reports={}
        for flag,amplifier in enumerate(("A","B")):
            sy,sx=section(header["DATASEC"+amplifier])
            by,bx=section(header["BIASSEC"+amplifier])
            if (sy.start,sy.stop)!=(by.start,by.stop):
                raise ValueError("Overscan rows differ")
            signal=data[sy,sx].astype(float)
            bias=data[by,slice(bx.start+5,bx.stop-5)].astype(float)
            gain=float(header["GAIN"+amplifier])
            bias_rows=np.median(bias,axis=1)
            yy,xx=slice(sy.start-y0,sy.stop-y0),slice(sx.start-x0,sx.stop-x0)
            scalar[yy,xx]=(signal-np.median(bias))*gain
            rows[yy,xx]=(signal-bias_rows[:,None])*gain
            limit=float(header["SATURAT"+amplifier])
            ok[yy,xx]=np.isfinite(signal)&(signal<limit)
            amps[yy,xx]=flag
            reports[amplifier]=dict(gain=gain,overscanMedian=float(np.median(bias)),
                 rowMediansMinMax=[float(bias_rows.min()),float(bias_rows.max())],rawSaturationLimit=limit)
        if not (np.isfinite(rows).all() and (amps>=0).all()):
            raise ValueError("Incomplete active area")
        return scalar,rows,ok,amps,reports

    def sample(data,raw_valid,amps,inst,dq,sky):
        w=WCS(inst.header).celestial
        u,v=w.world_to_pixel(sky)
        valid=np.isfinite(u)&np.isfinite(v)&(u>=0)&(v>=0)&(u<inst.shape[1]-1)&(v<inst.shape[0]-1)
        ids=np.flatnonzero(valid)
        x,y=np.floor(u[ids]).astype(int),np.floor(v[ids]).astype(int)
        fx,fy=u[ids]-x,v[ids]-y
        sameamp=amps[y,x]
        take=np.ones(len(ids),dtype=bool)
        result=np.zeros((len(data),len(ids)))
        for dx,dy,weight in ((0,0,(1-fx)*(1-fy)),(1,0,fx*(1-fy)),
                             (0,1,(1-fx)*fy),(1,1,fx*fy)):
            xx,yy=x+dx,y+dy
            good=raw_valid[yy,xx]&(dq[yy,xx]==0)&(amps[yy,xx]==sameamp)
            vals=np.array([p[yy,xx] for p in data])
            good &= np.isfinite(vals).all(axis=0)
            take &= good
            result+=np.where(good,vals,0)*weight
        values=np.full((len(data),len(sky)),np.nan)
        values[:,ids[take]]=result[:,take]
        amp=np.full(len(sky),-1)
        amp[ids[take]]=sameamp[take]
        return values,amp

    regions={name:dict(geo=geometry(name),ccd=ccd,detectorNum=num,series={})
             for name,ccd,num in (("center","N5",36),("outer20","N17",48))}
    validated=[]
    identity=("EXPNUM","OBSID","DATE-OBS","FILTER","EXPTIME")
    for record in capture["assets"]:
        exp=record["exposure"]
        si,dq,si_sha,dq_sha=STEMS[exp]
        sources=[check(archive/("BKL046-MARS-DECam-"+p),digest)
                 for p,digest in ((si,si_sha),(dq,dq_sha))]
        raw_path=check(raw_dir/record["file"],record["sha256"])
        with fits.open(raw_path,memmap=False) as raw, fits.open(sources[0],memmap=False) as inst, \
             fits.open(sources[1],memmap=False) as quality:
            ids={k:raw[0].header[k] for k in identity}
            if ids["EXPNUM"]!=exp or any(inst[0].header[k]!=val or quality[0].header[k]!=val
                                       for k,val in ids.items()):
                raise ValueError("Different exposure identity")
            info=dict(exposure=exp,identity=ids,skySubKeyword=inst[0].header.get("SKYSUB"),chips={})
            for name,r in regions.items():
                ccd=r["ccd"]
                A,B,Q=raw[ccd],inst[ccd],quality[ccd]
                if not A.header["CCDNUM"]==B.header["CCDNUM"]==Q.header["CCDNUM"]==r["detectorNum"]:
                    raise ValueError("Different detector identity")
                if A.header["DETECTOR"]!=B.header["DETECTOR"] or B.shape!=Q.shape:
                    raise ValueError("Different detector serial or DQ footprint")
                a,b,raw_valid,amps,overscan=active(A)
                dx,dy,scores=align(b,B.data)
                placement=(slice(dy,dy+B.shape[0]),slice(dx,dx+B.shape[1]))
                earlier=[A.header["DATASEC"],A.header["DETSEC"]]
                if not np.allclose((dx,dy),(-B.header["LTV1"],-B.header["LTV2"]),atol=0,rtol=0):
                    raise ValueError("Measured alignment differs from LTV")
                chip_amp=amps[placement]
                expected=next(p for p in baseline_report["fitsRegistration"] if p["exposure"]==exp)
                if [dx,dy]!=expected["chips"][name]["offsetDxDy"]:
                    raise ValueError("Previous RAW to InstCal registration does not reproduce")
                year=ids["DATE-OBS"][:4]
                calib={kind:aggregate(year+"-"+kind,ccd,A.header,B.header,B.shape,(dx,dy),chip_amp)
                       for kind in ("BIASFIL","FLATFIL")}
                if any(v is None for v in calib.values()):
                    raise ValueError(f"Unqualified master geometry at {exp} {ccd}")
                bias,flat=(calib[k][0] for k in ("BIASFIL","FLATFIL"))
                corrected=(b[placement]-bias)/flat
                transfer_gain, fit_details = gain_fit(corrected,B,Q.data,raw_valid[placement],chip_amp,r["geo"][0])
                scale=np.where(chip_amp==0,transfer_gain[0],transfer_gain[1])
                normalized_inst=B.data/scale
                difference=normalized_inst-corrected
                model=[corrected,B.data,normalized_inst,difference]
                vals, amp=sample(model,raw_valid[placement],chip_amp,B,Q.data,r["geo"][0])
                r["series"][exp]=(vals,amp,Time(ids["DATE-OBS"]))
                info["chips"][name]=dict(ccd=ccd,rawOffsetDxDy=[dx,dy],
                           appliedCalibrationOffsets={k:v[1] for k,v in calib.items()},
                           scaleFit=fit_details,jointValid=int(np.isfinite(vals).all(axis=0).sum()))

            validated.append(info)

    def ranked(values):
        _,where,counts=np.unique(values,return_inverse=True,return_counts=True)
        return (np.cumsum(counts)-(counts+1)/2)[where]

    def metrics(coords,v):
        x=np.asarray(coords,dtype=float)
        xy=x-x.mean(axis=0)
        design=np.column_stack((np.ones(len(x)),xy))
        coef,_,rank,_=np.linalg.lstsq(design,np.asarray(v),rcond=None)
        if rank!=3:
            return dict(reason="DEGENERATE_TILES")
        angles=np.degrees(np.arctan2(coef[1],coef[2]))%360
        source_strength=float(np.linalg.norm(coef[1:,0]))
        if source_strength==0:
            return dict(reason="ZERO_SOURCE_GRADIENT")
        strengths=np.linalg.norm(coef[1:],axis=0)
        q=np.asarray(v)
        centered=np.median(q,axis=0)
        control=q-centered
        return dict(positionAnglesDeg=angles.tolist(),gradientNormsPerSubtile=strengths.tolist(),
                    differenceToRawGradientRatio=float(strengths[3]/source_strength),
                    absDifferenceTileP50=float(np.median(np.abs(control[:,3]))),
                    relativeReductionScaleDirectionShiftDeg=float((angles[2]-angles[0]+180)%360-180))


    def data_tiles(v,x,y,keep):
        found=[]
        for a,b in itertools.product(range(4),repeat=2):
            ids=keep&(x//5==a)&(y//5==b)
            if int(ids.sum())>=8:
                found.append(([a,b],list(map(float,np.median(v[:,ids],axis=1))),int(ids.sum())))
        return found

    fields={}
    for name,r in regions.items():
        sky,x,y=r["geo"]
        grouped=r["series"]
        keep=np.logical_and.reduce([np.isfinite(v).all(axis=0) for v,_,_ in grouped.values()])
        idx=np.flatnonzero(keep)
        xyz=sky[idx].cartesian.xyz.value.T
        for _,_,when in grouped.values():
            sources,_=ns["stellar_positions"](np,table,when)
            keep[idx] &= ns["min_sep"](np,xyz,sources)>6
        results={}
        for exp,(v,amp,_) in grouped.items():
            support={}
            for label,k in (("all",keep),("ampA",keep&(amp==0)),("ampB",keep&(amp==1))):
                found=data_tiles(v,x,y,k)
                reference=calibration_report["fields"][name][str(exp)][label]
                if int(k.sum())!=reference["points"]:
                    raise ValueError("Point support changed unexpectedly")
                for (xy,values,count),(expected_xy,expected,expected_count) in zip(found,reference["tiles"],strict=True):
                    if (xy,count)!=(expected_xy,expected_count):
                        raise ValueError("Subtile selection changed unexpectedly")
                    np.testing.assert_allclose(values[:2],expected[-2:],rtol=1e-12,atol=1e-10)
                support[label]=dict(points=int(k.sum()),tiles=found,
                    metrics=metrics([p[0] for p in found],[p[1] for p in found]) if len(found)>=8 else None)
            results[str(exp)]=support
        fields[name]=results
    report=dict(schema="BKL046_ORION_DECam_HIGH_FREQUENCY_TRANSFER_V1",sourceManifestSha256=capture_sha,
                geometrySha256=geometry_pin,masterManifestSha256=master_pin,previousRawComparisonSha256=baseline_pin,
                order=["rawBiasAndDomeFlat","InstCal","InstCalInRawScale","InstCalInRawScaleMinusRaw"], previousCalibratedReportSha256=previous_calibrated_pin,fitsRegistration=validated,
                fields=fields,flatApplied=True,photometricCalibrationApplied=False,scientificClosures=0,pixInsightStarted=False)
    with (directory/"riscontro.json").open("x", encoding="utf-8",newline="\n") as out:
        json.dump(report,out,indent=2,allow_nan=False)
        out.write("\n")
    for name,r in fields.items():
        print(name)
        for exp,items in r.items():
            print(exp,[(k,v["points"],len(v["tiles"]),v["metrics"]) for k,v in items.items()])


if __name__=="__main__":
    main()

