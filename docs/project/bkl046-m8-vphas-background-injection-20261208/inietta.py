"""Measure recovery of known stellar flux on the real NB659 CCD79 background."""
import csv
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
import runpy
import sys

ROOT=Path("O:/")
PINS={
    "BKL046-M8-VPHAS-CASU-Aperture-20261208/riscontro.json":"049a30e805c3c799b9cc56587adb344e07930930178d1868814193cf2034bb7a",
    "BKL046-M8-MUSE-VPHAS-Stelle-20261208/verifica-stelle.py":"56c5edf0dd5c611534f49daf14d5d9737b60e12ce7f601947bc47f6a96fda3cd",
    "BKL046-M8-VPHAS-GaiaXP-20261208/riscontro.json":"13ef71bc3a4d355b9c79d0281b4cf628640b4f4df767b81506afa89d29464cf0",
}
APERTURES={"prior":((2.,3.,4.),(4.5,6.5)),
           "shortSky":((4.,6.,8.),(9.,12.)),
           "farSky":((4.,6.,8.),(12.,16.))}
PROFILES=("gaussian","moffat","halo15")
LEVELS=(80000.,160000.)


def need(condition,reason):
    if not condition:
        raise ValueError(reason)


def pinned(name):
    raw=(ROOT/name).read_bytes()
    need(sha256(raw).hexdigest()==PINS[name],"PIN:"+name)
    return raw


def summary(np, values):
    return [float(v) for v in np.percentile(values,[5,50,95],axis=0)] if len(values) else None


def sampled_profile(np, shape, center, scale, name):
    x,y=np.meshgrid(np.arange(shape[1]),np.arange(shape[0]))
    out=np.zeros(shape)
    offsets=(np.arange(5)+.5)/5-.5
    sigma=.48/2.3548200450309493
    beta=2.5
    alpha=.48/(2*np.sqrt(2**(1/beta)-1))
    for ox in offsets:
        for oy in offsets:
            r2=((x-center[0]+ox)*scale)**2+((y-center[1]+oy)*scale)**2
            core=np.exp(-r2/(2*sigma**2))/(2*np.pi*sigma*sigma)
            if name=="moffat":
                core=(beta-1)/(np.pi*alpha**2)*(1+r2/alpha**2)**(-beta)
            if name=="halo15":
                core=.85*core+.15*np.exp(-r2/(2*2.**2))/(2*np.pi*2.**2)
            out+=core*(scale**2/25)
    need(.995<out.sum()<1.001,"SYNTHETIC_STAMP_SUPPORT")
    return out


def evaluate(lib, data, quality, xy, scale, profile, flux):
    np=lib["np"]
    fn=lib["aperture"]
    env=fn.__globals__
    measures={}
    with_star=data+profile*flux
    pure=120.+profile*flux
    for label,(radii,sky) in APERTURES.items():
        env["RADII"],env["SKY"]=radii,sky
        pure_result,pure_reason=fn(pure,np.ones_like(quality),xy,scale)
        need(pure_reason is None,"PURE_PROFILE_CONTROL")
        observed,reason=fn(with_star,quality,xy,scale,40000.)
        record=dict(reason=reason,noiseFreeFraction=(np.array(pure_result["fluxes"])/flux).tolist())
        if reason is None:
            measured=np.array(observed["fluxes"])/flux
            record.update(realBackgroundFraction=measured.tolist(),
                          differenceAgainstPure=(measured-np.array(record["noiseFreeFraction"])).tolist())
        measures[label]=record
    env["RADII"],env["SKY"]=APERTURES["prior"]
    return measures


def main(raw_dir,output):
    name="BKL046-M8-MUSE-VPHAS-Stelle-20261208/verifica-stelle.py"
    pinned(name)
    lib=runpy.run_path(str(ROOT/name))
    np,fits,WCS,SkyCoord=(lib[x] for x in ("np","fits","WCS","SkyCoord"))
    expected=json.loads(lib["pinned"]("BKL046-M8-Pesi-Pixel-20261207/ingressi.json"))
    for leaf in ("ha-sci.fz","ha-conf.fz"):
        lib["verify"](raw_dir/leaf,expected[leaf]["sha256"])
    anchor=json.loads(pinned("BKL046-M8-VPHAS-GaiaXP-20261208/riscontro.json"))
    previous=json.loads(pinned("BKL046-M8-VPHAS-CASU-Aperture-20261208/riscontro.json"))
    stars=anchor["stars"]
    need(len(stars)==23 and set(stars)==set(previous["stars"]),"ANCHOR_ROSTER")
    catalog=list(csv.DictReader(StringIO(lib["pinned"](
        "BKL046-M8-ZTF-Gaia-Copertura-20261207/gaia.csv").decode("ascii"))))
    with fits.open(raw_dir/"ha-sci.fz") as science, fits.open(raw_dir/"ha-conf.fz") as conf:
        need(science[23].name=="ESO_CCD_#79","CCD")
        date=science[0].header["DATE-OBS"]
        need(date==anchor["vphasObservationDate"],"DATE")
        t=(science[0].header["MJD-OBS"]-(2457388.5-2400000.5))/365.25/3600000
        gaia=SkyCoord([float(r["ra"]) for r in catalog],[float(r["dec"]) for r in catalog],unit="deg")
        gaia=gaia.spherical_offsets_by(np.array([float(r["pmra"] or 0.) for r in catalog])*t*lib["units"].deg,
                                      np.array([float(r["pmdec"] or 0.) for r in catalog])*t*lib["units"].deg)
        wcs=WCS(science[23].header).celestial
        scale=float(np.sqrt(abs(np.linalg.det(wcs.pixel_scale_matrix))))*3600
        science_data=science[23].data
        quality=conf[science[23].name].data>=90
        half=int(np.ceil(18./scale))
        accepted_positions=[]
        sites=[]
        for key,row in stars.items():
            origin=SkyCoord(row["ra"],row["dec"],unit="deg")
            for bearing in (0,90,180,270):
                target=origin.directional_offset_by(bearing*lib["units"].deg,26.*lib["units"].arcsec)
                x,y=[float(v) for v in wcs.world_to_pixel(target)]
                ix,iy=round(x),round(y)
                item=dict(anchor=key,bearing=bearing,ra=float(target.ra.deg),dec=float(target.dec.deg))
                sites.append(item)
                if (ix-half<0 or iy-half<0 or ix+half>=science_data.shape[1] or iy+half>=science_data.shape[0]):
                    item["reason"]="EDGE"
                    continue
                nearest=float(np.min(target.separation(gaia).arcsec))
                item["catalogueClearanceArcsec"]=nearest
                if nearest<10.:
                    item["reason"]="CATALOGUED_SOURCE"
                    continue
                if any(np.hypot(x-u,y-v)*scale<4. for u,v in accepted_positions):
                    item["reason"]="OVERLAPPING_CENTERS"
                    continue
                accepted_positions.append((x,y))
                sl=(slice(iy-half,iy+half+1),slice(ix-half,ix+half+1))
                aperture_center=(x-(ix-half),y-(iy-half))
                data=np.asarray(science_data[sl],dtype=float)
                mask=quality[sl]
                profiles={}
                for name in PROFILES:
                    psf=sampled_profile(np,data.shape,aperture_center,scale,name)
                    profiles[name]={str(int(flux)):evaluate(lib,data,mask,aperture_center,scale,psf,flux)
                                    for flux in LEVELS}
                item.update(reason=None,profiles=profiles)
    used=[item for item in sites if item["reason"] is None]
    need(len(used)>=10,"BACKGROUND_SUPPORT")
    panels={}
    for name in PROFILES:
        panels[name]={}
        for flux in LEVELS:
            entries=[site["profiles"][name][str(int(flux))] for site in used]
            paired=[x for x in entries if all(not item["reason"] for item in x.values())]
            by_annulus={}
            for label in APERTURES:
                valid=[x[label] for x in entries if not x[label]["reason"]]
                same=[x[label] for x in paired]
                by_annulus[label]=dict(
                    retained=len(valid), paired=len(same),
                    outerRecoveredFraction=summary(np,[r["realBackgroundFraction"][-1] for r in same]),
                    outerPureCase=summary(np,[r["noiseFreeFraction"][-1] for r in same]),
                    outerBiasAgainstPure=summary(np,[r["differenceAgainstPure"][-1] for r in same]))
            panels[name][str(int(flux))]=by_annulus
    report=dict(schema="BKL046_M8_VPHAS_CCD79_PSF_INJECTION_BACKGROUND_V1",pins=PINS,
                scienceDate=date, candidateSites=len(sites),injectedSites=len(used),apertures=APERTURES,
                profiles=PROFILES,injectedCountsAdu=LEVELS, gaussianFwhmArcsec=.48,
                moffatBeta=2.5, haloSigmaArcsec=2.,haloFraction=.15,
                empiricalBackgroundFromUnchangedFrame=True, additionalPhotonNoiseInjected=False,
                profileMatchedToRealStars=False,absoluteDiffuseCalibrationAccepted=False,
                scientificClosures=0,nativeExecutions=0,panels=panels,sites=sites)
    with output.open("x",encoding="utf-8",newline="\n") as out:
        json.dump(report,out,sort_keys=True,indent=2,allow_nan=False)
        out.write("\n")


if __name__=="__main__":
    main(*(Path(x) for x in sys.argv[1:]))
