import csv
from hashlib import file_digest
import json
from pathlib import Path
import sys

from astropy.coordinates import SkyCoord
from astropy.io import fits
import astropy.units as u
import numpy as np


LINES={"nii6548":6549.86,"ha":6564.61,"nii6583":6585.27}
WINDOWS=(2.0,2.5,3.0)
APERTURE=17.65


def pinned(path,want):
    with path.open("rb") as stream:
        assert file_digest(stream,"sha256").hexdigest()==want,path.name
    return path


def local(wave,flux,ivar,mask,line,half):
    delta=wave-line
    side=(np.abs(delta)>=4.5)&(np.abs(delta)<=7.5)
    line_window=np.abs(delta)<=half
    assert side.sum()>=12 and line_window.sum()>=8
    use=side|line_window
    accept=np.isfinite(flux)&np.isfinite(ivar)&(ivar>0)&(mask==0)
    if not accept[use].all():
        return None
    d=np.column_stack((np.ones(side.sum()),delta[side]))
    weights=ivar[side]
    covariance=np.linalg.inv((d.T*weights)@d)
    coefficients=covariance@((d.T*weights)@flux[side])
    dd=np.column_stack((np.ones(line_window.sum()),delta[line_window]))
    residual=flux[line_window]-dd@coefficients
    dx=np.diff(wave[line_window])
    integrate=np.r_[dx[0]/2,(dx[:-1]+dx[1:])/2,dx[-1]/2]
    measurement=float(integrate@residual)
    baseline=integrate@dd
    sigma=float(np.sqrt((integrate**2)@(1/ivar[line_window])+baseline@covariance@baseline))
    if not np.isfinite(measurement) or not np.isfinite(sigma) or sigma<=0:
        return None
    return dict(flux=measurement,sigmaDiagonal=sigma,snrDiagonal=measurement/sigma)


def measure_rows(data,ids,selected):
    wave,flux,ivar,mask=(data[key].data for key in ("WAVE","FLUX","IVAR","MASK"))
    assert wave.ndim==1 and flux.shape==ivar.shape==mask.shape
    assert flux.shape[1]==wave.size and flux.shape[0]==len(ids) and np.all(np.diff(wave)>0)
    # Limit access to the red spectral segment while retaining original indexes.
    keep=(wave>=6539)&(wave<=6595)
    return {int(ids[i]):{str(w):{name:local(wave[keep],flux[i,keep],ivar[i,keep],mask[i,keep],line,w)
                                  for name,line in LINES.items()} for w in WINDOWS} for i in selected}


def quantiles(values):
    return [float(v) for v in np.quantile(values,[.1,.5,.9])] if len(values) else None


def main(work,base,dest,table,cutout):
    source=json.loads((work/"acquisizione.json").read_bytes())
    raw=pinned(work/"lvm15922.fits",source["sha256"])
    assert raw.stat().st_size==source["bytes"]==511810560
    qa=fits.getdata(pinned(base/"qa-trifid.fits","6f3266b7c130de7e5d977a17a9a70c8796bd1d6fe9244515324e4259b8163037"),"QA")
    q,=qa[qa["expnum"]==15922]
    assert q["qa_absflux"]==q["qa_skycont_sub"]=="MAJOR ISSUE"
    center=SkyCoord(270.675,-22.971666666666668,unit="deg")
    with fits.open(raw,memmap=True) as hdus:
        hdr=hdus[0].header
        assert (hdr["EXPOSURE"],hdr["MJD"],hdr["TILE_ID"])==(15922,60409,1050249)
        assert hdr["FILENAME"]=="lvmSFrame-00015922.fits"
        unit=hdus["FLUX"].header["BUNIT"]
        slit=hdus["SLITMAP"].data
        ids=np.asarray(slit["fiberid"])
        assert np.array_equal(ids,np.arange(1,len(ids)+1)), ids[:4]
        ra,dec=np.asarray(slit["ra"]),np.asarray(slit["dec"])
        good=(np.char.lower(stripped(slit["targettype"]))=="science")&(slit["fibstatus"]==0)&np.isfinite(ra)&np.isfinite(dec)
        good_indices=np.flatnonzero(good)
        coords=SkyCoord(ra[good],dec[good],unit="deg")
        dra,ddec=center.spherical_offsets_to(coords)
        offsets=np.column_stack((dra.arcsec,ddec.arcsec))
        inside=np.max(np.abs(offsets),axis=1)<=450
        near=np.max(np.abs(offsets),axis=1)<=450+APERTURE
        candidates=good_indices[inside]
        fibers=measure_rows(hdus,ids,candidates)
        original_wave=hdus["WAVE"].data
        keep=(original_wave>=6539)&(original_wave<=6595)
        with cutout.open("xb") as stream:
            np.savez_compressed(stream, wave=original_wave[keep], fiber=ids[candidates],
                                ra=ra[candidates],dec=dec[candidates],
                                **{key:hdus[key.upper()].data[np.ix_(candidates,keep)]
                                   for key in ("flux","ivar","mask")})
        output=[]
        for i in candidates:
            fib=int(ids[i])
            output.append(dict(fiber=fib,ra=float(ra[i]),dec=float(dec[i]),lines=fibers[fib]))
        display=coords[near]
    x,y=np.meshgrid(*[np.linspace(-450,450,129)]*2)
    grid=center.spherical_offsets_by(x.ravel()*u.arcsec,y.ravel()*u.arcsec)
    rather=[]
    for start in range(0,len(grid),256):
        dist=grid[start:start+256,None].separation(display[None,:]).arcsec
        rather.extend(np.min(dist,axis=1)<=APERTURE)
    coverage=int(np.sum(rather))
    bins={}
    for width in WINDOWS:
        k=str(width)
        bins[k]={}
        for cutoff in (5,10):
            selection=[]
            for row in output:
                m=row["lines"][k]
                if all(value is not None and value["snrDiagonal"]>=cutoff for value in m.values()):
                    selection.append(m)
            bins[k][str(cutoff)]=dict(fibers=len(selection),nii6583ToHalphaP10P50P90=quantiles(
                         [m["nii6583"]["flux"]/m["ha"]["flux"] for m in selection]),
                    nii6583ToNii6548P10P50P90=quantiles([m["nii6583"]["flux"]/m["nii6548"]["flux"] for m in selection]))
    with table.open("x",encoding="utf-8",newline="") as out:
        writer=csv.writer(out,lineterminator="\n")
        writer.writerow(["fiber","raDeg","decDeg","halfWidthA","line","flux","sigmaDiagonal","snrDiagonal"])
        for f in output:
            for width,measure in f["lines"].items():
                for label,row in measure.items():
                    writer.writerow([f["fiber"],f["ra"],f["dec"],width,label,
                        *(row[key] for key in ("flux","sigmaDiagonal","snrDiagonal"))] if row is not None
                        else [f["fiber"],f["ra"],f["dec"],width,label,"","",""])
    report=dict(schema="BKL046_M20_LVM_SFRAME_LOCAL_LINES_V1",exposure=15922,
                sframeSha256=source["sha256"],fluxDensityUnit=unit,
                goodScienceFiberCount=int(good.sum()),fiberCentersInsideSquare=len(candidates),
                finiteApertureUnionSamples=coverage,squareSamples=129**2,apertureRadiusArcsec=APERTURE,
                centerInGoodFiberAperture=bool(center.separation(display).arcsec.min()<=APERTURE),
                summaries=bins, qccAbsoluteFlux=str(q["qa_absflux"]),qccSkyContinuum=str(q["qa_skycont_sub"]),
                absoluteFluxTransferQualified=False, spectralCovarianceModeled=False,nativeExecutions=0,scientificClosures=0)
    with dest.open("x",encoding="utf-8",newline="\n") as out:
        json.dump(report,out,sort_keys=True,allow_nan=False,indent=2)
        out.write("\n")


def stripped(value):
    return np.char.strip(np.asarray(value).astype(str))


if __name__=="__main__":
    main(*(Path(v) for v in sys.argv[1:]))
