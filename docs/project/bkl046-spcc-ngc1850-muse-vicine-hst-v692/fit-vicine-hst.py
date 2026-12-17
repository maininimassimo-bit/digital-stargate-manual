"""Quantify how HST-resolved positions change MUSE photometry across visits."""
import hashlib
import io
import json
from pathlib import Path
import sys
import warnings

ENGINE="7188a01bc0d1d492f1386f4666545c5e79b25d697c0f3d18a88fcbaeeae24cc6"
PREVIOUS="297a8f9e682ff15a09d923cd1f164eaa890c4d48b63648392e8ac1f96d3e726a"
HST="8eeeec9f8ade1b010dc6a03f1744b2a8bfdaae8839ca10afc6d4f40237e7e7cf"
METHODS=("muse_only","muse_nonnegative","hst_linear","hst_nonnegative","hst_closer","hst_farther")


def checked(path,pin):
    data=path.read_bytes()
    if hashlib.sha256(data).hexdigest()!=pin:
        raise ValueError(f"Hash mismatch: {path.name}")
    return data


def close_sources(report):
    # F502N and F673N contain all three repeatable peaks; use their midpoint.
    rows=[row for row in report["crossBandMatches"] if row["filters"]==["F502N","F673N"]]
    if len(rows)!=3:
        raise ValueError("Unexpected HST match count")
    return sorted((np.mean([m["first"]["offsetArcsec"],m["second"]["offsetArcsec"]],axis=0)
                   for m in rows),key=np.linalg.norm)


def transfer(path,pin,center,offsets):
    with fits.open(io.BytesIO(checked(path,pin)),memmap=False) as data:
        wcs=WCS(data["DATA"].header,naxis=2)
        scale=float(3600*np.sqrt(abs(np.linalg.det(wcs.pixel_scale_matrix))))
        ra,dec=center
        world=np.array(offsets)/[3600*np.cos(np.deg2rad(dec)),3600]+center
        predicted=wcs.all_world2pix(world,0)
        origin=wcs.all_world2pix([center],0)[0]
        return (predicted-origin)*scale


def solve_nonnegative(data,var,good,design,mask,star_cols):
    result=np.full(len(data),np.nan)
    for k in np.flatnonzero(mask):
        valid=good[k]
        if valid.sum()<max(design.shape[1]+4,.8*len(valid)):
            continue
        w=1/np.sqrt(var[k,valid])
        foreground=design[valid][:,star_cols]*w[:,None]
        background=design[valid][:,[c for c in range(design.shape[1]) if c not in star_cols]]*w[:,None]
        yy=data[k,valid]*w
        ortho,_=np.linalg.qr(background,mode="reduced")
        star=foreground-ortho@(ortho.T@foreground)
        counts=yy-ortho@(ortho.T@yy)
        amps,_=nnls(star,counts)
        result[k]=amps[0]
    return result


def estimate(obs,psf,base,bands,shapes,far,close,model):
    _,beta,order=map(float,model.split("/"))
    patch=(obs["radius"]<=2.85)&obs["support"]
    x,y=obs["x"][patch],obs["y"][patch]
    data,var,good=(obs[k][:,patch] for k in ("data","var","good"))
    air=obs["air"]
    vac,_=base["vacuum"](air)
    out={}
    for band,(tw,tr) in bands.items():
        shape=shapes[band]
        dx,dy=shape["centroidArcsec"]
        fwhm=shape["fwhmArcsec"]
        baseline=psf["design"](x,y,dx,dy,fwhm,beta,int(order))
        far_basis=[psf["moffat"](x,y,a,b,fwhm,beta) for a,b,*_ in far]
        fields={}
        center=np.sum(tw*tr)/np.sum(tr)
        mask=abs(vac-center)<160
        for kind in METHODS:
            neighbours=[]
            if kind.startswith("hst_"):
                displacement=np.zeros_like(close)
                if kind in ("hst_closer","hst_farther"):
                    direction=-1 if kind=="hst_closer" else 1
                    displacement[0]=direction*.10*close[0]/np.linalg.norm(close[0])
                neighbours=[psf["moffat"](x,y,a+dx,b+dy,fwhm,beta) for a,b in close+displacement]
            design=np.column_stack([baseline,*far_basis,*neighbours])
            condition=float(np.linalg.cond(design/np.linalg.norm(design,axis=0)))
            if condition>1e3:
                raise ValueError("Ill-conditioned fit")
            if kind=="hst_linear" or kind=="muse_only":
                flux=psf["estimate"](data,var,good,design,mask)
            else:
                star_cols=[0,*range(baseline.shape[1],design.shape[1])]
                flux=solve_nonnegative(data,var,good,design,mask,star_cols)
            counts,coverage=base["synthetic"](air,flux,tw,tr)
            if coverage<.995 or counts<=0:
                raise ValueError(f"Invalid band {band}: counts={counts} coverage={coverage}")
            fields[kind]=dict(counts=counts,coverage=coverage,condition=condition)
        out[band]=fields
    return out


def evaluate(root,env,prior,hst):
    target_id=env["TARGET"]
    measure_dir=root/"BKL046-SPCC-NGC1850-MUSE-colori-epoca-v687"
    control_dir=root/"BKL046-SPCC-NGC1850-MUSE-controlli-v688"
    visit_dir=root/"BKL046-SPCC-NGC1850-MUSE-epoche-v686"
    ns=dict(__name__="visits",np=np,fits=fits,WCS=WCS,least_squares=least_squares)
    exec(compile(checked(measure_dir/"misura.py",env["MEASURE"]),"v687/misura.py","exec"),ns)
    psf,base=ns["modules"](root,root/"BKL046-SPCC-NGC1850-MUSE-PSF-v685")
    bands={k:tuple(v) for k,v in ns["passbands"](root,base).items() if k in ("F656N","F673N")}
    target=json.loads(checked(measure_dir/"riscontro.json",env["TARGET_REPORT"]))
    controls=json.loads(checked(control_dir/"riscontro.json",env["CONTROL_REPORT"]))
    cuts=json.loads(checked(visit_dir/"ritagli.json",env["CUTS"]))
    epochs=json.loads(checked(visit_dir/"riscontro.json",env["EPOCHS"]))["products"]
    centres={e["product"]:d["cutoutCenterWorld"] for e in epochs for d in e["diagnostic"]["targetDiagnostic"]
             if d["sourceId"]==target_id and d["coveredAndMatched"]}
    far=prior["matchedPeaksXYArcsecAndContinuumRelativeHeight"]
    measurements={}
    transferred={}
    for cut in cuts:
        if cut["sourceId"]!=target_id:
            continue
        product=cut["product"]
        center=centres[product]
        px=transfer(visit_dir/cut["name"],cut["sha256"],center,hst)
        transferred[product]=px.tolist()
        obs=env["observed"](cut,visit_dir,center)
        measurements[product]={}
        for model in env["MODELS"]:
            shapes=target["models"][product][target_id][model]["filters"]
            result=estimate(obs,psf,base,bands,shapes,far[product],px,model)
            for band,fit in result.items():
                reference=prior["fits"][product][f"2.85/{model}"][band]["joint"]["counts"]
                if not np.isclose(reference,fit["muse_only"]["counts"],rtol=1e-12,atol=0):
                    raise ValueError("v690 reproduction failed")
            measurements[product][model]=result
    ref=target["pairVisit"]
    comparisons={}
    for product,result in measurements.items():
        if product==ref:
            continue
        comparisons[product]={}
        for model,fields in result.items():
            ref_fields=measurements[ref][model]
            common=controls["comparisons"]["F673N"][product]["models"][model]["controlMedianRatio"]
            values={}
            for kind in METHODS:
                def colour(x):
                    return x["F673N"][kind]["counts"]/x["F656N"][kind]["counts"]
                values[kind]=colour(fields)/colour(ref_fields)/common-1
            comparisons[product][model]=dict(relativeChange=values,
                additionalHstEffect={kind:values[kind]-values["muse_only" if kind=="hst_linear" else "muse_nonnegative"] for kind in METHODS if kind.startswith("hst_")})
    return dict(schema="BKL046-MUSE-deblend-HST-v692",reference=ref,
                hstEastNorthArcsec=[p.tolist() for p in hst],museOffsetsArcsec=transferred,
                measurements=measurements,comparison=comparisons,scientificClosures=0)


if __name__=="__main__":
    sys.path.insert(0,sys.argv[2])
    import numpy as np
    from astropy.io import fits
    from astropy.wcs import FITSFixedWarning,WCS
    from scipy.ndimage import maximum_filter
    from scipy.optimize import least_squares,nnls
    warnings.filterwarnings("ignore",category=FITSFixedWarning)
    root=Path(sys.argv[1])
    v690=root/"BKL046-SPCC-NGC1850-MUSE-affollamento-v690"
    env=dict(__name__="muse",np=np,fits=fits,WCS=WCS,maximum_filter=maximum_filter)
    exec(compile(checked(v690/"separa-vicine.py",ENGINE),"v690/separa-vicine.py","exec"),env)
    prior=json.loads(checked(v690/"riscontro.json",PREVIOUS))
    hst=json.loads(checked(root/"BKL046-SPCC-NGC1850-HST-vicine-v691/riscontro.json",HST))
    print(json.dumps(evaluate(root,env,prior,close_sources(hst)),indent=2,allow_nan=False))
