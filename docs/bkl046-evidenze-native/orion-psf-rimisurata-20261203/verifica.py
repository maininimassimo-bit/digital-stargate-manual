from hashlib import sha256
from pathlib import Path
import sys


def main():
    home, runtime, scipy_path, volume, result = map(Path, sys.argv[1:])
    sys.path.append(str(scipy_path))
    source = volume / "BKL046-MARS-DECam-SkyMapper-scala-comune-v1" / "confronta.py"
    raw = source.read_bytes()
    if sha256(raw).hexdigest() != "ad0a1c4fb5c4422b7c371c5418ba1797cdeac7f7263d28cc55fb15bfa5a10718":
        raise ValueError("Archived core sampler differs")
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
    from collections import Counter
    from io import BytesIO
    import json
    from statistics import median
    import tempfile
    from zipfile import ZipFile
    from astropy.coordinates import SkyCoord, CartesianRepresentation
    from astropy.wcs.utils import proj_plane_pixel_scales
    import astropy.units as u
    from scipy.optimize import least_squares

    np, WCS, fits, Time = (s[k] for k in ("np", "WCS", "fits", "Time"))
    masker = s["masking"]
    upstream = s["upstream"]
    support = s["support"]

    def pin_read(path, pin, size=None):
        return s["verify"](path.read_bytes(), pin, size)

    def estimate(data, quality, x, y, scale):
        radius, max_offset = 4.5, 1.0
        stamp = int(np.ceil(radius/scale))+1
        ix, iy = int(round(x)), int(round(y))
        if not (stamp <= ix < data.shape[1]-stamp and stamp <= iy < data.shape[0]-stamp):
            return dict(state="OUTSIDE")
        window = (slice(iy-stamp, iy+stamp+1), slice(ix-stamp, ix+stamp+1))
        z = np.asarray(data[window], float)
        xx, yy = np.meshgrid((np.arange(ix-stamp, ix+stamp+1)-x)*scale,
                             (np.arange(iy-stamp, iy+stamp+1)-y)*scale)
        r = np.hypot(xx, yy)
        core = r <= 0.6
        if not core.any() or np.any(quality[window][core]!=0) or not np.isfinite(z[core]).all():
            return dict(state="CORE_DQ")
        good = (r<=radius)&(quality[window]==0)&np.isfinite(z)
        if int(good.sum()) < max(20, 0.85*int((r<=radius).sum())):
            return dict(state="INSUFFICIENT_SUPPORT")
        xval, yval, flux, radii = xx[good], yy[good], z[good], r[good]
        annulus = flux[radii>=0.78*radius]
        if len(annulus) < 10:
            return dict(state="INSUFFICIENT_BACKGROUND")
        level = float(np.median(annulus))
        scatter = float(1.4826*np.median(np.abs(annulus-level)))
        peak = float(np.max(flux[radii<=max_offset])-level)
        if scatter <= 0 or peak < 8*scatter:
            return dict(state="LOW_PEAK_TO_BACKGROUND")
        flux = (flux-level)/peak

        def residual(p):
            a,b,c,height,xc,yc,sigma = p
            return a+b*xval+c*yval+height*np.exp(-((xval-xc)**2+(yval-yc)**2)/(2*sigma**2))-flux

        fit = least_squares(residual, [0,0,0,1,0,0,1],
                            bounds=([-np.inf]*3+[0,-max_offset,-max_offset,.25],
                                    [np.inf]*4+[max_offset,max_offset,2.4]),
                            loss="soft_l1", f_scale=max(scatter/peak,.03), max_nfev=100)
        offset = float(np.hypot(fit.x[4], fit.x[5]))
        rms = float(np.sqrt(np.mean(fit.fun**2)))
        if not fit.success or fit.active_mask.any() or offset>0.85*max_offset or rms>.18:
            return dict(state="FIT_NOT_ACCEPTED", rms=rms, offsetArcsec=offset)
        return dict(state="MEASURED", fwhmArcsec=float(fit.x[6]*np.sqrt(8*np.log(2))),
                    offsetArcsec=offset, rms=rms, peakToBackground=float(fit.x[3]*peak/scatter))


    from scipy.ndimage import gaussian_filter

    cohort_pin = "190fd26cdbb9fccf46fa3210500bacc52f383956f0dfe991bbaab7dbd25910b8"
    sensitivity_pin = "17031d437c9a0bfedc7431cd17373899532d1e6f8c3cd61cc1062f17d308d19a"
    raw_psf = json.loads(pin_read(volume/"BKL046-MARS-Orion-PSF-stelle-comuni-20261203"/"riscontro.json",cohort_pin))
    sensitivity = json.loads(pin_read(volume/"BKL046-MARS-Orion-sensibilita-PSF-20261203"/"riscontro.json",
                                      sensitivity_pin))
    targets = [r["nominalFwhmArcsec"] for r in sensitivity["cases"]]
    common_fit = {
        region: {r["gaiaId"]:r for r in d["candidates"]
                 if all(v["state"]=="MEASURED" for v in r["images"].values())}
        for region,d in raw_psf["fields"].items()
    }

    def smooth_fit(data, mask, x, y, scale, width, target):
        if not (0 < width < target):
            raise ValueError(f"Invalid source/target width {width}, {target}")
        sigma = np.sqrt(target**2-width**2)/(np.sqrt(8*np.log(2))*scale)
        radius = int(np.ceil(4.5/scale))+1
        padding = int(np.ceil(4*sigma))+2
        margin = radius + padding + 1
        ix, iy = int(round(x)),int(round(y))
        x0,y0=max(0,ix-margin),max(0,iy-margin)
        x1,y1=ix+margin+1,iy+margin+1
        plane = np.asarray(data[y0:y1,x0:x1],float)
        clean = (mask[y0:y1,x0:x1]==0)&np.isfinite(plane)
        weight = gaussian_filter(clean.astype(float),sigma,mode="constant",cval=0.,truncate=4.)
        total = gaussian_filter(np.where(clean,plane,0.),sigma,mode="constant",cval=0.,truncate=4.)
        convolved = np.divide(total,weight,out=np.zeros_like(total),where=weight>0)
        return estimate(convolved,(weight<.99).astype(np.uint8),x-x0,y-y0,scale)

    def verify_after(item, data, mask, x, y, scale, region, exposure, sid):
        known = common_fit[region][sid]["images"][exposure]["fwhmArcsec"]
        if item["state"]!="MEASURED" or abs(item["fwhmArcsec"]-known)>1e-10:
            raise ValueError(f"Archived core width differs for {region} {sid} {exposure}")
        by_mode={"sharedCalibration":raw_psf["fields"][region]["commonCoreFwhmMinMedianMaxArcsec"][exposure][1]}
        others=[r["images"][exposure]["fwhmArcsec"] for k,r in common_fit[region].items() if k!=sid]
        if others:
            by_mode["heldOutStar"] = median(others)
        smoothed={}
        for mode,width in by_mode.items():
            smoothed[mode]={}
            for target in targets:
                result=smooth_fit(data,mask,x,y,scale,width,target)
                if result["state"]=="MEASURED":
                    result["offsetFromTargetArcsec"]=result["fwhmArcsec"]-target
                smoothed[mode][str(target)]=result
        return dict(item, calibrationFwhmArcsec=by_mode, smoothed=smoothed)



    gaia = home / "BKL046-MARS-DECam-maschera-Gaia-v1.zip"
    with ZipFile(s["pinned"](gaia, "2d4da4e4ca71984079b01db8cee26f29ee69a037c57d9ea62f1b3415c898f819")) as z:
        entry, = json.loads(z.read("cataloghi.json"))["fields"]["Orion"]["parts"]
        rows = s["parse_single_table"](BytesIO(s["verify"](z.read(entry["name"]+".vot"),entry["sha256"]))).to_table(use_names_over_ids=True)
    reference = SkyCoord(ra=masker.zeros(rows, "ra", np)*u.deg, dec=masker.zeros(rows, "dec", np)*u.deg)
    _, separation, _ = reference.match_to_catalog_sky(reference, nthneighbor=2)
    g = masker.zeros(rows, "phot_g_mean_mag", np)
    tangents = {"center":(83.94765024759708,-5.192042308305871),
                "outer20":(83.77089494835737,-5.466024477348033)}
    studies = {}
    for region,(ra,dec) in tangents.items():
        w = WCS(naxis=2)
        w.wcs.crval = [ra,dec]
        w.wcs.cdelt = [1,1]
        w.wcs.crpix = [1,1]
        w.wcs.ctype = ["RA---TAN","DEC--TAN"]
        x,y = w.world_to_pixel(reference)
        indices = np.flatnonzero((np.abs(x)<=.024)&(np.abs(y)<=.024)&(g>=12)&(g<=19)
                                 &(separation.arcsec>=10))
        studies[region] = {int(i):{} for i in indices if str(rows["source_id"][i]) in common_fit[region]}

    def fit_image(image, mask, pool, exposure, when, camera):
        if not pool:
            return
        w = WCS(image.header).celestial
        ms = WCS(mask.header).celestial if camera=="SkyMapper" else w
        if image.shape!=mask.shape:
            raise ValueError("Image and DQ shapes differ")
        scale = np.asarray(proj_plane_pixel_scales(w))*3600
        if max(scale)/min(scale)>1.12:
            raise ValueError("Unequal image pixel scales")
        xy_scale = float(np.sqrt(np.prod(scale)))
        vectors, _ = masker.stellar_positions(np, rows, when)
        propagated = SkyCoord(CartesianRepresentation(vectors[list(pool)].T*u.one), frame="icrs")
        x,y = w.world_to_pixel(propagated)
        mx,my = ms.world_to_pixel(propagated)
        np.testing.assert_allclose(x,mx,atol=1e-6,rtol=0)
        np.testing.assert_allclose(y,my,atol=1e-6,rtol=0)
        for i,px,py in zip(pool,x,y,strict=True):
            if np.isfinite(px+py):
                item = estimate(image.data,mask.data,px,py,xy_scale)
                if item["state"]!="OUTSIDE" or exposure not in pool[i]:
                    if pool[i].get(exposure,{}).get("state","OUTSIDE")!="OUTSIDE":
                        if item["state"]!="OUTSIDE":
                            raise ValueError("Ambiguous detector coverage")
                    else:
                        if item["state"]!="OUTSIDE":
                            region, = [name for name, val in studies.items() if val is pool]
                            item=verify_after(item,image.data,mask.data,px,py,xy_scale,region,exposure,
                                              str(rows["source_id"][i]))
                        pool[i][exposure] = dict(camera=camera, scaleArcsec=xy_scale, **item)

    def sky(available, label):
        with fits.open(BytesIO(available["fits"])) as h, fits.open(BytesIO(available["mask"])) as m:
            hdr = h[0].header
            if hdr["FILTER"]!="r" or hdr["EXPTIME"]!=100:
                raise ValueError("Unexpected SkyMapper band or integration")
            fit_image(h[0],m[0],studies[label[0]],label[1],Time(hdr["MJD-OBS"],format="mjd"),"SkyMapper")

    root = volume/"BKL046-MARS-DECam-riferimento-r-v1"
    for r in json.loads(pin_read(root/"acquisizione.json",
             "ad724f0c0be0b026631fdbd410433d47dd59bfc2d857f7fa70c06542f234d81d")):
        if r["Field"]=="Orion":
            sky({k:pin_read(root/r[k]["file"],r[k]["sha256"],r[k]["bytes"]) for k in ("fits","mask")},
                ("center",r["ImageId"]))
    with ZipFile(s["archive"]) as z:
        info = json.loads(z.read("riscontro-posizioni.json"))["fields"]["Orion"]
        common, = [r for r in info["epochs"] if r["image"]=="20151231124802-13"]
        sky({k:s["verify"](z.read(r["file"]),r["sha256"],r["bytes"]) for k,r in common["assets"].items()},
            ("outer20", common["image"]))
    root = volume/"BKL046-MARS-Orion-copertura-epoche-SkyMapper-20261203"
    a = json.loads(pin_read(root/"acquisizione.json",
            "06bec58908abdfe9acc3f0aa44b35fc192cfc3c80f38b65603da7a2aa41bd7a8"))
    via = [r for r in a["assets"] if r["image"]=="20161127150000-13"]
    sky({r["kind"]:pin_read(root/r["file"],r["sha256"],r["bytes"]) for r in via},
        ("outer20","20161127150000-13"))

    exposures = []
    with tempfile.TemporaryDirectory(dir=result.parent) as tmp:
        scope,_,_ = upstream.prior_sources(Path(tmp))
        ctx = scope["ctx"]
        pairs=[]
        for loc, inv in ((scope["first"],ctx["first_files"]),(scope["second"],ctx["second_files"])):
            pairs.append(tuple(upstream.check(loc/f"Orion-{kind}.fits",inv["Orion"][kind]["sha256"],
                                             inv["Orion"][kind]["bytes"]) for kind in ("science","dq")))
        for key in ("Orion-3","Orion-4"):
            science,dq = support["acquisitions"][key],scope["inputs"][key]
            pairs.append((upstream.check(home/(upstream.NEW+"-input")/f"{key}-sci.fits",science["sha256"],science["bytes"]),
                          upstream.check(home/(upstream.OLD+"-input")/f"{key}-dq.fits",dq["sha256"],dq["bytes"])))
        for p,q in pairs:
            with fits.open(p,memmap=False) as h, fits.open(q,memmap=False) as m:
                name, when = str(h[0].header["EXPNUM"]), h[0].header["DATE-OBS"]
                if str(m[0].header["EXPNUM"])!=name or m[0].header["DATE-OBS"]!=when:
                    raise ValueError("Mismatched DECam files")
                exposures.append(name)
                im,dq = map(ctx["decode"],(h,m))
                for key in im:
                    if im[key].header["CCDNUM"] != dq[key].header["CCDNUM"]:
                        raise ValueError("Wrong DECam DQ detector")
                    for _,pool in studies.items():
                        fit_image(im[key],dq[key],pool,name,Time(when),"DECam")
    if exposures!=["728257","728258","819786","819787"]:
        raise ValueError("Unexpected DECam frames")
    info = {}
    for region,pool in studies.items():
        cohort = [dict(gaiaId=str(rows["source_id"][i]), magnitude=float(g[i]), exposures=data)
                  for i,data in pool.items()]
        for star in cohort:
            expected=set(common_fit[region][star["gaiaId"]]["images"])
            if set(star["exposures"])!=expected or any(v["state"]!="MEASURED" for v in star["exposures"].values()):
                raise ValueError("Archived measurement cohort does not reproduce")
        summary={}
        for mode in ("sharedCalibration","heldOutStar"):
            for target in targets:
                measurements = [v["smoothed"][mode][str(target)] for star in cohort
                                for v in star["exposures"].values() if mode in v["smoothed"]]
                if not measurements:
                    continue
                accepted = [m["fwhmArcsec"] for m in measurements if m["state"]=="MEASURED"]
                offsets = [abs(m-target) for m in accepted]
                summary.setdefault(mode,{})[str(target)]=dict(
                    states=dict(Counter(m["state"] for m in measurements)),
                    fwhmMinMedianMaxArcsec=[min(accepted),median(accepted),max(accepted)] if accepted else None,
                    maxAbsOffsetArcsec=max(offsets) if offsets else None)
        info[region]=dict(stars=len(cohort), summary=summary, observations=cohort)
    with result.open("x", encoding="utf-8", newline="\n") as out:
        json.dump(dict(schema="BKL046_ORION_EMPIRICAL_CORE_POST_SMOOTHING_V1",
                       sourceCoreReportSha256=cohort_pin, sensitivityReportSha256=sensitivity_pin,
                       fields=info, minKernelWeight=.99, scientificClosures=0,pixInsightStarted=False),
                  out,indent=2,allow_nan=False)
        out.write("\n")
    print(json.dumps({r:v["summary"] for r,v in info.items()}))


if __name__ == "__main__":
    main()

