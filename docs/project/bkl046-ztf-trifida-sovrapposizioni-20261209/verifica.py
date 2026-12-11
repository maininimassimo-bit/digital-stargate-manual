"""Overlay a held-out stellar profile on real ZTF pixels and estimate two known-centre fluxes."""
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys
import warnings

from astropy.wcs import FITSFixedWarning
import numpy as np
from scipy.ndimage import map_coordinates, shift


BASE=Path(__file__).resolve().parents[1]
PER_EPOCH=BASE/"BKL046-ZTF-Trifida-Correzione-Apertura-20261209"/"per-epoca.py"
PER_EPOCH_PIN="c7c7c6ed9299c95c1f24c83052c618bd1bc33e9ca37eaad611e12afb42e6c64f"
HELPER_PIN="22c00a9498b35edd04bcf60220fe706222099e614cddbaef8f0019acc06e73d7"
DISTANCES=(1.25,2.0,3.5)
RATIOS=(.2,.5,1.)
DY,DX=np.mgrid[-12:13,-12:13]
R2=DY**2+DX**2
APERTURE=R2<=64
SKY=(R2>=81)&(R2<=144)
CLEAN=np.uint16(0xffff^2050)


def sha(path):
    return sha256(path.read_bytes()).hexdigest()


def stamp(scene,row,reference,core):
    image,dq,wcs,_=scene
    rx,ry=wcs.world_to_pixel(reference.pixel_to_world(*row["peak"]))
    found=core["centroid"](image,dq,np.asarray([rx,ry]))
    if found is None:
        return None
    _,centroid=found
    if np.linalg.norm(centroid-[rx,ry])>2:
        return None
    x,y=centroid
    if min(x,y,image.shape[1]-1-x,image.shape[0]-1-y)<14:
        return None
    x0,y0=int(x)-13,int(y)-13
    sub=image[y0:y0+28,x0:x0+28]
    mask=dq[y0:y0+28,x0:x0+28]
    coordinates=np.asarray([DY+(y-y0),DX+(x-x0)])
    finite=np.isfinite(sub)
    pixels=map_coordinates(np.where(finite,sub,0).astype(float),coordinates,order=1,prefilter=False)
    finite_src=finite&((mask&CLEAN)==0)
    finite_sky=finite&(mask==0)
    good=map_coordinates(finite_src.astype(float),coordinates,order=1,prefilter=False) > 1-1e-12
    sky=(map_coordinates(finite_sky.astype(float),coordinates,order=1,prefilter=False)>1-1e-12)&SKY
    if not np.all(good[APERTURE]) or np.count_nonzero(sky)<.75*np.count_nonzero(SKY):
        return None
    level=float(np.median(pixels[sky]))
    off=pixels-level
    norm=float(np.sum(off[APERTURE]))
    if not norm>0:
        return None
    profile=np.where(APERTURE,np.maximum(off,0),0)
    positive_sum=profile.sum()
    if not positive_sum>0:
        return None
    return dict(id=row["gaiaSource"],group=sum(row["sector"])%2, pixels=pixels,valid=good,
                anchorFlux=norm,profile=profile/positive_sum)


def shifted(template, offset):
    image=shift(template,offset,order=1,prefilter=False,mode="constant",cval=0)
    if not np.isclose(image.sum(),1,rtol=0,atol=1e-12):
        raise ValueError("Synthetic profile was truncated")
    return image


def records(test,model,training_group):
    rows=[]
    for target in test:
        valid=target["valid"]&(R2<=110)
        y=target["pixels"][valid]
        ones=np.ones(y.shape)
        for distance in DISTANCES:
            for offset in ((distance,0.),(0.,distance)):
                fitted=shifted(model,offset)
                truth=shifted(target["profile"],offset)
                design=np.column_stack([model[valid],fitted[valid],ones])
                if np.linalg.matrix_rank(design)!=3:
                    raise ValueError("Known-centre flux design lost rank")
                condition=float(np.linalg.cond(design/np.linalg.norm(design,axis=0)))
                base=np.linalg.lstsq(design,y,rcond=None)[0]
                for ratio in RATIOS:
                    injected=ratio*target["anchorFlux"]
                    plus=np.linalg.lstsq(design,y+injected*truth[valid],rcond=None)[0]
                    rows.append(dict(source=target["id"],trainingGroup=training_group,separationPixel=distance,injectedPrimaryRatio=ratio,
                        condition=condition,axis="y" if offset[0] else "x",
                        secondaryErrorFraction=float(plus[1]/injected-1),
                        differenceErrorFraction=float((plus[1]-base[1])/injected-1),
                        falseCompanionFractionOfPrimary=float(base[1]/target["anchorFlux"]),
                        primaryChangeFraction=float((plus[0]-base[0])/target["anchorFlux"])))
    return rows


def summary(rows):
    results=[]
    for distance in DISTANCES:
        for ratio in RATIOS:
            selection=[row for row in rows if row["separationPixel"]==distance and row["injectedPrimaryRatio"]==ratio]
            if not selection:
                continue
            out={}
            for name in ("secondaryErrorFraction","differenceErrorFraction","falseCompanionFractionOfPrimary","primaryChangeFraction"):
                values=np.asarray([row[name] for row in selection])
                out[name]=dict(median=float(np.median(values)),p90Abs=float(np.quantile(abs(values),.9)))
            results.append(dict(separationPixel=distance,injectedPrimaryRatio=ratio,n=len(selection),metrics=out,
                                maxCondition=max(row["condition"] for row in selection)))
    return results


def main(root):
    warnings.filterwarnings("ignore",category=FITSFixedWarning)
    if sha(PER_EPOCH)!=PER_EPOCH_PIN or sha(PER_EPOCH.with_name("verifica.py"))!=HELPER_PIN:
        raise ValueError("Frozen per-exposure loader differs")
    api=runpy.run_path(str(PER_EPOCH))
    first,initial,later=api["scene_pairs"](root)
    core=api["load_engines"](root)[0]
    reference=initial[0][2]
    roster=first["roster"](root,reference)
    records_by_epoch=[]
    pooled=[]
    for scene in [*initial,*later]:
        bank=[entry for row in roster if (entry:=stamp(scene,row,reference,core)) is not None]
        groups=[]
        evidence=[]
        for group in (0,1):
            train=[row for row in bank if row["group"]==group]
            test=[row for row in bank if row["group"]!=group]
            groups.append(dict(group=group,train=len(train),test=len(test)))
            if min(len(train),len(test))<5:
                continue
            if {r["id"] for r in train}&{r["id"] for r in test}:
                raise ValueError("Profile calibration overlaps test stars")
            model=np.median([row["profile"] for row in train],axis=0)
            model/=model.sum()
            evidence.extend(records(test,model,group))
        pooled.extend(evidence)
        records_by_epoch.append(dict(name=scene[3]["FILENAME"],groups=groups,
                                     tested=len(evidence),summary=summary(evidence),cases=evidence))
    return dict(schema="BKL046_TRIFID_REAL_SCENE_KNOWN_CENTRE_BLEND_V1",
                byEpoch=records_by_epoch,aggregate=summary(pooled),gridCount=len(pooled),gaiaRoster=len(roster),
                knownCentres=True,nonblindForcedFit=True, empiricalInjectedShape=True,actualImageAndMask=True,
                apertureRadiusOfPrimaryFlux=8,spatialTrainAndTestDisjoint=True,
                negativeControlsOnUninjectedIdenticalImages=True,nativeExecutions=0,scientificClosure=False)


if __name__=="__main__":
    print(json.dumps(main(Path(sys.argv[1])),sort_keys=True,allow_nan=False))
