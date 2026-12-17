"""Measure and test transfer of Gaussian PSF matching on held VPHAS+ sources."""
from contextlib import ExitStack
from hashlib import file_digest
import json
from pathlib import Path
import sys


HERE=Path(__file__).resolve().parent
DRIVER="BKL046-M20-VPHAS-Colore-Stelle-20261207/misura.py"
PARENT="BKL046-M20-VPHAS-Colore-Stelle-20261207/finale.json"
PINS={
    DRIVER:"d77b02b804bda2d6f3b1572509bbdf155bfba06470379aa75f9bb6b667f13a62",
    PARENT:"e311e53ba233527bad723a457aaaf2132130406c5a04abeedddcc53271570080",
    "protocollo.json":"da4c6e5effb73e7393a318a5249e4579c0694097a2c8801f795d366cdb2383dd",
    "ha-full.fz":"e6f772533992da71b11343e85ce339ac46932a70d7eb130035c8975149573420",
    "r-full.fz":"9814349fcf073d89bdda87f6a41dde8ec5a2051a0ed74a1acda36421f7b8e7d9",
    "i-full.fz":"bad5cfc21589326a09b965203bcf5f234446a3c41210dc561041ecab52183193",
    "ha-weight.fz":"81e5011e5896c8d6c05e099e2dbdfd4a4cef3f34b08e613e3f48cb2daa1d0b00",
    "r-weight.fz":"50143a783c1b8c8dd960f708a74ebb44d1a60181175517a75a7ed5257ab1ba88",
    "i-weight.fz":"8558c3f77153d0c5c6e8162716bfedd4f9bd3904b6adb9d7811fa89c42b35e45",
}
HOOK="        quadrant=(t[:,0]>=0).astype(int)+2*(t[:,1]>=0).astype(int)"


def need(condition,reason):
    if not condition:
        raise ValueError(reason)


def pinned(base,name):
    path=base/name
    with path.open("rb") as stream:
        need(file_digest(stream,"sha256").hexdigest()==PINS[name],"SOURCE:"+name)
    return path


def main(root,runtime,assets):
    protocol=json.loads(pinned(HERE,"protocollo.json").read_bytes())
    parent=json.loads(pinned(root,PARENT).read_bytes())
    driver=pinned(root,DRIVER)
    source=driver.read_text(encoding="utf-8-sig")
    need(source.count(HOOK)==1,"STAR_HOOK")
    result={}

    def measure(np,rows_r,rows_ha,rows_i):
        from astropy.coordinates import SkyCoord
        from astropy.io import fits
        from astropy.wcs import WCS

        names=("ha","r","i")
        rows=dict(zip(names,(rows_ha,rows_r,rows_i),strict=True))
        need(len(rows_r)==parent["result"]["0.6"]["stars"],"MATCHED_STARS")
        center=SkyCoord(269.8563740082,-24.6630973855,unit="deg")
        cos_dec=np.cos(center.dec.radian)
        half=protocol["trimmedStampHalfWidth"]
        pixels=np.arange(-half,half+1,dtype=float)
        px,py=np.meshgrid(pixels,pixels)
        rad=np.hypot(px,py)
        ann=(rad>=protocol["backgroundAnnulusNativePixels"][0])&(rad<=protocol["backgroundAnnulusNativePixels"][1])
        radial_moment=rad<=protocol["momentRadiusNativePixels"]
        center_mask=rad<=protocol["centroidRadiusNativePixels"]
        aperture_norm=rad<=protocol["normalizationRadiusNativePixels"]
        aperture_masks=[rad<=r for r in protocol["aperturesNativePixels"]]

        def shift(stamp,x,y):
            ax=px+half+x
            ay=py+half+y
            ix=np.clip(np.floor(ax).astype(int),0,2*half-1)
            iy=np.clip(np.floor(ay).astype(int),0,2*half-1)
            dx=np.clip(ax-ix,0.,1.)
            dy=np.clip(ay-iy,0.,1.)
            return ((1-dx)*(1-dy)*stamp[iy,ix]+dx*(1-dy)*stamp[iy,ix+1]
                    +(1-dx)*dy*stamp[iy+1,ix]+dx*dy*stamp[iy+1,ix+1])

        def moments(stamp):
            weights=stamp[radial_moment].clip(min=0)
            total=weights.sum()
            need(total>0,"PSF_MOMENT")
            u,v=px[radial_moment],py[radial_moment]
            m=np.array([[weights@(u*u),weights@(u*v)],[weights@(u*v),weights@(v*v)]])/total
            ev=np.linalg.eigvalsh(m)
            need(ev[0]>0,"PSF_COVARIANCE")
            return float(np.sqrt(np.trace(m)/2)),float(1-np.sqrt(ev[0]/ev[1]))

        def gaussian(stamp,sigma):
            if sigma<1e-10:
                return stamp
            offsets=np.arange(-int(np.ceil(4*sigma)),int(np.ceil(4*sigma))+1)
            kernel=np.exp(-.5*(offsets/sigma)**2)
            kernel /= kernel.sum()
            return np.apply_along_axis(lambda row:np.convolve(row,kernel,mode="same"),1,
                   np.apply_along_axis(lambda row:np.convolve(row,kernel,mode="same"),0,stamp))

        def growth(stamp):
            norm=stamp[aperture_norm].sum()
            need(norm>0,"GROWTH_NORMALIZATION")
            return [float(stamp[m].sum()/norm) for m in aperture_masks]

        def extraction(image,conf,xy,saturation):
            x,y=[int(round(q)) for q in xy]
            ny,nx=image.shape
            if x-half<0 or y-half<0 or x+half>=nx or y+half>=ny:
                return None,"EDGE"
            sl=(slice(y-half,y+half+1),slice(x-half,x+half+1))
            stamp=image[sl].astype(float)
            conf=conf[sl]
            if not np.isfinite(stamp).all() or conf[rad<=17].min()<protocol["minimumConfidence"]:
                return None,"CONFIDENCE"
            if stamp[rad<=8].max()>=.8*saturation:
                return None,"SATURATION"
            b=np.median(stamp[ann])
            sigma_noise=1.4826*np.median(np.abs(stamp[ann]-b))
            stamp-=b
            w=stamp[center_mask].clip(min=0)
            total=w.sum()
            if total<=30*max(1.,sigma_noise)*np.sqrt(center_mask.sum()):
                return None,"LOW_SIGNAL"
            dx=(w@px[center_mask])/total
            dy=(w@py[center_mask])/total
            if np.hypot(dx,dy)>2:
                return None,"CENTROID_OFFSET"
            recentered=shift(stamp,dx,dy)
            if recentered[aperture_norm].sum()<=0:
                return None,"INVALID_NORMALIZATION"
            sigma,ellipticity=moments(recentered)
            if not (1.1<=sigma<=4.5 and ellipticity<=.35):
                return None,"MOMENT_OUTLIER"
            return (recentered,sigma,ellipticity),None

        by_ccd={}
        with ExitStack() as stack:
            science={b:stack.enter_context(fits.open(pinned(assets,b+"-full.fz"))) for b in names}
            weights={b:stack.enter_context(fits.open(pinned(assets,b+"-weight.fz"))) for b in names}
            for ccd in sorted(set(rows_r[:,2].astype(int))):
                name=f"ESO_CCD_#{ccd}"
                candidates=np.where((rows_r[:,2]==ccd)&(rows_r[:,3]<=protocol["maximumRMag"]))[0]
                candidates=candidates[np.argsort(rows_r[candidates,1],kind="stable")]
                if len(candidates)>protocol["maximumCandidatesPerCcd"]:
                    ix=np.round(np.linspace(0,len(candidates)-1,protocol["maximumCandidatesPerCcd"])).astype(int)
                    candidates=candidates[ix]
                ext={b:science[b][name] for b in names}
                weight={b:weights[b][name] for b in names}
                sky={b:SkyCoord(center.ra.deg+rows[b][candidates,0]/(3600*cos_dec),
                                center.dec.deg+rows[b][candidates,1]/3600,unit="deg") for b in names}
                locations={b:list(zip(*WCS(ext[b].header).celestial.world_to_pixel(sky[b]),strict=True))
                           for b in names}
                images={b:ext[b].data for b in names}
                confidence={b:weight[b].data for b in names}
                stamps, rejected=[],{}
                for k in range(len(candidates)):
                    sample={}
                    for b in names:
                        sat=ext[b].header.get("SATURATE",ext[b].header.get("SATLEVEL",50000.0))
                        stamp,reason=extraction(images[b],confidence[b],locations[b][k],sat)
                        if reason:
                            rejected[b+"/"+reason]=rejected.get(b+"/"+reason,0)+1
                        else:
                            sample[b]=stamp
                    if len(sample)==3:
                        stamps.append(sample)
                for b in names:
                    del ext[b].data
                    del weight[b].data
                report=dict(candidates=len(candidates),accepted=len(stamps),rejectionsByBand=rejected)
                by_ccd[str(ccd)]=report
                if len(stamps)//2<protocol["minimumStarsPerHalf"]:
                    report["status"]="INSUFFICIENT_HELD_STARS"
                    continue
                south=np.arange(len(stamps))<len(stamps)//2
                folds=[]
                for name_,training in (("trainSouth",south),("trainNorth",~south)):
                    widths={b:float(np.median([s[b][1] for s,t in zip(stamps,training,strict=True) if t])) for b in names}
                    target=max(widths.values())
                    kernels={b:float(np.sqrt(max(0.,target**2-widths[b]**2))) for b in names}
                    raw,matched,raw_width,matched_width,raw_ell=[],[],[],[],[]
                    for star,t in zip(stamps,training,strict=True):
                        if t:
                            continue
                        before=np.array([growth(star[b][0]) for b in names])
                        after_stamps=[gaussian(star[b][0],kernels[b]) for b in names]
                        after=np.array([growth(d) for d in after_stamps])
                        raw.append(np.ptp(before,axis=0))
                        matched.append(np.ptp(after,axis=0))
                        raw_width.append([star[b][1] for b in names])
                        raw_ell.append([star[b][2] for b in names])
                        matched_width.append([moments(d)[0] for d in after_stamps])
                    raw,matched=np.array(raw),np.array(matched)
                    folds.append(dict(fold=name_,testStars=len(raw),trainingWidthsPixels=widths,kernelSigmaPixels=kernels,
                                      medianHeldSigmaPixelsByBand=dict(zip(names,np.median(raw_width,axis=0).tolist(),strict=True)),
                                      medianMatchedHeldSigmaPixelsByBand=dict(zip(names,np.median(matched_width,axis=0).tolist(),strict=True)),
                                      medianHeldEllipticityByBand=dict(zip(names,np.median(raw_ell,axis=0).tolist(),strict=True)),
                                      medianRawEnclosedFractionSpread=np.median(raw,axis=0).tolist(),
                                      medianMatchedEnclosedFractionSpread=np.median(matched,axis=0).tolist(),
                                      p90RawSpread=np.percentile(raw,90,axis=0).tolist(),
                                      p90MatchedSpread=np.percentile(matched,90,axis=0).tolist()))
                report.update(status="MEASURED",folds=folds)
        result["ccd"]=by_ccd
        result["testedFolds"]=sum(len(row.get("folds",[])) for row in by_ccd.values())

    scope=dict(__name__="m20_vphas_psf",__file__=str(driver),measure=measure)
    source=source.replace(HOOK,'        if radius == .6:\n            measure(np,t,h,i)\n'+HOOK)
    exec(compile(source,str(driver),"exec"),scope)
    actual=scope["main"](runtime,assets)
    need(actual==parent and len(result["ccd"])==8 and result["testedFolds"]>=4,"BASELINE_OR_SPLIT")
    return dict(schema="BKL046_M20_VPHAS_HELD_STELLAR_PSF_V1",pins=PINS,protocol=protocol,result=result,
                sameSourceInThreeBands=True,diffusePsfTransferQualified=False,
                scientificClosures=0,nativeExecutions=0)


if __name__=="__main__":
    report=main(Path(sys.argv[1]),Path(sys.argv[2]),Path(sys.argv[3]))
    with Path(sys.argv[4]).open("x",encoding="utf-8",newline="\n") as stream:
        json.dump(report,stream,sort_keys=True,indent=2,allow_nan=False)
        stream.write("\n")
