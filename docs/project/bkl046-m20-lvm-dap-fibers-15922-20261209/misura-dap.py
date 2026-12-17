import csv
from hashlib import file_digest
import json
from pathlib import Path
import sys

from astropy.coordinates import SkyCoord
from astropy.io import fits
import astropy.units as u
import numpy as np


LINES={"6548":("[NII]_6548.05",6548.05),"6563":("Halpha_6562.85",6562.85),"6583":("[NII]_6583.45",6583.45)}
DAP="af6695b7d0a94dd2ca2641e8d8401bdac34df29c220e645b0420947b11da4658"
APERTURE=17.65


def pinned(path,want):
    with path.open("rb") as stream:
        assert file_digest(stream,"sha256").hexdigest()==want,path.name
    return path


def coverage(sky,coords):
    result=np.zeros(sky.size,dtype=bool)
    nearest=np.empty(sky.size)
    for start in range(0,sky.size,256):
        block=sky[start:start+256,None].separation(coords[None,:]).arcsec
        n=block.min(axis=1)
        result[start:start+len(n)]=n<=APERTURE
        nearest[start:start+len(n)]=n
    return result,nearest


def summarize(np_f,np_e,pm_f,pm_e,window):
    output={}
    for cutoff in (3,5,10):
        np_ok=window&np.all(np.isfinite(np_f)&np.isfinite(np_e)&(np_e>0)&(np_f>=cutoff*np_e),axis=1)
        pm_ok=window&np.all(np.isfinite(pm_f)&np.isfinite(pm_e)&(pm_e>0)&(pm_f>=cutoff*pm_e),axis=1)
        both=np_ok&pm_ok
        record=dict(nonParametricCount=int(np_ok.sum()),parametricCount=int(pm_ok.sum()),commonCount=int(both.sum()))
        if both.any():
            np_ratio=np_f[both,2]/np_f[both,1]
            pm_ratio=pm_f[both,2]/pm_f[both,1]
            def q(a):
                return np.quantile(a,[.1,.5,.9]).tolist()
            record.update(nonParametric6583ToHalphaP10P50P90=q(np_ratio),parametric6583ToHalphaP10P50P90=q(pm_ratio),
                          nonParametric6548ToHalphaP10P50P90=q(np_f[both,0]/np_f[both,1]),
                          nonParametricDoubletRatioP10P50P90=q(np_f[both,2]/np_f[both,0]),
                          parametricDoubletRatioP10P50P90=q(pm_f[both,2]/pm_f[both,0]),
                          methodRatioDifferenceP10P50P90=q(np_ratio-pm_ratio),
                          methodsWithinTenPercent=int((np.abs(np_ratio-pm_ratio)<=.1*np_ratio).sum()))
        output[str(cutoff)]=record
    return output


def main(work,base,dest,table):
    path=pinned(work/"dap-mirror.fits",DAP)
    assert path.stat().st_size==57582720
    qa=fits.getdata(pinned(base/"qa-trifid.fits","6f3266b7c130de7e5d977a17a9a70c8796bd1d6fe9244515324e4259b8163037"),"QA")
    q,=qa[qa["expnum"]==15922]
    assert q["qa_absflux"]==q["qa_skycont_sub"]=="MAJOR ISSUE"
    with fits.open(path,memmap=True) as hdus:
        hdr=hdus[0].header
        assert (hdr["EXPOSURE"],hdr["MJD"],hdr["TILE_ID"])==(15922,60409,1050249)
        assert hdr["FILENAME"]=="lvmSFrame-00015922.fits"
        pt,np_tab,pm=(hdus[key].data for key in ("PT","NP_ELINES_R","PM_ELINES"))
        assert len(pt)==1754 and len(set(pt["id"]))==len(pt)
        assert np.all(pt["exposure"]==15922) and np.all(pt["mask"]==1)
        assert np.array_equal(pt["id"],np_tab["id"])
        assert [f"15922.{i}" for i in pt["fiberid"]]==list(pt["id"])
        flux=np.column_stack([np_tab["flux_"+v[0]] for v in LINES.values()])
        err=np.column_stack([np_tab["e_flux_"+v[0]] for v in LINES.values()])
        pm_columns=[]
        pm_errors=[]
        for _,wl in LINES.values():
            pick=pm[(pm["model"]=="eline")&np.isclose(pm["wl"],wl,atol=.01,rtol=0)]
            assert len(pick)==len(pt) and np.array_equal(pick["id"],pt["id"])
            pm_columns.append(pick["flux"])
            pm_errors.append(pick["e_flux"])
        pm_f=np.column_stack(pm_columns)
        pm_e=np.column_stack(pm_errors)
        ra,dec,fiber=np.asarray(pt["ra"]),np.asarray(pt["dec"]),np.asarray(pt["fiberid"])
    center=SkyCoord(270.675,-22.971666666666668,unit="deg")
    coords=SkyCoord(ra,dec,unit="deg")
    dx,dy=center.spherical_offsets_to(coords)
    offset=np.maximum(np.abs(dx.arcsec),np.abs(dy.arcsec))
    window=offset<=450
    near=offset<=450+APERTURE
    good=coords[near]
    x,y=np.meshgrid(*[np.linspace(-450,450,129)]*2)
    grid=center.spherical_offsets_by(x.ravel()*u.arcsec,y.ravel()*u.arcsec)
    grid_covered,_=coverage(grid,good)
    nearest=center.separation(coords).arcsec
    idx=int(nearest.argmin())
    fer=[]
    for target in ((270.629199,-22.98601),(270.635639,-22.9844)):
        distance=SkyCoord(*target,unit="deg").separation(coords).arcsec
        i=int(distance.argmin())
        fer.append(dict(coordinate=target,nearestFiber=int(fiber[i]),distanceArcsec=float(distance[i]),
                        insideAperture=bool(distance[i]<=APERTURE),
                        pointVersusApertureComparisonQualified=False))
    with table.open("x",encoding="utf-8",newline="\n") as out:
        writer=csv.writer(out,lineterminator="\n")
        writer.writerow(["fiber","raDeg","decDeg","line","fluxNP","errorNP","fluxPM","errorPM"])
        for i in np.flatnonzero(window):
            for j,label in enumerate(LINES):
                writer.writerow([int(fiber[i]),float(ra[i]),float(dec[i]),label,
                                 *[float(v) if np.isfinite(v) else "" for v in (flux[i,j],err[i,j],pm_f[i,j],pm_e[i,j])]])
    report=dict(schema="BKL046_M20_LVM_DAP_RELATIVE_LINES_V1",exposure=15922,dapSha256=DAP,qaBitmask=str(q["qa_bitmask"]),
                fibersDelivered=len(fiber),fiberCentersInsideSquare=int(window.sum()),apertureRadiusArcsec=APERTURE,
                gridSamples=grid.size,gridSamplesInFiberAperture=int(grid_covered.sum()),
                nearestFiberToCenter=dict(id=int(fiber[idx]),distanceArcsec=float(nearest[idx]),covered=bool(nearest[idx]<=APERTURE)),
                ferosPointings=fer,commonLineSupport=summarize(flux,err,pm_f,pm_e,window),
                absoluteFluxTransferQualified=False, methodsAreIndependent=False,nativeExecutions=0,scientificClosures=0)
    with dest.open("x",encoding="utf-8",newline="\n") as out:
        json.dump(report,out,sort_keys=True,allow_nan=False,indent=2)
        out.write("\n")


if __name__=="__main__":
    main(*(Path(v) for v in sys.argv[1:]))
