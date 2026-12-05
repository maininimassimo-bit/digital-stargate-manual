"""Check search bounds for STIS/DeMCELS projections."""
from hashlib import sha256
import json
from pathlib import Path
import sys

import numpy as np


COMPARISON = "e2ddfca672280170b96964f00bc2d5d6825e7dae28b13a5eb7f95cba08e7c70f"
STIS = "192e9da2a7fdc15069ee8b684ce230c56b6f166aae9b1c09d8dabc68825651a0"


def load(path,digest):
    raw=path.read_bytes()
    assert sha256(raw).hexdigest()==digest
    return json.loads(raw)


def scan_model(profile, x, widths, shifts):
    window=profile["windows"][0]
    pos=(np.array(window["rows"])-window["shape"]["peakRow"])*profile["arcsecPerRow"]
    flux=np.array(window["countsPerSecondPerRow"])
    integer=np.rint(x*100).astype(int)[None,:]-shifts[:,None]
    subgrid=np.arange(integer.min(),integer.max()+1)
    delta=subgrid[:,None]/100-pos
    sigma=widths[:,None,None]/(100*np.sqrt(8*np.log(2)))
    blurred=(np.exp(-.5*(delta[None,:,:]/sigma)**2)/sigma*flux[None,None,:]).sum(axis=2)
    return blurred[:,integer-integer.min()]


def fit(x,y,bank,widths,shifts,radius):
    center=float(x[np.argmax(np.where(abs(x)<=1,y,-np.inf))])
    relative=abs(x-center)
    core=relative<=radius
    wings=(relative>=1.60)&(relative<=2.30)
    predictors=bank[:,:,core]
    values=y[core]
    means=predictors.mean(axis=-1)
    centered=predictors-means[:,:,None]
    scale=float(np.ptp(values))
    if not np.isfinite(scale) or scale<=0:
        return dict(status="NO_POSITIVE_PROFILE_FIT")
    slopes=np.sum(centered*(values-values.mean()),axis=-1)/np.sum(centered**2,axis=-1)
    offs=values.mean()-slopes*means
    residual=predictors*slopes[:,:,None]+offs[:,:,None]-values
    objective=np.where(slopes>0,np.mean(residual**2,axis=-1),np.inf)
    i,j=np.unravel_index(np.argmin(objective),objective.shape)
    if not np.isfinite(objective[i,j]):
        return dict(status="NO_POSITIVE_PROFILE_FIT")
    solution=bank[i,j]*slopes[i,j]+offs[i,j]
    return dict(status="FIT",widthArcsec=float(widths[i]/100),shiftArcsec=float(shifts[j]/100),
                coreRmsFraction=float(np.sqrt(objective[i,j])/scale),
                wingRmsFraction=float(np.sqrt(np.mean((solution[wings]-y[wings])**2))/scale),
                widthAtSearchBoundary=bool(len(widths)>1 and i in (0,len(widths)-1)),
                shiftAtSearchBoundary=bool(j in (0,len(shifts)-1)), observedPeakArcsec=center,
                fullWingRangeSampled=bool(center-2.30>=x.min() and center+2.30<=x.max()))


def main(root,output):
    reference=load(root/"confronto.json",COMPARISON)
    profiles=load(root/"profili-stis.json",STIS)
    spectra={r["target"]:r["profiles"] for r in profiles["targets"]}
    rows=[]
    old_covered=0
    expanded=np.arange(19,302,2)
    wide_shifts=np.arange(-240,241)
    for target,items in spectra.items():
        incoming=[r for r in reference["rows"] if r["target"]==target]
        x=np.array(incoming[0]["positionArcsec"])
        for index,profile in enumerate(items):
            narrow=np.arange(35,152)
            narrow_shifts=np.arange(-120,121)
            original=scan_model(profile,x,narrow,narrow_shifts)
            wide=scan_model(profile,x,expanded,wide_shifts)
            for record in incoming:
                assert np.array_equal(x,record["positionArcsec"])
                y=np.array(record["deMcelsProfile"])
                base=fit(x,y,original,narrow,narrow_shifts,1.4)
                old=record["localFits"][index]
                assert base["status"]==old["status"]
                if base["status"]=="FIT":
                    assert (base["widthArcsec"],base["shiftArcsec"])==(
                        old["gaussianKernelFwhmArcsec"],old["centroidShiftArcsec"])
                    assert abs(base["coreRmsFraction"]-old["coreRmsRelativeToAmplitude"])<1e-12
                old_covered+=1
                variants=[dict(fitRadiusArcsec=radius)|fit(x,y,wide,expanded,wide_shifts,radius)
                          for radius in (1.2,1.4,1.55)]
                rows.append(dict(target=target,tile=record["tile"],halfProjectionWidthArcsec=record["halfProjectionWidthArcsec"],
                                 backgroundRingArcsec=record["backgroundRingArcsec"],stisFile=profile["file"],
                                 originalGrid=base,expandedGrid=variants))
    assert old_covered==48
    report=dict(schema="BKL046_STIS_DEMCELS_EXTENDED_SEARCH_V1", inputComparisonSha256=COMPARISON,
                stisProfilesSha256=STIS, oldFitsReproduced=old_covered, scientificClosuresAdded=0,
                absolutePsfQualified=False, extensionGridArcsec=[.19,3.01], extensionShiftArcsec=[-2.4,2.4],
                rows=rows)
    with output.open("x", encoding="utf-8", newline="\n") as f:
        json.dump(report,f,indent=2,allow_nan=False)
        f.write("\n")


if __name__=="__main__":
    main(*map(Path,sys.argv[1:]))
