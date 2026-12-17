from hashlib import file_digest,sha256
import json
from pathlib import Path
import sys


def main():
    directory,runtime,archive=map(Path,sys.argv[1:])
    sys.path.insert(0,str(runtime))
    import numpy as np
    from astropy.coordinates import SkyCoord
    from astropy import units as u
    from astropy.io import fits
    from astropy.wcs import WCS

    prior_path=archive/"BKL046-30Dor-MUSE-canali-Halpha-20261203"/"riscontro.json"
    baseline=prior_path.read_bytes()
    if sha256(baseline).hexdigest()!="3d27fd2459ea2d82e3454b83b1213cf292d2a80e3cf93cc38b61b99250966846":
        raise ValueError("Historical spectra differ")
    target,=[r for r in json.loads(baseline)["rows"] if r["pixel"]==[224,288]]
    cube=archive/"BKL046-30Dor-MUSE-cubo-ESO-20261203"/"ADP.2016-07-14T14-17-17.826.fits"
    with cube.open("rb") as stream:
        if file_digest(stream,"sha256").hexdigest()!="c8c26b9698ad05b9aa9cf030da85e43c91c877dea4d75bf692b071263d3686a1":
            raise ValueError("Different reference cube")
    with fits.open(cube,memmap=True) as hdus:
        wcsa=WCS(hdus["DATA"].header).celestial
        gridx,gridy=np.meshgrid(np.arange(222,227),np.arange(286,291))
        footprint=wcsa.pixel_to_world(gridx.ravel(),gridy.ravel())
    center=SkyCoord(ra=84.64284925734249*u.deg,dec=-69.10196717518609*u.deg)
    axis=np.arange(-8,8.125,.25)
    x,y=[v.ravel() for v in np.meshgrid(axis,axis)]
    rad=np.hypot(x,y)
    angular=SkyCoord(lon=x*u.arcsec,lat=y*u.arcsec,frame=center.skyoffset_frame()).icrs
    refs=json.loads((directory/"acquisizione.json").read_bytes())
    if len(refs)!=6 or any("sha256" not in row for row in refs):
        raise ValueError("Replica dataset incomplete")
    wavelength=np.asarray(target["wavelength"])
    profile=np.asarray(target["summedResidual"])
    line_center=6562.80*(1+target["n6583VelocityKmS"]/299792.458)
    dark_channel=int(np.argmin(abs(wavelength-6568.74)))
    reports=[]
    coverage_by_product={}
    for row in refs:
        file=directory/row["leaf"]
        if file.stat().st_size!=row["bytes"] or sha256(file.read_bytes()).hexdigest()!=row["sha256"]:
            raise ValueError("Different cutout")
        with fits.open(file,checksum=True) as hdus:
            data,stat=hdus["DATA"],hdus["STAT"]
            p,h=hdus[0].header,data.header
            if (p["INSTRUME"],p["PROG_ID"],p["SPECSYS"],h["CTYPE3"],h["CUNIT3"])!=("MUSE","60.A-9351(A)","BARYCENT","AWAV","Angstrom") or data.shape!=stat.shape:
                raise ValueError("Unexpected MUSE product")
            hdr_wcs=WCS(h).celestial
            wave=h["CRVAL3"]+(np.arange(data.shape[0])+1-h["CRPIX3"])*h["CD3_3"]
            def sample(sky,channels):
                px,py=hdr_wcs.world_to_pixel(sky)
                valid=np.isfinite(px)&np.isfinite(py)
                ix=np.rint(np.where(valid,px,-1)).astype(int)
                iy=np.rint(np.where(valid,py,-1)).astype(int)
                ii=np.flatnonzero(valid&(ix>=0)&(iy>=0)&(ix<data.shape[2])&(iy<data.shape[1]))
                science=data.data[channels][:,iy[ii],ix[ii]]
                noise=stat.data[channels][:,iy[ii],ix[ii]]
                good=(np.isfinite(science)&np.isfinite(noise)&(noise>0)).all(axis=0)
                usable=ii[good]
                return usable,science[:,good],set(zip(ix[usable].tolist(),iy[usable].tolist()))
            valid,_,_=sample(angular,(wave>=6540)&(wave<=6600))
            mask=np.zeros(len(rad),dtype=bool)
            mask[valid]=True
            coverage_by_product[row["label"]]=mask
            enough=(rad<=3,rad<=5,(rad>=6)&(rad<=8))
            fractions=[float((mask&q).sum()/q.sum()) for q in enough]
            select=abs(wave-line_center)<=10
            if len(wave[select]) != len(wavelength) or not np.allclose(wave[select],wavelength,rtol=0,atol=.015):
                raise ValueError("Different wavelength sample centers")
            usable,values,unique=sample(footprint,select)
            info=dict(label=row["label"],archiveId=row["archiveId"],coverage=fractions,
                      exposureSeconds=p["EXPTIME"],patchSamples=len(usable),distinctSpaxels=len(unique))
            if len(usable)==len(unique)==25:
                dx=wave[select]-line_center
                side=(abs(dx)>=6)&(abs(dx)<=10)
                basis=np.column_stack([np.ones(len(dx)),dx])
                coefs=np.linalg.lstsq(basis[side],values[side],rcond=None)[0]
                residual=values-basis@coefs
                totals=residual.sum(axis=1)
                masks=(abs(dx)<=1.25, (abs(dx)>1.25)&(abs(dx)<=3.75))
                info.update(summedResidual=totals.tolist(),negativeAt6568_74=int((residual[dark_channel]<0).sum()),
                            coreWingIntegral=[float(totals[m].sum()*h["CD3_3"]) for m in masks],
                            correlationWithA826=float(np.corrcoef(profile[abs(dx)<=5],totals[abs(dx)<=5])[0,1]))
            reports.append(info)
            print({k:v for k,v in info.items() if k!="summedResidual"})
    union={group:np.logical_or.reduce([mask for name,mask in coverage_by_product.items() if name.startswith(group)])
           for group in ("A","C")}
    fractions=lambda keep:[float((keep&a).sum()/a.sum()) for a in enough]
    result=dict(schema="BKL046_30DOR_MUSE_SHORT_EXPOSURES_V1",historicalChannelReportSha256=sha256(baseline).hexdigest(),
                rows=reports,unionByField={g:fractions(mask) for g,mask in union.items()},
                allCutoutsUnion=fractions(union["A"]|union["C"]),sha256ByCutout={r["label"]:r["sha256"] for r in refs},
                commonImagingMaskApplied=False,photometricScaleQualified=False,nativeExecutions=0)
    with (directory/"riscontro.json").open("x", encoding="utf-8", newline="\n") as out:
        json.dump(result,out,indent=2,allow_nan=False)
        out.write("\n")


if __name__=="__main__":
    main()
