"""Crossmatch contemporaneous VPHAS+ stellar detections and validate relative colour transfer."""
from hashlib import file_digest
import json
from pathlib import Path
import sys


HERE=Path(__file__).resolve().parent
FILTERS={"ha":"NB_659","r":"r_SDSS","i":"i_SDSS"}
PINS={
    "ha-cat.fits":"57928570121cf29b4cf967f8a3497b0a15ac6612d03a2c6bd1e0abff79f1513f",
    "r-cat.fits":"0a96e1e6aaceb387aca1fa1e5e5f1f9d2a331fff1521457c2d3a362eede52a14",
    "i-cat.fits":"64eaa2fe29d265609c58bba64113c963c59e2d478547897eefcf032f8366e540",
}
DETECTORS=(85,86,87,88,93,94,95,96)


def need(condition,reason):
    if not condition:
        raise ValueError(reason)


def pinned(base,name):
    path=base/name
    with path.open("rb") as stream:
        need(file_digest(stream,"sha256").hexdigest()==PINS[name],"SOURCE:"+name)
    return path


def main(runtime,assets):
    sys.path.insert(0,str(runtime))
    import numpy as np
    from astropy.coordinates import SkyCoord
    from astropy.io import fits

    center=SkyCoord(269.8563740082,-24.6630973855,unit="deg")
    by_band, meta = {}, {}
    cosine=np.cos(center.dec.radian)
    for name,band in FILTERS.items():
        tables=[]
        with fits.open(pinned(assets,name+"-cat.fits")) as opened:
            head=opened[0].header
            need(head["FILTER"]==band and len(opened)==33,"CATALOGUE_FILTER")
            meta[name]=dict(date=head["DATE-OBS"],exposureSeconds=head["EXPTIME"],detectors={})
            for detector in DETECTORS:
                ext=opened[f"ESO_CCD_#{detector}"]
                a=ext.data
                h=ext.header
                zpt=h["MAGZPT"]
                sat=h["SATURATE"]
                need(h["PHOTSYS"]=="Vega" and ext.columns["RA"].unit==ext.columns["DEC"].unit=="RADIANS","PHOTOMETRIC_SYSTEM")
                coord=SkyCoord(np.asarray(a["RA"],dtype=float),np.asarray(a["DEC"],dtype=float),unit="rad")
                select=(center.separation(coord).deg<=.18) & np.isfinite(a["RA"]) & np.isfinite(a["DEC"])
                select &= (a["Classification"]==-1)&(a["Av_conf"]>=90)&(a["Error_bit_flag"]==0)
                select &= (a["Ellipticity"]<=.25)&(a["Peak_height"]>0)&(a["Peak_height"]<.8*sat)
                for k in (3,5):
                    flux,err=(np.asarray(a[f"Aper_flux_{k}{suffix}"],dtype=float) for suffix in ("","_err"))
                    select &= np.isfinite(flux)&np.isfinite(err)&(err>0)&(flux>=20*err)
                idx=np.where(select)[0]
                x=(coord.ra.deg[idx]-center.ra.deg)*3600*cosine
                y=(coord.dec.deg[idx]-center.dec.deg)*3600
                magnitudes=[zpt-h[f"APCOR{k}"]-2.5*np.log10(a[f"Aper_flux_{k}"][idx].astype(float)/head["EXPTIME"]) for k in (3,5)]
                ext_data=np.column_stack((x,y,np.repeat(detector,len(idx)),*magnitudes))
                tables.append(ext_data)
                meta[name]["detectors"][str(detector)]=dict(
                    selected=len(idx),magzpt=zpt,apcor3=h["APCOR3"],apcor5=h["APCOR5"])
        by_band[name]=np.concatenate(tables)

    def neighbour(left,right,radius,exclude_self=False):
        order=np.argsort(right[:,0],kind="stable")
        x=right[order,0]
        lo=np.searchsorted(x,left[:,0]-radius,side="left")
        hi=np.searchsorted(x,left[:,0]+radius,side="right")
        best=np.full(len(left),-1,dtype=int)
        dist=np.full(len(left),np.inf)
        for k,(a,b) in enumerate(zip(lo,hi,strict=True)):
            candidate=order[a:b]
            if exclude_self:
                candidate=candidate[candidate!=k]
            if len(candidate):
                d=np.linalg.norm(right[candidate,:2]-left[k,:2],axis=1)
                j=np.argmin(d)
                if d[j]<=radius:
                    best[k],dist[k]=candidate[j],d[j]
        return best,dist

    isolation={}
    for name,b in by_band.items():
        near,_=neighbour(b,b,2.5,exclude_self=True)
        isolation[name]=near<0

    def catalogue(radius):
        t=by_band["r"]
        selected=isolation["r"].copy()
        pairs={}
        distances={}
        for band in ("ha","i"):
            p,d=neighbour(t,by_band[band],radius)
            reverse,_=neighbour(by_band[band],t,radius)
            valid=p>=0
            valid &= reverse[np.maximum(p,0)]==np.arange(len(t))
            valid &= isolation[band][np.maximum(p,0)]
            valid &= t[:,2]==by_band[band][np.maximum(p,0),2]
            selected &= valid
            pairs[band]=p
            distances[band]=d
        selected &= (t[:,3]>=14.5)&(t[:,3]<=18.5)
        t=t[selected]
        h=by_band["ha"][pairs["ha"][selected]]
        i=by_band["i"][pairs["i"][selected]]
        return t,h,i,{name:distances[name][selected] for name in distances}

    def metric(residual):
        med=float(np.median(residual))
        return dict(medianSignedMag=med,medianAbsoluteMag=float(np.median(np.abs(residual))),
                    nmadMag=float(1.4826*np.median(np.abs(residual-med))),
                    p90AbsoluteMag=float(np.percentile(np.abs(residual),90)))

    def evaluate(t,h,i,split,col):
        colour=t[:,col]-i[:,col]
        response=h[:,col]-t[:,col]
        residuals={}
        results={}
        for degree in (0,1,2):
            residual=np.empty(len(t))
            folds=[]
            for gp in sorted(set(split)):
                train,test=split!=gp,split==gp
                need(test.sum()>=12 and train.sum()>=100,"HELD_FOLD_SIZE")
                mid=np.median(colour[train])
                scale=np.std(colour[train])
                need(scale>0,"COLOUR_SCALE")
                design=np.vander((colour-mid)/scale,N=degree+1,increasing=True)
                coeff=np.linalg.lstsq(design[train],response[train],rcond=None)[0]
                for _ in range(10):
                    error=response[train]-design[train]@coeff
                    robust=max(.005,1.4826*np.median(np.abs(error-np.median(error))))
                    weight=np.sqrt(1/np.maximum(1,np.abs(error)/(1.345*robust)))
                    coeff=np.linalg.lstsq(design[train]*weight[:,None],response[train]*weight,rcond=None)[0]
                residual[test]=response[test]-design[test]@coeff
                out=metric(residual[test])
                folds.append(dict(fold=int(gp),stars=int(test.sum()),**out))
            residuals[degree]=residual
            results[str(degree)]=dict(all=metric(residual),folds=folds)
        bins=np.quantile(colour,[0,.25,.5,.75,1])
        quantiles=[dict(lower=float(a),upper=float(b),stars=int(in_bin.sum()),
                        residuals={str(k):metric(v[in_bin]) for k,v in residuals.items()})
                   for ii,(a,b) in enumerate(zip(bins[:-1],bins[1:],strict=True))
                   for in_bin in [(colour>=a)&((colour<b) if ii<3 else (colour<=b))]]
        return dict(models=results,colourQuartiles=quantiles)

    result={}
    for radius in (.6,1.0):
        t,h,i,distances=catalogue(radius)
        need(len(t)>=250,"MATCHED_STELLAR_SUPPORT")
        quadrant=(t[:,0]>=0).astype(int)+2*(t[:,1]>=0).astype(int)
        detectors=t[:,2].astype(int)
        result[str(radius)]=dict(
            stars=len(t), matchingArcseconds={k:[float(np.median(v)),float(np.percentile(v,90))] for k,v in distances.items()},
            ccdCounts={str(k):int((detectors==k).sum()) for k in sorted(set(detectors))},
            aperture3=dict(heldQuadrant=evaluate(t,h,i,quadrant,3),heldDetector=evaluate(t,h,i,detectors,3)),
            aperture5=dict(heldQuadrant=evaluate(t,h,i,quadrant,4),heldDetector=evaluate(t,h,i,detectors,4)),
        )
    return dict(schema="BKL046_M20_VPHAS_STELLAR_COLOR_TRANSFER_V1",pins=PINS,catalogues=meta,result=result,
                adoptedVegaMagnitude="MAGZPT - APCOR - 2.5 log10(flux / EXPTIME)",
                diffuseContinuumFluxQualified=False, independentSpectralLineCalibration=False,
                scientificClosures=0,nativeExecutions=0)


if __name__=="__main__":
    report=main(Path(sys.argv[1]),Path(sys.argv[2]))
    with Path(sys.argv[3]).open("x",encoding="utf-8",newline="\n") as stream:
        json.dump(report,stream,sort_keys=True,indent=2,allow_nan=False)
        stream.write("\n")
