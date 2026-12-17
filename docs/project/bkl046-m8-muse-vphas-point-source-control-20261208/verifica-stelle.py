"""Check the NB659 zero-point prediction on proper-motion matched point sources."""
import csv
from hashlib import file_digest,sha256
from io import BytesIO,StringIO
import json
from pathlib import Path
import runpy
import sys

ROOT=Path("O:/")
PINS={
    "BKL046-M8-MUSE-Risposta-Righe-20261208/misura.py":"456b4657b8ef725f29f2699bb591bc4389e68402218d6d930a470360547307f5",
    "BKL046-M8-MUSE-VPHAS-PuntoZero-20261208/riscontro.json":"29e35ad0228199dfb6b7670928f817c9fc8ae09b6f4b6f94dfd0dabc5f815af0",
    "BKL046-M8-Pesi-Pixel-20261207/ingressi.json":"33fe0c6306ddfc94faf564d6f8db33697b8a75ea3a8580b5f9d9bc6194073389",
    "BKL046-M20-NB659-Segmento-C-20261207/segmenti.json":"893d5e55c3f32eee9e3c496f2adc720ac869db6c3fcdce87a78eec810d82eb65",
    "BKL046-M20-VPHAS-Risposta-Halpha-20261207/vega.fits":"7201cd8566d53d384430c3d5fd2ae8d8122e9a7f765711748b49336f63237672",
    "BKL046-M8-ZTF-Gaia-Copertura-20261207/gaia.csv":"c64fd3d3552d63fc43790b55756e857a6318aea737f44211fb59c84ff5d1bd93",
}
RADII=(2.,3.,4.)
SKY=(4.5,6.5)


def need(condition,reason):
    if not condition:
        raise ValueError(reason)


def pinned(name):
    raw=(ROOT/name).read_bytes()
    need(sha256(raw).hexdigest()==PINS[name],"PIN:"+name)
    return raw


def verify(path,expected):
    with path.open("rb") as stream:
        need(file_digest(stream,"sha256").hexdigest()==expected,"FILE:"+path.name)


pinned("BKL046-M8-MUSE-Risposta-Righe-20261208/misura.py")
muse=runpy.run_path(str(ROOT/"BKL046-M8-MUSE-Risposta-Righe-20261208/misura.py"))
np=muse["np"]
fits=muse["fits"]
WCS=muse["WCS"]
SkyCoord=muse["SkyCoord"]
from astropy import units


def summary(data):
    return [float(v) for v in np.percentile(data,[5,50,95])]


def star_anchors():
    leaf="BKL046-M8-ZTF-Gaia-Copertura-20261207/gaia.csv"
    gaia=list(csv.DictReader(StringIO(pinned(leaf).decode("ascii"))))
    positions=SkyCoord([float(r["ra"]) for r in gaia],[float(r["dec"]) for r in gaia],unit="deg")
    center=SkyCoord(270.911,-24.384,unit="deg")
    central=positions.separation(center).deg<.06
    selected=[]
    for i in np.flatnonzero(central):
        row=gaia[i]
        if not (12.5<=float(row["phot_g_mean_mag"])<17.75 and row["pmra"] and row["pmdec"]):
            continue
        if np.count_nonzero(positions[i].separation(positions[central]).arcsec<8.)!=1:
            continue
        selected.append(i)
    anchors=[gaia[i] for i in selected]
    pmra=np.array([float(r["pmra"]) for r in anchors])
    pmdec=np.array([float(r["pmdec"]) for r in anchors])
    need(all(float(r["ref_epoch"])==2016. for r in anchors),"GAIA_EPOCH")

    def propagate(mjd):
        offset=(mjd-(2457388.5-2400000.5))/365.25/3600000
        return positions[selected].spherical_offsets_by(pmra*offset*units.deg,pmdec*offset*units.deg)

    return anchors,propagate


def integrate_curve(w,center,curve,vega):
    cx,cy=curve
    vx,vy=vega
    grid=np.unique(np.concatenate((cx,np.arange(cx[0],cx[-1],.2),
                                  w[(w>cx[0])&(w<cx[-1])],
                                  vx[(vx>cx[0])&(vx<cx[-1])])))
    response=np.interp(grid,cx,cy)*grid
    vb=np.trapezoid(response*np.interp(grid,vx,vy),grid)
    inside=(grid>=w[0])&(grid<=w[-1])
    before=grid<=w[0]
    after=grid>=w[-1]
    # The operators act linearly on the native flux vector and its sideband continuum.
    interp=np.stack([np.interp(grid,w,a) for a in np.eye(len(w))])
    short=np.trapezoid(interp[:,inside]*response[inside],grid[inside],axis=1)
    terrain=np.column_stack((np.ones(len(w)),(w-center)/50.))
    bg=((w>=6506)&(w<=6528))|((w>=6602)&(w<=6625))
    tails=np.column_stack((np.ones(len(grid)),(grid-center)/50.))
    terms=(np.trapezoid(tails[before]*response[before,None],grid[before],axis=0)
           +np.trapezoid(tails[after]*response[after,None],grid[after],axis=0))
    long=short.copy()
    long[bg]+=terms@np.linalg.pinv(terrain[bg])
    return short/vb,long/vb


def aperture(image,mask,xy,scale,saturation=None):
    if not np.isfinite(xy).all():
        return None,"OUTSIDE"
    cx,cy=xy
    ix,iy=round(cx),round(cy)
    half=int(np.ceil((SKY[1]+1)/scale))
    if ix-half<0 or iy-half<0 or ix+half>=image.shape[1] or iy+half>=image.shape[0]:
        return None,"EDGE"
    cut=(slice(iy-half,iy+half+1),slice(ix-half,ix+half+1))
    data=image[cut].astype(float)
    nominal=mask[cut]&np.isfinite(data)
    px,py=np.meshgrid(np.arange(ix-half,ix+half+1),np.arange(iy-half,iy+half+1))
    dx,dy=(px-cx)*scale,(py-cy)*scale
    rad=np.hypot(dx,dy)
    ann=(rad>=SKY[0])&(rad<=SKY[1])
    if (ann&nominal).sum()<.85*ann.sum():
        return None,"ANNULUS_MASK"
    center=(rad<=1.5)&nominal
    bg=np.median(data[ann&nominal])
    if saturation is not None and np.max(data[center],initial=-np.inf)>=saturation:
        return None,"SATURATION"
    signal=(data[center]-bg).clip(min=0)
    if signal.sum()<=0:
        return None,"NO_CENTROID"
    delta=np.array([signal@dx[center],signal@dy[center]])/signal.sum()
    if np.linalg.norm(delta)>.75:
        return None,"CENTER_OFFSET"
    ax,ay=dx-delta[0],dy-delta[1]
    distance=np.hypot(ax,ay)
    region=distance<=RADII[-1]+.72*scale
    if not nominal[region].all():
        return None,"APERTURE_MASK"
    x,y=ax/6.5,ay/6.5
    basis=np.stack((np.ones(x.shape),x,y,x*x,x*y,y*y),axis=-1)
    selector=(distance>=SKY[0])&(distance<=SKY[1])&nominal
    selected=np.flatnonzero(selector)
    population=len(selected)
    for _ in range(4):
        coeff,_,dim,_=np.linalg.lstsq(basis.reshape((-1,6))[selected],data.ravel()[selected],rcond=None)
        if dim!=6 or len(selected)<.65*population:
            return None,"BACKGROUND_FIT"
        sky=basis@coeff
        dev=(data-sky).ravel()[selected]
        median=np.median(dev)
        noise=1.4826*np.median(np.abs(dev-median))
        if noise<=1e-10:
            break
        new=selected[np.abs(dev-median)<=3.5*noise]
        if len(new)==len(selected):
            break
        selected=new
    residual=(data-sky)[region]
    sub=((np.arange(7)+.5)/7-.5)*scale
    rr=(ax[region][:,None,None]+sub[None,:,None])**2+(ay[region][:,None,None]+sub[None,None,:])**2
    apertures=[np.mean(rr<=r*r,axis=(1,2)) for r in RADII]
    values=np.array([residual@a for a in apertures])
    if not (np.all(values>0) and values[-1]>=30*max(noise,1e-10)*np.sqrt(apertures[-1].sum())):
        return None,"APERTURE_SIGNAL"
    return dict(fluxes=values.tolist(),growth3to4=float(values[1]/values[2]),
                offsetArcsec=delta.tolist()),None


def main(cubes_dir,vphas_dir,output):
    prior=json.loads(pinned("BKL046-M8-MUSE-VPHAS-PuntoZero-20261208/riscontro.json"))
    manifest=json.loads(pinned("BKL046-M8-Pesi-Pixel-20261207/ingressi.json"))
    for name in ("ha-sci.fz","ha-conf.fz"):
        verify(vphas_dir/name,manifest[name]["sha256"])
    curve=np.asarray(json.loads(pinned("BKL046-M20-NB659-Segmento-C-20261207/segmenti.json"))
                     ["curves"]["B"]["points"],dtype=float).T
    with fits.open(BytesIO(pinned("BKL046-M20-VPHAS-Risposta-Halpha-20261207/vega.fits"))) as vf:
        vega=(vf[1].data["WAVELENGTH"].astype(float),vf[1].data["FLUX"].astype(float))
    sources,propagate=star_anchors()
    result={}
    with fits.open(vphas_dir/"ha-sci.fz") as science, fits.open(vphas_dir/"ha-conf.fz") as confidence:
        h=science[23].header
        obs_date=science[0].header["DATE-OBS"]
        obs_mjd=science[0].header["MJD-OBS"]
        photzp=float(h["PHOTZP"])
        need(science[23].name=="ESO_CCD_#79" and photzp==prior["photometryHeader"]["photzp"],"VPHAS_HEADER")
        geometry=WCS(h).celestial
        scale=float(np.sqrt(abs(np.linalg.det(geometry.pixel_scale_matrix))))*3600
        vx=np.column_stack(geometry.world_to_pixel(propagate(obs_mjd)))
        img=np.asarray(science[23].data)
        qm=confidence[science[23].name].data>=90
        conversion=1e-20*10**(.4*photzp)
        for i,entry in enumerate(muse["CUBES"],1):
            identity,expected,_=entry
            path=cubes_dir/f"MUSE-{i}-6500-6650.fits"
            verify(path,expected)
            with fits.open(path,memmap=True) as f:
                m=f[0].header
                mh=f["DATA"].header
                need(m["ARCFILE"]==identity+".fits" and mh["CTYPE3"]=="AWAV","MUSE_HEADER")
                date=m["DATE-OBS"]
                sky=WCS(mh).celestial
                ms=float(np.sqrt(abs(np.linalg.det(sky.pixel_scale_matrix))))*3600
                cube=f["DATA"].data
                variance=f["STAT"].data
                good=np.all(np.isfinite(cube)&np.isfinite(variance)&(variance>0),axis=0)
                wave=mh["CRVAL3"]+(np.arange(1,cube.shape[0]+1)-mh["CRPIX3"])*mh["CD3_3"]
                cut,affine=integrate_curve(wave,6562.8,curve,vega)
                effective=conversion*np.tensordot(affine,np.where(np.isfinite(cube),cube,0.),axes=(0,0))
                truncated=conversion*np.tensordot(cut,np.where(np.isfinite(cube),cube,0.),axes=(0,0))
                mx=np.column_stack(sky.world_to_pixel(propagate(m["MJD-OBS"])))
                bounds=(mx[:,0]>=0)&(mx[:,1]>=0)&(mx[:,0]<cube.shape[2])&(mx[:,1]<cube.shape[1])
                candidates=[]
                for k in np.flatnonzero(bounds):
                    row=sources[k]
                    val,verror=aperture(img,qm,vx[k],scale,saturation=40000)
                    spectral,serror=aperture(effective,good,mx[k],ms)
                    truncated_value,terror=aperture(truncated,good,mx[k],ms)
                    record=dict(sourceId=row["source_id"],g=float(row["phot_g_mean_mag"]),
                                reasons=[verror,serror,terror])
                    if not (verror or serror or terror):
                        ratio=np.array(val["fluxes"])/np.array(spectral["fluxes"])
                        ratio_no_tail=np.array(val["fluxes"])/np.array(truncated_value["fluxes"])
                        record.update(vphas=val,expected=spectral,expectedWithoutTails=truncated_value,
                                      observedOverPredicted=ratio.tolist(),observedOverTruncated=ratio_no_tail.tolist(),
                                      bothGrowthStable=all(.9<=t["growth3to4"]<=1.1 for t in (val,spectral)))
                    candidates.append(record)
            usable=[r for r in candidates if not any(r["reasons"])]
            stable=[r for r in usable if r["bothGrowthStable"]]
            result[identity]=dict(museObservationDate=date,attempted=len(candidates),usable=len(usable),
                stable=len(stable),rows=candidates,
                aperture4AllRatiosP05P50P95=summary([r["observedOverPredicted"][2] for r in usable]) if usable else None,
                aperture4StableRatiosP05P50P95=summary([r["observedOverPredicted"][2] for r in stable]) if stable else None)
    all_stable={r["sourceId"] for item in result.values() for r in item["rows"] if r.get("bothGrowthStable")}
    report=dict(schema="BKL046_M8_VPHAS_CCD79_GAIA_POINT_SOURCE_ZERO_POINT_CONTROL_V1",pins=PINS,
                vphasObservationDate=obs_date,vphasProduct=vphas_dir.joinpath("ha-sci.fz").name,
                photometricPointZero=photzp,vegaMagnitudeScenario=0.,skyAnnulusArcsec=SKY,
                radiiArcsec=RADII, stableGrowthInterval=[.9,1.1],minimumGaiaIsolationArcsec=8.,
                minimumApertureSNRProxy=30.,uniqueStableSources=len(all_stable),
                atmosphericOrTemporalVariabilityModeled=False, calibratedDiffuseFlux=False,
                scientificClosures=0,nativeExecutions=0,byCube=result)
    with output.open("x",encoding="utf-8",newline="\n") as out:
        json.dump(report,out,sort_keys=True,indent=2,allow_nan=False)
        out.write("\n")


if __name__=="__main__":
    main(*(Path(x) for x in sys.argv[1:]))
