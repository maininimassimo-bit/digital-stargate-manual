from hashlib import sha256
from pathlib import Path
import sys


def main():
    home, runtime, scipy_path, volume, result = map(Path, sys.argv[1:])
    sys.path.append(str(scipy_path))
    source = volume / "BKL046-MARS-DECam-SkyMapper-scala-comune-v1" / "confronta.py"
    raw = source.read_bytes()
    if sha256(raw).hexdigest() != "ad0a1c4fb5c4422b7c371c5418ba1797cdeac7f7263d28cc55fb15bfa5a10718":
        raise ValueError("Archived sampler differs")
    text = raw.decode("utf-8").replace("\r\n", "\n")
    prefix, boundary, _ = text.partition("\ncentral_archive=")
    if not boundary:
        raise ValueError("Archived Python boundary missing")
    argv = sys.argv
    sys.argv = [str(source), str(home), str(runtime), str(result)]
    namespace = {"__name__": "archived_sampler", "__file__": str(source)}
    try:
        exec(compile(prefix, str(source), "exec"), namespace)
    finally:
        sys.argv = argv
    run(home, volume, result, namespace)


def run(home, volume, result, s):
    from io import BytesIO
    import importlib.util
    import itertools
    import json
    from statistics import median
    import tempfile
    from zipfile import ZipFile
    from astropy.wcs.utils import proj_plane_pixel_scales
    from scipy.ndimage import gaussian_filter

    np, WCS, fits, Time = (s[k] for k in ("np", "WCS", "fits", "Time"))
    masker = s["masking"]
    upstream = s["upstream"]
    support = s["support"]
    targets = (3.8, 4.5)
    read = lambda p, digest, size=None: s["verify"](p.read_bytes(), digest, size)
    scope_pin = "0f49845acc5fd217469c00db120879324ae63f24c2e809d46593a12794d5d26d"
    widths_pin = "190fd26cdbb9fccf46fa3210500bacc52f383956f0dfe991bbaab7dbd25910b8"
    psf = json.loads(read(volume/"BKL046-MARS-Orion-PSF-stelle-comuni-20261203"/"riscontro.json",widths_pin))
    base = json.loads(read(volume/"BKL046-MARS-Orion-riscontro-WCS-epoche-SkyMapper-20261203"/"riscontro.json",scope_pin))
    base_case, = [r for r in base["cases"] if r["case"]=="main_100s"]

    def module(path, pin, name):
        read(path, pin)
        spec = importlib.util.spec_from_file_location(name, path)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod

    gradient = module(volume/"BKL046-MARS-DECam-SkyMapper-gradienti-appaiati-20261203"/"verifica.py",
                      "3db17eb7b22d8dbbaa292a9e3eda7faf7b9dadcb29d39c3af807a0b453e861fb", "gradient")

    def grid(anchor, size, patch=None):
        w = WCS(naxis=2)
        w.wcs.crval = anchor
        w.wcs.crpix = [1, 1]
        w.wcs.cdelt = [1, 1]
        w.wcs.ctype = ["RA---TAN","DEC--TAN"]
        x, y = [v.ravel() for v in np.meshgrid(np.arange(size), np.arange(size))]
        if patch is not None:
            selection = (x//21==patch[0])&(y//21==patch[1])
            x,y = x[selection],y[selection]
        scale = .6/257
        return dict(sky=w.pixel_to_world((x-size//2)*scale,(y-size//2)*scale).icrs,
                    x=x%21,y=y%21,data={})

    studies = {
        "center":grid((83.94765024759708,-5.192042308305871),21),
        "outer20":grid((83.72164378886836,-5.416999259161917),63,(2,0)),
    }
    gaia = home/"BKL046-MARS-DECam-maschera-Gaia-v1.zip"
    with ZipFile(s["pinned"](gaia,"2d4da4e4ca71984079b01db8cee26f29ee69a037c57d9ea62f1b3415c898f819")) as z:
        entry, = json.loads(z.read("cataloghi.json"))["fields"]["Orion"]["parts"]
        stars = s["verify"](z.read(entry["name"]+".vot"),entry["sha256"])
    table = s["parse_single_table"](BytesIO(stars)).to_table(use_names_over_ids=True)

    def bilinear(plane, valid, ix, iy, fx, fy):
        values = np.zeros(len(ix))
        keep = np.ones(len(ix),dtype=bool)
        for dx,dy,weight in ((0,0,(1-fx)*(1-fy)),(1,0,fx*(1-fy)),
                             (0,1,(1-fx)*fy),(1,1,fx*fy)):
            clear = valid[iy+dy,ix+dx]
            keep &= clear
            values += weight*np.where(clear,plane[iy+dy,ix+dx],0)
        return values, keep

    def accumulate(region, image, mask, exposure, when, camera):
        field = studies[region]
        widths = psf["fields"][region]["commonCoreFwhmMinMedianMaxArcsec"]
        width = widths[exposure][1] if exposure in widths else None
        row = field["data"].setdefault(exposure, dict(when=when,width=width,
                            raw=np.full(len(field["sky"]),np.nan),
                            blur={t:np.full(len(field["sky"]),np.nan) for t in targets if width is not None}))
        w = WCS(image.header).celestial
        if camera=="SkyMapper":
            wm = WCS(mask.header).celestial
        else:
            wm = w
        if image.shape!=mask.shape:
            raise ValueError("Mismatched quality dimensions")
        x,y = w.world_to_pixel(field["sky"])
        mx,my = wm.world_to_pixel(field["sky"])
        np.testing.assert_allclose(x,mx,atol=1e-6,rtol=0)
        np.testing.assert_allclose(y,my,atol=1e-6,rtol=0)
        selected = np.flatnonzero(np.isfinite(x)&np.isfinite(y)&(x>=0)&(y>=0)&
                                  (x<image.shape[1]-1)&(y<image.shape[0]-1))
        if not len(selected):
            return
        scale=float(np.sqrt(np.prod(proj_plane_pixel_scales(w)))*3600)
        if width is not None and width>=min(targets):
            raise ValueError("Target FWHM requires deconvolution")
        sigmas={t:np.sqrt(t*t-width*width)/(np.sqrt(8*np.log(2))*scale)
                for t in targets if width is not None}
        margin=int(np.ceil(4*max(sigmas.values(),default=0)))+2
        xx,yy=x[selected],y[selected]
        ix,iy=np.floor(xx).astype(int),np.floor(yy).astype(int)
        x0,y0=max(0,int(ix.min())-margin),max(0,int(iy.min())-margin)
        x1,y1=int(ix.max())+margin+2,int(iy.max())+margin+2
        crop=np.asarray(image.data[y0:y1,x0:x1],float)
        clean=(mask.data[y0:y1,x0:x1]==0)&np.isfinite(crop)
        offsets=(ix-x0,iy-y0,xx-ix,yy-iy)

        def add(dst, plane, valid):
            vals,ok=bilinear(plane,valid,*offsets)
            accepted=selected[ok]
            if np.isfinite(dst[accepted]).any():
                raise ValueError("Ambiguous detector coverage")
            dst[accepted]=vals[ok]

        add(row["raw"],crop,clean)
        for target,sigma in sigmas.items():
            weights=gaussian_filter(clean.astype(float),sigma,mode="constant",cval=0.,truncate=4.)
            numerator=gaussian_filter(np.where(clean,crop,0.),sigma,mode="constant",cval=0.,truncate=4.)
            values=np.divide(numerator,weights,out=np.zeros_like(numerator),where=weights>0)
            add(row["blur"][target],values,weights>=.99)

    def sky(available, label):
        with fits.open(BytesIO(available["fits"])) as h, fits.open(BytesIO(available["mask"])) as m:
            hdr=h[0].header
            if (hdr["FILTER"],hdr["EXPTIME"])!=("r",100):
                raise ValueError("Unexpected SkyMapper band or integration")
            accumulate(label[0],h[0],m[0],label[1],Time(hdr["MJD-OBS"],format="mjd"),"SkyMapper")

    root=volume/"BKL046-MARS-DECam-riferimento-r-v1"
    for r in json.loads(read(root/"acquisizione.json",
            "ad724f0c0be0b026631fdbd410433d47dd59bfc2d857f7fa70c06542f234d81d")):
        if r["Field"]=="Orion":
            sky({k:read(root/r[k]["file"],r[k]["sha256"],r[k]["bytes"]) for k in ("fits","mask")},
                ("center",r["ImageId"]))
    with ZipFile(s["archive"]) as z:
        info=json.loads(z.read("riscontro-posizioni.json"))["fields"]["Orion"]
        for entry in info["epochs"]:
            sky({k:s["verify"](z.read(r["file"]),r["sha256"],r["bytes"]) for k,r in entry["assets"].items()},
                ("outer20",entry["image"]))
    root=volume/"BKL046-MARS-Orion-copertura-epoche-SkyMapper-20261203"
    a=json.loads(read(root/"acquisizione.json","06bec58908abdfe9acc3f0aa44b35fc192cfc3c80f38b65603da7a2aa41bd7a8"))
    via=[r for r in a["assets"] if r["image"]=="20161127150000-13"]
    sky({r["kind"]:read(root/r["file"],r["sha256"],r["bytes"]) for r in via},("outer20","20161127150000-13"))

    exposures=[]
    with tempfile.TemporaryDirectory(dir=result.parent) as tmp:
        scope,_,_=upstream.prior_sources(Path(tmp))
        ctx=scope["ctx"]
        pairs=[]
        for loc,inv in ((scope["first"],ctx["first_files"]),(scope["second"],ctx["second_files"])):
            pairs.append(tuple(upstream.check(loc/f"Orion-{kind}.fits",inv["Orion"][kind]["sha256"],
                                             inv["Orion"][kind]["bytes"]) for kind in ("science","dq")))
        for key in ("Orion-3","Orion-4"):
            science,dq=support["acquisitions"][key],scope["inputs"][key]
            pairs.append((upstream.check(home/(upstream.NEW+"-input")/f"{key}-sci.fits",science["sha256"],science["bytes"]),
                          upstream.check(home/(upstream.OLD+"-input")/f"{key}-dq.fits",dq["sha256"],dq["bytes"])))
        for p,q in pairs:
            with fits.open(p,memmap=False) as h, fits.open(q,memmap=False) as m:
                name,when=str(h[0].header["EXPNUM"]),h[0].header["DATE-OBS"]
                if str(m[0].header["EXPNUM"])!=name or m[0].header["DATE-OBS"]!=when:
                    raise ValueError("Mismatched DECam files")
                exposures.append(name)
                im,dq=map(ctx["decode"],(h,m))
                for key in im:
                    if im[key].header["CCDNUM"]!=dq[key].header["CCDNUM"]:
                        raise ValueError("Wrong DECam DQ detector")
                    for region in studies:
                        accumulate(region,im[key],dq[key],name,Time(when),"DECam")
    if exposures!=["728257","728258","819786","819787"]:
        raise ValueError("Unexpected DECam frames")

    def eligible(field, target=None):
        data=field["data"]
        keep=np.logical_and.reduce([np.isfinite(r["raw"]) for r in data.values()])
        if target is not None:
            keep &= np.logical_and.reduce([np.isfinite(r["blur"][target]) for r in data.values() if r["blur"]])
        ix=np.flatnonzero(keep)
        vectors=field["sky"][ix].cartesian.xyz.value.T
        for row in data.values():
            positions,_=masker.stellar_positions(np,table,row["when"])
            keep[ix] &= masker.min_sep(np,vectors,positions)>6
        return keep

    def tables(field, keep, target):
        rows={}
        names=[k for k,r in field["data"].items() if r["width"] is not None]
        for x,y in itertools.product(range(4),repeat=2):
            subset=keep&(field["x"]//5==x)&(field["y"]//5==y)
            if subset.sum()<8:
                continue
            rows[x,y]=[
                [float(np.median(field["data"][k]["raw"][subset])) for k in names],
                [float(np.median(field["data"][k]["blur"][target][subset])) for k in names] if target is not None else []
            ]
        return rows,names

    def corr(a,b):
        aa,bb=s["rank"](a),s["rank"](b)
        if np.ptp(aa)==0 or np.ptp(bb)==0:
            return None
        return float(np.corrcoef(aa,bb)[0,1])

    def metrics(matrix,names):
        pairs={}
        for i,k in enumerate(names):
            if k in exposures:
                continue
            cols={name:corr(matrix[:,i],matrix[:,names.index(name)]) for name in exposures}
            valid=[v for v in cols.values() if v is not None]
            pairs[k]=dict(perDECam=cols,median=median(valid) if valid else None)
        return pairs

    baseline={}
    for region, field in studies.items():
        keep=eligible(field)
        key="center" if region=="center" else "outer"
        if int(keep.sum())!=base_case[key]["afterGaia"]:
            raise ValueError(f"Native support mismatch {region}")
        tab,names=tables(field,keep,None)
        for coords,data in zip(base_case["matchedSubtiles"],base_case[key+"Medians"],strict=True):
            original_names=base_case[key]["exposures"]
            expected=[data[original_names.index(name)] for name in names]
            np.testing.assert_allclose(tab[tuple(coords)][0], expected,rtol=2e-8,atol=1e-8)
        baseline[region]=int(keep.sum())

    cases=[]
    for target in targets:
        records={}
        for region,field in studies.items():
            keep=eligible(field,target)
            tab,names=tables(field,keep,target)
            records[region]=(tab,names,int(keep.sum()))
        common=sorted(set(records["center"][0])&set(records["outer20"][0]))
        row=dict(nominalFwhmArcsec=target,matchedTiles=common,regions={})
        for region,(tab,names,count) in records.items():
            info=dict(pointsAfterGaia=count,eligibleTiles=len(tab))
            if len(common)>=8:
                raw=np.array([tab[k][0] for k in common])
                blur=np.array([tab[k][1] for k in common])
                info.update(raw=metrics(raw,names),smoothed=metrics(blur,names))
                group=[x for x,_ in common]
                before=gradient.holdout(group,raw,common)
                after=gradient.holdout(group,blur,common)
                if before is not None and after is not None:
                    info.update(rawColumnResidual=metrics(np.asarray(before[0]),names),
                                smoothedColumnResidual=metrics(np.asarray(after[0]),names))
            row["regions"][region]=info
        cases.append(row)
    report=dict(schema="BKL046_ORION_GAUSSIAN_WIDTH_SENSITIVITY_V1", baselineSha256=scope_pin,
                coreWidthReportSha256=widths_pin, minKernelWeight=0.99, kernelTruncateSigma=4,
                rawPointsAfterGaia=baseline,cases=cases, scientificClosures=0,pixInsightStarted=False)
    with result.open("x",encoding="utf-8",newline="\n") as out:
        json.dump(report,out,indent=2,allow_nan=False)
        out.write("\n")
    print(json.dumps(cases))


if __name__=="__main__":
    main()

