"""Sensitivity of the target spectrum to jointly fitted neighbouring peaks."""
import hashlib
import io
import json
from pathlib import Path
import sys
import warnings

TARGET="4661271076597871488"
MEASURE="0232187b6f652fa19c73e88caa0cb469304a988f1333a3d24fb3592aba3a6914"
TARGET_REPORT="52d504c9a1c62c1d271004a34ae4ceecf91e4ac6084a266b7161a84883eb3e2d"
CONTROL_REPORT="07e0cf96dcbd61c24fb56b688d794f39bcb1fbc33f5467348e95b16e447a1ac4"
CUTS="f2e70e36cc92dc918c8f61c019bb69bb96510f769e0e65a8a96f3cf000acaf75"
EPOCHS="ff505c442b5981c9362d8218764c3b2a662edfbcb20acf4e8aa56160ca4de6cc"
MODELS=("1.05/2.5/1","1.05/3.5/1","1.05/2.5/2")


def checked(path,pin):
    raw=path.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=pin:
        raise ValueError(f"Hash mismatch: {path.name}")
    return raw


def observed(cut,root,world):
    raw=checked(root/cut["name"],cut["sha256"])
    with fits.open(io.BytesIO(raw),memmap=False) as hdus:
        data,var=hdus["DATA"].data,hdus["STAT"].data
        h=hdus["DATA"].header
        air=h["CRVAL3"]+(np.arange(data.shape[0])+1-h["CRPIX3"])*h["CD3_3"]
        wcs=WCS(h,naxis=2)
        cx,cy=wcs.all_world2pix([world],0)[0]
        scale=3600*np.sqrt(abs(np.linalg.det(wcs.pixel_scale_matrix)))
    y,x=np.mgrid[:data.shape[1],:data.shape[2]]
    x,y=(x-cx)*scale,(y-cy)*scale
    radius=np.hypot(x,y)
    good=np.isfinite(data)&np.isfinite(var)&(var>0)
    continuum=(air>5100)&(air<5300)
    with warnings.catch_warnings():
        warnings.filterwarnings("ignore",message="All-NaN slice encountered",category=RuntimeWarning)
        stack=np.nanmedian(np.where(good[continuum],data[continuum],np.nan),axis=0)
    support=np.isfinite(stack)
    img=np.where(support,stack,-np.inf)
    height=float(img[radius<.4].max())
    maxima=(img==maximum_filter(img,size=5))&support&(radius>=1.2)&(radius<=2.85)&(img>.025*height)
    candidates=np.column_stack((x[maxima],y[maxima],img[maxima]/height))
    return dict(data=data,var=var,air=air,x=x,y=y,radius=radius,good=good,
                support=support,peaks=candidates)


def matched_peaks(observations,reference):
    all_peaks={key:obs["peaks"] for key,obs in observations.items()}
    offsets={k:[] for k in observations}
    for ref in all_peaks[reference]:
        candidates={}
        for product,peaks in all_peaks.items():
            ds=np.linalg.norm(peaks[:,:2]-ref[:2],axis=1)
            idx=int(ds.argmin())
            if ds[idx]<=.32:
                candidates[product]=peaks[idx]
        if len(candidates)==len(observations):
            for product,point in candidates.items():
                offsets[product].append(point.tolist())
    if not offsets[reference]:
        raise ValueError("No matching neighbouring peaks")
    return offsets


def trial(obs,model,initial,peaks,bands,base,psf,radius):
    _,beta,order=map(float,model.split("/"))
    patch=(obs["radius"]<=radius)&obs["support"]
    x,y=obs["x"][patch],obs["y"][patch]
    data,var,good=(obs[k][:,patch] for k in ("data","var","good"))
    air=obs["air"]
    vac,_=base["vacuum"](air)
    out={}
    for band,(tw,tr) in bands.items():
        anchor=initial[band]
        dx,dy=anchor["centroidArcsec"]
        fwhm=anchor["fwhmArcsec"]
        raw=psf["design"](x,y,dx,dy,fwhm,beta,int(order))
        extra=[psf["moffat"](x,y,a,b,fwhm,beta) for a,b,_ in peaks]
        matrices=(raw,np.column_stack([raw,*extra]))
        centroid=np.sum(tw*tr)/np.sum(tr)
        measurements=[]
        for design in matrices:
            condition=float(np.linalg.cond(design/np.linalg.norm(design,axis=0)))
            if condition>1e3:
                raise ValueError(f"Unstable fit in {band}")
            flux=psf["estimate"](data,var,good,design,abs(vac-centroid)<160)
            counts,coverage=base["synthetic"](air,flux,tw,tr)
            if coverage<.995 or counts<=0:
                raise ValueError(f"Unqualified coverage or counts in {band}: {coverage}")
            measurements.append(dict(counts=counts,coverage=coverage,condition=condition))
        out[band]=dict(single=measurements[0],joint=measurements[1])
    return out


def evaluate(obs,params,offsets,bands,base,psf):
    spectra={}
    for product,data in obs.items():
        spectra[product]={}
        for radius in (2.65,2.85):
            for model in MODELS:
                output=trial(data,model,params[product][TARGET][model]["filters"],offsets[product],
                             bands,base,psf,radius)
                spectra[product][f"{radius}/{model}"]=output
    return spectra


def compare(spectra,reference,ensemble):
    output={}
    for product,visits in spectra.items():
        if product==reference:
            continue
        by_model={}
        for label,response in visits.items():
            model=label.split("/",1)[1]
            ref=spectra[reference][label]
            controls=ensemble[product]["models"][model]["controlMedianRatio"]
            deltas={}
            for strategy in ("single","joint"):
                def colour(entry):
                    return entry["F673N"][strategy]["counts"]/entry["F656N"][strategy]["counts"]
                deltas[strategy]=colour(response)/colour(ref)/controls-1
            by_model[label]=dict(**deltas,jointMinusSingle=deltas["joint"]-deltas["single"])
        output[product]=by_model
    return output


def main(root):
    measure_dir=root/"BKL046-SPCC-NGC1850-MUSE-colori-epoca-v687"
    control_dir=root/"BKL046-SPCC-NGC1850-MUSE-controlli-v688"
    visit_dir=root/"BKL046-SPCC-NGC1850-MUSE-epoche-v686"
    ns=dict(__name__="visits",np=np,fits=fits,WCS=WCS,least_squares=least_squares)
    exec(compile(checked(measure_dir/"misura.py",MEASURE),"v687/misura.py","exec"),ns)
    psf,base=ns["modules"](root,root/"BKL046-SPCC-NGC1850-MUSE-PSF-v685")
    bands={k:tuple(v) for k,v in ns["passbands"](root,base).items() if k in ("F656N","F673N")}
    target=json.loads(checked(measure_dir/"riscontro.json",TARGET_REPORT))
    controls=json.loads(checked(control_dir/"riscontro.json",CONTROL_REPORT))
    cuts=json.loads(checked(visit_dir/"ritagli.json",CUTS))
    epochs=json.loads(checked(visit_dir/"riscontro.json",EPOCHS))["products"]
    centres={e["product"]:d["cutoutCenterWorld"] for e in epochs for d in e["diagnostic"]["targetDiagnostic"]
             if d["sourceId"]==TARGET and d["coveredAndMatched"]}
    obs={c["product"]:observed(c,visit_dir,centres[c["product"]]) for c in cuts if c["sourceId"]==TARGET}
    reference=target["pairVisit"]
    offsets=matched_peaks(obs,reference)
    spectra=evaluate(obs,target["models"],offsets,bands,base,psf)
    print(json.dumps(dict(schema="BKL046-MUSE-deblend-v690",reference=reference,
                         matchedPeaksXYArcsecAndContinuumRelativeHeight=offsets,
                         fits=spectra,comparison=compare(spectra,reference,controls["comparisons"]["F673N"]),
                         scientificClosures=0),indent=2,allow_nan=False))


if __name__=="__main__":
    sys.path.insert(0,sys.argv[2])
    import numpy as np
    from astropy.io import fits
    from astropy.wcs import FITSFixedWarning,WCS
    from scipy.ndimage import maximum_filter
    from scipy.optimize import least_squares
    warnings.filterwarnings("ignore",category=FITSFixedWarning)
    main(Path(sys.argv[1]))
