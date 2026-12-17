"""Measure held-out stellar PSF variation across the four M20 ZTF visits."""
import csv
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
import runpy
import sys


GRID="BKL046-ZTF-M20-Riferimenti-r-Inventario-20261207/copertura.py"
CAT="BKL046-ZTF-M20-Censimento-Regione-Ampia-20261207/ps1.csv"
ASTROMETRY="BKL046-ZTF-M20-PS1-Controllo-Astrometrico-20261207/riscontro.json"
PINS={
    GRID:"4a7f164a0f614ac9ff94d1f59df9f7e9df3d9b2bd3f764975b86ff1ebe1ae8cd",
    CAT:"f1c3587bc33f4c4614dde2f6bafeae09d9a9f1177eaed95d178c49966af645c8",
    ASTROMETRY:"e2445ee5900e8b7a49798226bd1b9458ebc6e52a1bd4e4ece6c52145914ae311",
}
HOOK="        coverage={}"


def need(condition,reason):
    if not condition:
        raise ValueError(reason)


def pinned(base,name):
    raw=(base/name).read_bytes()
    need(sha256(raw).hexdigest()==PINS[name],"SOURCE:"+name)
    return raw


def main(root,work):
    source=pinned(root,GRID).decode("utf-8-sig")
    previous=json.loads(pinned(root,ASTROMETRY))
    need(source.count(HOOK)==1,"SAMPLE_HOOK")
    identifiers={row["id"] for row in previous["result"]["stars"]}
    need(len(identifiers)==111,"SOURCE_HANDOFF")
    catalogue=[row for row in csv.DictReader(StringIO(pinned(root,CAT).decode("utf-8-sig")))
               if row["objID"] in identifiers]
    need(len(catalogue)==111,"STAR_CATALOGUE_JOIN")
    positions=runpy.run_path(str(root/GRID))["positions"]
    record={}

    def measure(np,tools,visits,anchor,ps_wcs,ps_image,ps_weight,ps_mask,ps_mask_wcs):
        from astropy.coordinates import SkyCoord
        from astropy.wcs.utils import proj_plane_pixel_scales
        from astropy import units as u

        def ps_valid(x,y):
            _,inside,ix,iy=positions(np,ps_mask_wcs,ps_wcs.pixel_to_world(x,y),ps_mask.shape)
            return inside&(ps_mask[iy,ix]==0)&np.isfinite(ps_weight[y,x])&(ps_weight[y,x]>0)

        def aperture_fraction(x,y,r):
            offsets=np.linspace(-.4,.4,5)
            return np.mean(
                (x[...,None,None]+offsets[None,None,:,None])**2+
                (y[...,None,None]+offsets[None,None,None,:])**2<=r*r,
                axis=(-1,-2))

        def shape(image,wcs,sky,valid_at):
            scale=float(np.sqrt(np.prod(proj_plane_pixel_scales(wcs))))*3600
            x,y=[float(q) for q in wcs.world_to_pixel(sky)]
            need(np.isfinite([x,y]).all() and scale>0,"STAR_COORDINATES")
            radius=int(np.ceil(9.5/scale))
            ix,iy=round(x),round(y)
            if x-radius<0 or y-radius<0 or ix+radius>=image.shape[1] or iy+radius>=image.shape[0]:
                return None,"EDGE"
            yy,xx=np.mgrid[iy-radius:iy+radius+1,ix-radius:ix+radius+1]
            data=np.asarray(image[yy,xx],dtype=float)
            valid=np.isfinite(data)&valid_at(xx,yy)
            rr=np.hypot((xx-x)*scale,(yy-y)*scale)
            annulus=(rr>=6.5)&(rr<=9)
            if (valid&annulus).sum()<.65*annulus.sum():
                return None,"ANNULUS_MASK"
            b=np.median(data[annulus&valid])
            noise=1.4826*np.median(np.abs(data[annulus&valid]-b))
            data-=b
            inner=rr<=3.25
            use=valid&inner
            if use.sum()<.85*inner.sum():
                return None,"CENTROID_MASK"
            s=data[use].clip(min=0)
            total=s.sum()
            if total<=20*max(noise,1e-8)*np.sqrt(use.sum()):
                return None,"LOW_SIGNAL"
            cx=float(s@xx[use]/total)
            cy=float(s@yy[use]/total)
            if np.hypot(cx-x,cy-y)*scale>1.5:
                return None,"CENTROID_OFFSET"
            sx=xx-cx
            sy=yy-cy
            within=np.hypot(sx,sy)*scale<=4
            w=data[within&valid].clip(min=0)
            a,b=sx[within&valid]*scale,sy[within&valid]*scale
            moment=np.array([[w@(a*a),w@(a*b)],[w@(a*b),w@(b*b)]])/w.sum()
            eig=np.linalg.eigvalsh(moment)
            if eig[0]<=0:
                return None,"MOMENT_SINGULAR"
            flux=[]
            for aperture in (1.,2.,3.,5.):
                weight=aperture_fraction(sx,sy,aperture/scale)
                effective=weight[valid].sum()
                if effective<.85*weight.sum():
                    return None,"APERTURE_MASK"
                flux.append(float(data[valid]@weight[valid]))
            if flux[-1]<=0:
                return None,"NORMALIZATION"
            return dict(
                momentGaussianEquivalentFwhmArcsec=float(np.sqrt(8*np.log(2.))*np.sqrt(np.trace(moment)/2)),
                ellipticity=float(1-np.sqrt(eig[0]/eig[1])),
                enclosedFractionArcsec=[v/flux[-1] for v in flux[:-1]],
                nativeScaleArcsec=scale),None

        by_star=[]
        rejected={}
        nights=[name for name,_,_,_ in visits]
        for star in catalogue:
            coord=SkyCoord(float(star["raMean"]),float(star["decMean"]),unit="deg")
            x,y=[float(v) for v in anchor.world_to_pixel(coord)]
            ps,reason=shape(ps_image,ps_wcs,coord,ps_valid)
            if reason:
                rejected["PS1/"+reason]=rejected.get("PS1/"+reason,0)+1
            q={}
            for name,wcs,image,dq in visits:
                def valid(xx,yy):
                    return (dq[yy,xx].astype(np.uint16)&(65535^2050))==0
                measured,problem=shape(image,wcs,coord,valid)
                if problem:
                    rejected[name+"/"+problem]=rejected.get(name+"/"+problem,0)+1
                else:
                    q[name]=measured
            if ps is not None and len(q)==len(nights):
                by_star.append(dict(id=star["objID"],xy=[x,y],ps1=ps,night=q))
        need(len(by_star)>=60,"COMPLETE_JOINT_STARS")
        xy=np.array([row["xy"] for row in by_star])
        groups=(xy[:,0]>=np.median(xy[:,0])).astype(int)+2*(xy[:,1]>=np.median(xy[:,1])).astype(int)
        x,y=((xy-np.mean(xy,axis=0))/np.std(xy,axis=0)).T
        plane=np.column_stack((np.ones(len(x)),x,y))

        def error(values):
            return dict(median=float(np.median(np.abs(values))),p90=float(np.percentile(np.abs(values),90)))

        def predict(widths):
            constant,spatial=np.empty_like(widths),np.empty_like(widths)
            folds=[]
            for group in range(4):
                train=groups!=group
                need(np.linalg.matrix_rank(plane[train])==3 and (~train).sum()>=8,"FOLD")
                constant[~train]=widths[~train]-np.median(widths[train])
                coef=np.linalg.lstsq(plane[train],widths[train],rcond=None)[0]
                spatial[~train]=widths[~train]-plane[~train]@coef
                folds.append(dict(quadrant=group,stars=int((~train).sum()),constant=error(constant[~train]),
                                  plane=error(spatial[~train])))
            return dict(constant=error(constant),plane=error(spatial),folds=folds)

        ps1_width=[row["ps1"]["momentGaussianEquivalentFwhmArcsec"] for row in by_star]
        bands={}
        for name in nights:
            widths=np.array([row["night"][name]["momentGaussianEquivalentFwhmArcsec"] for row in by_star])
            ztf_ee=np.array([row["night"][name]["enclosedFractionArcsec"] for row in by_star])
            ps1_ee=np.array([row["ps1"]["enclosedFractionArcsec"] for row in by_star])
            bands[name]=dict(medianFwhmEquivalentArcsec=float(np.median(widths)),
                medianGapZtfMinusPs1Arcsec=float(np.median(widths-ps1_width)),
                p10P90FwhmEquivalentArcsec=np.percentile(widths,[10,90]).tolist(),
                medianEnclosedFractionGapAt1_2_3Arcsec=np.median(ztf_ee-ps1_ee,axis=0).tolist(),
                heldWidthPrediction=predict(widths))
        record.update(jointStars=len(by_star),rejections=rejected,
                      medianPs1FwhmEquivalentArcsec=float(np.median(ps1_width)),nights=bands,stars=by_star)

    scope=dict(__name__="m20_ztf_psf",measure=measure)
    hook="""        measure(np,tools,visits,anchor,projections["stack"],image,weight,full_map,wcs(masks[0].header).celestial)
"""
    exec(compile(source.replace(HOOK,hook+HOOK),str(root/GRID),"exec"),scope)
    scope["main"](root,work)
    need(len(record["nights"])==4,"NIGHT_ROSTER")
    return dict(schema="BKL046_M20_ZTF_STELLAR_PSF_PREDICTION_V1",pins=PINS,result=record,
                allowedZtfSourceMaskBits=[1,11], zeropointFit=False,
                angularResponseHomogenized=False,scientificClosures=0,nativeExecutions=0)


if __name__=="__main__":
    report=main(Path(sys.argv[1]),Path(sys.argv[2]))
    with Path(sys.argv[3]).open("x",encoding="utf-8",newline="\n") as stream:
        json.dump(report,stream,sort_keys=True,indent=2,allow_nan=False)
        stream.write("\n")
