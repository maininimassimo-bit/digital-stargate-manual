import csv
import hashlib
import io
import json
from pathlib import Path
import sys
import warnings

from astropy.io import fits
from astropy.time import Time
from astropy.wcs import FITSFixedWarning, WCS
import numpy as np
from scipy.ndimage import maximum_filter, median_filter, minimum_filter


def pin(path, expected):
    raw=path.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=expected:
        raise ValueError(f"{path.name}: inconsistent SHA-256")
    return raw


def pixels(catalogue, wcs, epoch):
    rows=[]
    for r in catalogue:
        if not all(r[key] for key in ("pmra","pmdec")):
            continue
        a,b,ap,bp=map(float,(r["ra"],r["dec"],r["pmra"],r["pmdec"]))
        xy=[a+ap*(epoch-2016)/(3_600_000*np.cos(np.deg2rad(b))),b+bp*(epoch-2016)/3_600_000]
        rows.append((float(r["phot_g_mean_mag"]),r["source_id"],xy))
    pix=wcs.all_world2pix([r[2] for r in rows],0)
    return sorted((g,sid,*map(float,xy)) for (g,sid,w),xy in zip(rows,pix,strict=True) if np.isfinite(xy).all())


def fitted_translation(train,observed,matches,reg):
    differences=(observed[None,:,:]-train[:,None,:]).reshape(-1,2)
    eligible=differences[np.linalg.norm(differences,axis=1)<=reg["maximumShiftPixel"]]
    cells,counts=np.unique(np.rint(eligible).astype(int),return_counts=True,axis=0)
    ordered=sorted(zip(counts,cells),key=lambda p:(-p[0],p[1][0],p[1][1]))[:40]
    results=[]
    for count,cell in ordered:
        shift=cell.astype(float)
        for _ in range(3):
            rows,peaks,residual=matches(train,observed,shift)
            if len(rows)<3:
                break
            shift=shift+np.median(residual,axis=0)
        rows,_,residual=matches(train,observed,shift)
        if len(rows)>=3:
            results.append((len(rows),-float(np.linalg.norm(residual,axis=1).mean()),*shift))
    if not results:
        raise ValueError("No plausible translation")
    best=max(results)
    shift=np.array(best[2:])
    alternative=max((r[0] for r in results if np.linalg.norm(np.array(r[2:])-shift)>2*reg["matchRadiusPixel"]),default=0)
    return shift,best[0],alternative


def profile(data,variance,wave,center,observed,band,settings):
    xx,yy=map(round,center)
    if xx<11 or yy<11 or xx+11>=data.shape[2] or yy+11>=data.shape[1]:
        return []
    y,x=np.mgrid[yy-11:yy+12,xx-11:xx+12]
    rad=np.hypot(x-center[0],y-center[1])
    excludes=np.ones(x.shape,dtype=bool)
    for ox,oy in observed:
        r=np.linalg.norm([ox-center[0],oy-center[1]])
        if 2<r<=13:
            excludes &= np.hypot(x-ox,y-oy)>2.2
    cube=data[:,yy-11:yy+12,xx-11:xx+12]
    errors=variance[:,yy-11:yy+12,xx-11:xx+12]
    valid=np.isfinite(cube)&np.isfinite(errors)&(errors>0)
    continuum=band["continuumBlue"]|band["continuumRed"]
    needed=continuum|band["lineAndWings"]
    geometry=[]
    for r in settings["aperturesPixel"]:
        core=rad<=r
        for ri,re in settings["skyAnnuliPixel"]:
            row=dict(aperturePixel=r,annulusPixel=[ri,re],corePixels=int(core.sum()))
            sky=(rad>=ri)&(rad<=re)&excludes
            good_sky=valid[:,sky]
            if not np.all(valid[needed][:,core]):
                row["status"]="INCOMPLETE_APERTURE"
                geometry.append(row)
                continue
            n=good_sky.sum(axis=1)
            if np.min(n[needed])<settings["minimumSkyPixelsPerChannel"]:
                row["status"]="INSUFFICIENT_BACKGROUND"
                geometry.append(row)
                continue
            background=np.nanmedian(np.where(good_sky,cube[:,sky],np.nan),axis=1)
            sigma_sky=1.253*np.nanmedian(np.where(good_sky,np.sqrt(errors[:,sky]),np.nan),axis=1)/np.sqrt(n)
            flux=cube[:,core].sum(axis=1)-core.sum()*background
            sig=np.sqrt(errors[:,core].sum(axis=1)+(core.sum()*sigma_sky)**2)
            signal=float(np.median(flux[continuum]/sig[continuum]))
            row.update(continuumMedianDiagonalSNR=signal,skyPixelsMinimum=int(n[needed].min()))
            if signal<settings["minimumContinuumSignalToNoise"]:
                row["status"]="CONTINUUM_SNR"
                geometry.append(row)
                continue
            xarr=wave-4870
            fit=np.polynomial.polynomial.polyfit(xarr[continuum],flux[continuum],deg=1,w=1/sig[continuum])
            base=np.polynomial.polynomial.polyval(xarr,fit)
            if not np.all(base[needed]>0):
                row["status"]="NONPOSITIVE_CONTINUUM"
                geometry.append(row)
                continue
            step=float(np.median(np.diff(wave)))
            widths={name:float(step*np.sum(1-flux[band[name]]/base[band[name]]))
                    for name in ("lineCore","lineAndWings")}
            row.update(status="MEASURED",equivalentWidthsAngstrom=widths,
                       normalizedProfile=[float(v) if np.isfinite(v) else None for v in flux/base])
            geometry.append(row)
    return geometry


def analyze(stars,target_ids,file,params,windows,helper):
    path,names,sha=file
    raw=pin(path,sha)
    with fits.open(io.BytesIO(raw),memmap=False) as ff:
        primary=ff[0].header
        hdr=ff["DATA"].header
        assert hdr["CTYPE3"]=="AWAV"
        data=ff["DATA"].data.astype(float)
        variance=ff["STAT"].data.astype(float)
        shape=data.shape
        wave=hdr["CRVAL3"]+(np.arange(shape[0])+1-hdr["CRPIX3"])*hdr["CD3_3"]
        band={name:(wave>=lo)&(wave<=hi) for name,(lo,hi) in windows.items()}
        continuum=band["continuumBlue"]|band["continuumRed"]
        with warnings.catch_warnings():
            warnings.filterwarnings("ignore",message="All-NaN slice encountered",category=RuntimeWarning)
            white=np.nanmedian(data[continuum],axis=0)
        wcs=WCS(hdr,naxis=2)
        epoch=Time((primary["MJD-OBS"]+primary["MJD-END"])/2,format="mjd").jyear
        allstars=pixels(stars,wcs,epoch)
        reg=params["registration"]
        field=[s for s in allstars if s[1] not in target_ids and s[0]<=reg["faintLimitG"] and
               8<s[2]<shape[2]-9 and 8<s[3]<shape[1]-9][:reg["maximumReferences"]]
        detected=helper["peaks"](white)[:,1:]
        observed=detected[:max(50,len(field)*3)]
        train,test=field[::2],field[1::2]
        train_xy,test_xy=(np.array([s[2:] for s in group]) for group in (train,test))
        shift,count,alternative=fitted_translation(train_xy,observed,helper["matches"],reg)
        i,j,residual=helper["matches"](test_xy,observed,shift)
        baseline,*_=helper["matches"](test_xy,observed,np.zeros(2))
        r=float(np.median(np.linalg.norm(residual,axis=1))) if len(i) else None
        scale=float(3600*np.sqrt(abs(np.linalg.det(wcs.pixel_scale_matrix))))
        accepted=(len(i)>=reg["minimumHeldOutMatches"] and r<=reg["maximumHeldOutMedianPixel"] and
                  count-alternative>=reg["minimumTrainingAdvantage"])
        registration=dict(accepted=accepted, shiftPixel=shift.tolist(),scaleArcsecPerPixel=scale,
                          trainingMatches=count,alternativeTrainingMatches=alternative,
                          trainingReferences=len(train),heldOutMatches=len(i),heldOutBefore=len(baseline),
                          heldOutMedianPixel=r,heldOutReferenceIds=[test[k][1] for k in i])
        out={}
        byid={s[1]:s[2:] for s in allstars}
        with warnings.catch_warnings():
            warnings.filterwarnings("ignore",category=RuntimeWarning)
            for identity in target_ids:
                if identity not in byid or not accepted:
                    out[identity]=dict(status="NO_VALID_REGISTRATION")
                    continue
                xy=np.array(byid[identity])+shift
                peaks=np.linalg.norm(detected-xy,axis=1)*scale
                if min(peaks)>reg["targetPeakMaximumOffsetArcsec"]:
                    out[identity]=dict(status="NO_CONTINUUM_PEAK",nearestPeakArcsec=float(min(peaks)),
                                       predictedXY=xy.tolist())
                    continue
                curves=profile(data,variance,wave,xy,detected,band,params)
                out[identity]=dict(status="MEASURED" if any(r["status"]=="MEASURED" for r in curves)
                                   else "NO_USABLE_PROFILE",nearestPeakArcsec=float(min(peaks)),
                                   predictedXY=xy.tolist(),apertures=curves)
        return dict(role=names,registration=registration, wavelengthAirAngstrom=wave.tolist(),targets=out)


def main():
    directory, acquisition, gaia_path, template, output=map(Path,sys.argv[1:])
    params=json.loads((directory/"piano-misura.json").read_bytes())
    original=json.loads(pin(acquisition/"acquisizione.json","199c59251152f4966dc1b14c83288910906c3d9d55d4af8de570da76695ed7ce"))
    overlap=json.loads(pin(acquisition/"intervalli.json","26c38f420c9fe4d28c2fd071adc38bb774a598880802a61cddad5e8396b1d72e"))
    frozen=json.loads(pin(acquisition/"piano.json","aa81e64bce20aaecb77147bdcf5fbc658e53b5c49d332008893932e80af63ce7"))
    stars=list(csv.DictReader(pin(gaia_path,frozen["gaiaCatalogueSHA256"]).decode().splitlines()))
    assert len(original["roster"])==10 and len(stars)==3308
    src=pin(template,"9509334988f2df9a1903766f818024a7f9b349c04d18b1d55ecf182be0c30752")
    helper=dict(__name__="fixed_registration",np=np,minimum_filter=minimum_filter,median_filter=median_filter,
                maximum_filter=maximum_filter)
    exec(compile(src,"frozen-registration","exec"),helper)
    assert params["registration"]["matchRadiusPixel"]==helper["MATCH_PIXELS"]
    warnings.filterwarnings("ignore",category=FITSFixedWarning)
    roles=("earlier","later","combined")
    result=[]
    for role in roles:
        f=overlap[role]
        result.append(analyze(stars,original["roster"],(acquisition/f["name"],role,f["sha256"]),params,
                              frozen["spectralWindowsAirAngstrom"],helper))
    data=dict(schema="BKL046_NGC1850_MUSE_HBETA_STELLAR_PROFILES_V1",
              planSha256=hashlib.sha256((directory/"piano-misura.json").read_bytes()).hexdigest(),
              results=result,stellarAbsorptionIsolatedFromNebularEmission=False,independentSpectrumQualified=False)
    with output.open("x",encoding="utf-8",newline="\n") as f:
        json.dump(data,f,indent=2,allow_nan=False)
        f.write("\n")


if __name__=="__main__":
    main()
