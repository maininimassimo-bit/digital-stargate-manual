import csv
from collections import Counter
from hashlib import file_digest
import json
from pathlib import Path
import sys

from astropy.coordinates import FK5, SkyCoord
from astropy.io import fits
from astropy.time import Time
import astropy.units as u
import numpy as np


def pinned(path,want):
    with path.open("rb") as stream:
        assert file_digest(stream,"sha256").hexdigest()==want,path.name
    return path


def polygon(nodes,x,y):
    # Ray crossing in a small tangent-coordinate window.
    inside=np.zeros(x.shape,dtype=bool)
    for (a,b),(c,d) in zip(nodes,np.roll(nodes,-1,axis=0),strict=True):
        if b!=d:
            inside ^= ((b>y)!=(d>y)) & (x < (c-a)*(y-b)/(d-b)+a)
    return inside


def muse_coverage(rows,center):
    axis=np.linspace(-450,450,129)
    x,y=np.meshgrid(axis,axis)
    samples=center.spherical_offsets_by(np.r_[0,x.ravel()]*u.arcsec,np.r_[0,y.ravel()]*u.arcsec)
    sx,sy=center.spherical_offsets_to(samples)
    count=np.zeros(samples.size,dtype=bool)
    results=[]
    for row in rows:
        words=row["s_region"].split()
        assert words[:2]==["POLYGON","J2000"]
        vectors=np.asarray([float(t) for t in words[2:]]).reshape(-1,2)
        points=SkyCoord(vectors[:,0],vectors[:,1],unit="deg",frame=FK5(equinox=Time("J2000"))).icrs
        px,py=center.spherical_offsets_to(SkyCoord(points.ra.deg,points.dec.deg,unit="deg"))
        mask=polygon(np.column_stack((px.arcsec,py.arcsec)),sx.arcsec,sy.arcsec)
        count|=mask
        results.append(dict(id=row["dp_id"],centerInside=bool(mask[0]),gridPoints=int(mask[1:].sum()),
                            resolvingPower=float(row["em_res_power"])))
    return dict(cubes=results,gridSamples=129**2,anyFootprintAtCenter=bool(count[0]),gridUnion=int(count[1:].sum()))


def line_measure(wave,flux,ref):
    offsets=wave-ref
    local=(np.abs(offsets)>=2)&(np.abs(offsets)<=4)
    assert local.sum()>100 and np.isfinite(flux[local]).all()
    design=np.column_stack((np.ones(local.sum()),offsets[local]))
    a,b=np.linalg.lstsq(design,flux[local],rcond=None)[0]
    noise=float(np.median(np.abs(flux[local]-a-b*offsets[local]))*1.4826)
    result={}
    for half in (.6,1.,1.4):
        sel=np.abs(offsets)<=half
        assert sel.sum()>30 and np.isfinite(flux[sel]).all()
        intensity=flux[sel]-a-b*offsets[sel]
        result[str(half)]=float(np.trapezoid(intensity,wave[sel]))
    peak=np.flatnonzero(np.abs(offsets)<=1.4)
    maxi=peak[np.argmax(flux[peak]-a-b*offsets[peak])]
    return dict(integratedAduAngstrom=result,nominalAirAngstrom=ref,peakAngstrom=float(wave[maxi]),sidebandNoiseAdu=noise)


def spectra(work,center):
    out=[]
    manifest=json.loads((work/"feros-acquisizione.json").read_bytes())
    for item in manifest:
        with fits.open(pinned(work/item["file"],item["sha256"])) as hdus:
            ph,h=hdus
            assert ph.header["ARCFILE"]==item["id"]+".fits" and ph.header["OBJECT"]=="NGC_6514_hii"
            assert ph.header["FLUXCAL"]=="UNCALIBRATED" and ph.header["SPECSYS"]=="BARYCENT"
            assert h.columns["WAVE"].unit=="angstrom" and h.columns["FLUX"].unit=="adu"
            wave=h.data["WAVE"][0]
            flux=h.data["FLUX"][0]
            assert np.all(np.diff(wave)>0)
            result={label:line_measure(wave,flux,line) for label,line in (("nii6548",6548.05),("ha",6562.80),("nii6583",6583.45))}
            fluxes={k:v["integratedAduAngstrom"] for k,v in result.items()}
            ratio={width:dict(nii6583ToHalpha=fluxes["nii6583"][width]/fluxes["ha"][width],
                              nii6548ToHalpha=fluxes["nii6548"][width]/fluxes["ha"][width],
                              nii6583ToNii6548=fluxes["nii6583"][width]/fluxes["nii6548"][width])
                   for width in fluxes["ha"]}
            sky=SkyCoord(ph.header["RA"],ph.header["DEC"],unit="deg")
            out.append(dict(product=item["id"],coord=[sky.ra.deg,sky.dec.deg],
                            separationFromCatalogCenterArcmin=float(sky.separation(center).arcmin),
                            date=ph.header["DATE-OBS"],fluxCal=ph.header["FLUXCAL"],lines=result,instrumentalRatios=ratio))
    assert len(out)==2
    return out


def main(work,dest):
    center=SkyCoord(270.675,-22.971666666666668,unit="deg")
    table=pinned(work/"risposta.csv","0dba55ab1dda21d6ed751003ee4e70c42f9a620db423cd68aa8f45e5e8230ad5")
    with table.open(encoding="utf-8-sig",newline="") as stream:
        rows=list(csv.DictReader(stream))
    assert len(rows)==45
    groups=Counter(row["instrument_name"] for row in rows)
    drp=fits.getdata(pinned(work/"drpall-verificato.fits","a9e9ad98a2dc9deb4a7359246c77e453aaf3430e37707ddcbdd13dfc6bea9970"),1)
    assert len(drp)==169
    ident=drp[drp["NGCname"]=="NGC6514"]
    assert len(ident)==1
    row=ident[0]
    assert (row["tileid"],row["expnum"],row["mjd"],row["drpqual"])==(1050249,15922,60409,0)
    qa=fits.getdata(pinned(work/"qa-trifid.fits","6f3266b7c130de7e5d977a17a9a70c8796bd1d6fe9244515324e4259b8163037"),"QA")
    test=qa[qa["expnum"]==row["expnum"]]
    flag,=test
    assert (flag["tileid"],flag["mjd"])==(row["tileid"],row["mjd"])
    quality={k:str(flag[k]) for k in qa.names if k.startswith("qa_")}
    assert quality["qa_absflux"]==quality["qa_skycont_sub"]=="MAJOR ISSUE"
    lvm=dict(expnum=int(row["expnum"]),mjd=int(row["mjd"]),tile=int(row["tileid"]),tileGroup=row["tilegrp"],
             qa=quality,location=row["location"],mappedFiberSpectraChecked=False)
    report=dict(schema="BKL046_M20_RESOLVED_LINE_REFERENCE_V1",groups=dict(groups),
                muse=muse_coverage((r for r in rows if r["instrument_name"]=="MUSE"),center),
                lvm=lvm,feros=spectra(work,center),absoluteFluxTransferQualified=False,
                nativeExecutions=0,scientificClosures=0)
    with dest.open("x",encoding="utf-8",newline="\n") as out:
        json.dump(report,out,sort_keys=True,allow_nan=False,indent=2)
        out.write("\n")


if __name__=="__main__":
    main(*(Path(v) for v in sys.argv[1:]))
