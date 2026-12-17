import copy
import csv
import hashlib
import json
from pathlib import Path
import sys
import warnings

from astropy.io import fits
from astropy.wcs import FITSFixedWarning, WCS
import numpy as np


def pinned(path, sha):
    raw=path.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=sha:
        raise ValueError(f"{path.name}: digest differs")
    return raw


def area(wcs,x,y,step):
    sampled=np.concatenate([np.column_stack((x+step,y)),np.column_stack((x-step,y)),
                            np.column_stack((x,y+step)),np.column_stack((x,y-step))])
    coords=np.array(wcs.all_pix2world(sampled,0))
    xp,xm,yp,ym=np.split(coords,4)
    d_ra=lambda a,b: ((a-b+180)%360)-180
    scale=3600/(2*step)
    cosdec=np.cos(np.deg2rad(coords[:,1].mean()))
    dx,dy=d_ra(xp[:,0],xm[:,0])*cosdec*scale,d_ra(yp[:,0],ym[:,0])*cosdec*scale
    ex,ey=(xp[:,1]-xm[:,1])*scale,(yp[:,1]-ym[:,1])*scale
    return abs(dx*ey-dy*ex)


def ee_function(raw):
    table={row["FILTER"]:row for row in csv.DictReader(raw.decode("ascii").splitlines())}
    def ee(filter_name, radius):
        row=table[filter_name]
        xs,ys=zip(*[(float(k.split("#")[1]),float(v)) for k,v in row.items() if k.startswith("APER#")])
        if radius<xs[0] or radius>xs[-1]:
            raise ValueError("EE outside tabulated interval")
        return float(np.interp(radius,xs,ys))
    return ee


def adjust(image,record,input_dir,ee):
    path=input_dir/record["file"]
    raw=pinned(path,record["sha256"])
    assert len(raw)==record["size"]
    with fits.open(path,memmap=False) as ff:
        primary=ff[0].header
        sci,=[r for r in ff if r.name=="SCI"]
        assert sci.header["CCDCHIP"]==image["chip"]==2
        wcs=WCS(sci.header,fobj=ff)
        x0,y0=map(round,image["predictedXY"])
        yy,xx=np.mgrid[y0-19:y0+20,x0-19:x0+20]
        bounds=np.s_[y0-19:y0+20,x0-19:x0+20]
        a=area(wcs,xx.ravel(),yy.ravel(),.5).reshape(xx.shape)
        b=area(wcs,xx.ravel(),yy.ravel(),.25).reshape(xx.shape)
        derivative_difference=float(np.max(abs(a/b-1)))
        if np.any(~np.isfinite(b)) or np.any(b<=0) or derivative_difference>1e-4:
            raise ValueError("WCS pixel area derivative failed step-size control")
        pam=b/.04**2
        pixels=sci.data[bounds].astype(float)
        sig=ff["ERR",sci.ver].data[bounds].astype(float)
        dq=ff["DQ",sci.ver].data[bounds]
        valid=(dq==0)&np.isfinite(pixels)&np.isfinite(sig)&(sig>0)
        factors=[]
        for method,rows in image["apertures"].items():
            centre=image["predictedXY"] if method=="gaia" else image["peakXY"]
            rad=np.hypot(xx-centre[0],yy-centre[1])
            sky=(rad>=12)&(rad<=16)&valid
            background=np.median(pixels[sky])
            sigma_bg=1.253*np.median(sig[sky])/np.sqrt(sky.sum())
            for row in rows:
                core=rad<=row["radiusPixel"]
                assert row["corePixels"]==core.sum() and row["skyValidPixels"]==sky.sum()
                if "densityProxy" not in row:
                    continue
                assert not np.any(core&~valid)
                old_count=np.sum(pixels[core]-background)
                assert abs(old_count-row["netElectrons"])<1e-8
                weighted=np.sum((pixels[core]-background)*pam[core])
                weighted_err=np.sqrt(np.sum((sig[core]*pam[core])**2)+(sigma_bg*pam[core].sum())**2)
                equivalent_radius=float(np.sqrt(np.mean(b[core]))*row["radiusPixel"])
                fraction=ee(image["band"],equivalent_radius)
                flam=image["photflamHeader"]/primary["EXPTIME"]
                row.update(densityProxy=float(weighted*flam/fraction),
                           sigmaDiagonalDensityProxy=float(weighted_err*flam/fraction))
                factors.append(dict(centerMethod=method, radiusPixel=row["radiusPixel"],
                                    meanRelativePixelArea=float(np.mean(pam[core])),
                                    equivalentRadiusArcsec=equivalent_radius, eeFraction=fraction))
        return dict(wcsDerivativeRelativeStepDifference=derivative_difference, corrections=factors)


def main():
    directory, prior, output=map(Path,sys.argv[1:])
    warnings.filterwarnings("ignore",category=FITSFixedWarning)
    prior_sha="d2ddd4cb24605e2a6d5ca8c4c4dac0c1aacd0defcf4e83809c21e3afd58c4d0a"
    base=json.loads(pinned(prior/"riscontro-consolidato.json",prior_sha))
    plan=json.loads(pinned(prior/"piano.json","5e4e93328ab376eb7aa79d848cfd48cc977c3c8c6015d28cc1abfc950ad2c289"))
    manifesto=json.loads(pinned(prior/"acquisizione.json","4e9a3a5aed9c0c773c782247dec3a27a5223813b31860789371b80ed691c9400"))
    ee_pin="57dfa01d79a27d4dd16bb69ee03ecc7bd104c7b2df1ab8ca0b7f8ef450f311e2"
    ee=ee_function(pinned(directory/"wfc3uvis2_aper_007_syn.csv",ee_pin))
    engine=pinned(prior/"misura.py","71148f2dce71d151bc6d1989eb6a1ca8ebdc34092844a9a82bf62603b3b2b606")
    source={"__name__":"historical_comparison"}
    exec(compile(engine,"frozen-hst-apertures","exec"),source)
    corrected=copy.deepcopy(base["files"])
    corrections={r["band"]:adjust(corrected[r["band"]],r,prior,ee) for r in manifesto}
    comparisons=source["compare"](corrected,plan)
    contrasts=[]
    for old,new in zip(base["contrasts"],comparisons,strict=True):
        key=("band","anchors","centerMethod","radiusPixel")
        assert all(old[k]==new[k] for k in key)
        if "excessFraction" in old:
            new["priorExcessFraction"]=old["excessFraction"]
            new["excessChangePercentagePoints"]=100*(new["excessFraction"]-old["excessFraction"])
        contrasts.append(new)
    data=dict(schema="BKL046_NGC1850_HST_UVIS2_APERTURE_AREA_CORRECTED_V1",
              apertureReportSha256=prior_sha, uvIs2EETableSha256=ee_pin,
              corrections=corrections, contrasts=contrasts, cteApplied=False,
              stellarAbsorptionEstimated=False, calibratedLineFluxMeasured=False)
    with output.open("x",encoding="utf-8",newline="\n") as f:
        json.dump(data,f,indent=2,allow_nan=False)
        f.write("\n")


if __name__=="__main__":
    main()
