"""Measure distinct nominal STIS line profiles and test the effect of N II mixing."""
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys

import numpy as np


MEASURE = "14441db64169e67a9246e20b346dc17cc1d5e2f7fb3cfc231a6c106a1e1fb50c"
PROFILE = "192e9da2a7fdc15069ee8b684ce230c56b6f166aae9b1c09d8dabc68825651a0"
PREDICTED_OFFSETS = {"NII6548": -14.75, "Halpha": 0.0, "NII6584": 20.65}


def line(item, mask, common, wavelength, center, y, outer, half):
    idx=np.flatnonzero(abs(wavelength-center)<=half)
    rows=item["rate"][np.ix_(y,idx)]
    n=common[np.ix_(y,idx)].sum(axis=1)
    assert np.min(n)>=.65*len(idx)
    ring=item["rate"][np.ix_(outer,idx)]
    ring_clean=mask[np.ix_(outer,idx)]
    scales=[]
    offsets=[]
    for i in range(len(idx)):
        good=ring[:,i][ring_clean[:,i]]
        assert len(good)>=25
        median=np.median(good)
        offsets.append(median)
        scales.append(1.4826*np.median(abs(good-median)))
    signal=np.where(common[np.ix_(y,idx)],rows-np.array(offsets)[None,:],0)
    normalized=np.sum(signal,axis=1)*len(idx)/n
    per_pixel=item["err"][np.ix_(y,idx)]/item["exposure"]
    err=np.where(common[np.ix_(y,idx)],per_pixel**2,0).sum(axis=1)
    return normalized,err*(len(idx)/n)**2,float(np.median(scales))


def moments(flux,y,nominal,scale,half):
    selected=abs(y-nominal)<=half
    weights=np.where(selected,np.maximum(flux,0),0)
    if weights.sum()<=0:
        return None
    coordinate=(y-nominal)*scale
    center=float(np.dot(weights,coordinate)/weights.sum())
    return float(np.sqrt(np.dot(weights,(coordinate-center)**2)/weights.sum()))


def compare(hst, inv, archive):
    root=archive/"fits"/inv["target"]
    ref={p["file"]:p for p in inv["hst"]}
    direct_y=round(hst["directXY"][1])
    y=direct_y+np.arange(-27,28)
    outer=direct_y+np.r_[-74:-46,47:75]
    items=[code["spectrogram"](root/p["file"],ref[p["file"]]) for p in hst["profiles"]]
    wave=items[0]["wave"]
    assert np.array_equal(wave,items[1]["wave"])
    masks=[(r["dq"]==0)&np.isfinite(r["rate"])&np.isfinite(r["err"])&(r["err"]>0) for r in items]
    common=np.logical_and.reduce(masks)
    # Only flag positive short-frame excursions, keeping the same support for both frames.
    long,short=items
    err=np.hypot(long["err"]/long["exposure"],short["err"]/short["exposure"])
    excess=short["rate"]-long["rate"]
    short_spikes=common&(excess>8*err)&(excess>0.15*np.maximum(long["rate"],0))
    candidates=(wave>=6563)&(wave<=6576)
    strength=np.where(common[np.ix_(y,candidates)],items[0]["rate"][np.ix_(y,candidates)],0).sum(axis=0)
    predicted=float(wave[candidates][np.argmax(strength)])
    result=[]
    for item,mask in zip(items,masks,strict=True):
        trials=[]
        scale=item["arcsecPerRow"]
        for half, filter_short in ((h,f) for h in (4.0,5.5,6.75) for f in (False,True)):
            good_common=common & ~short_spikes if filter_short else common
            values={}
            metrics={}
            for name,offset in PREDICTED_OFFSETS.items():
                profile,variance,scatter=line(item,mask,good_common,wave,predicted+offset,y,outer,half)
                core=abs(y-direct_y)<=20
                net=profile[core].sum()
                diag=np.sqrt(variance[core].sum())
                values[name]=profile
                metrics[name]=dict(centerNominalAngstrom=predicted+offset,signedCountRate=float(net),
                                   diagonalSNR=float(net/diag),outerPixelRateRobustScatter=scatter,
                                   spatialRmsArcsec=moments(profile,y,direct_y,scale,20),
                                   profileCountsPerSecond=profile.tolist())
            sum_profile=sum(values.values())
            moments_at=[dict(apertureHalfRows=ap,
                             halphaArcsec=moments(values["Halpha"],y,direct_y,scale,ap),
                             rawBlendArcsec=moments(sum_profile,y,direct_y,scale,ap))
                        for ap in (15,20,25)]
            ha,ni1,ni2=(metrics[k]["signedCountRate"] for k in ("Halpha","NII6548","NII6584"))
            assert ha>0
            combined_to_ha=float((ni1+ni2)/ha)
            trials.append(dict(halfWindowAngstrom=half,shortExcursionMaskUsed=filter_short,lines=metrics,
                               rawNiiSumToHalpha=combined_to_ha,moments=moments_at))
        result.append(dict(file=item["file"],nominalHalphaCenterAngstrom=predicted,detectorRows=y.tolist(),trials=trials))
    return dict(target=hst["target"],spectra=result, 
                shortExcursionsInComplex=int(np.count_nonzero(short_spikes[np.ix_(y,(wave>=6540)&(wave<=6604))])))


def main(root,output):
    global code
    measure=root/"misura-stis.py"
    assert sha256(measure.read_bytes()).hexdigest()==MEASURE
    code=runpy.run_path(str(measure))
    acquisition=json.loads(code["read"](root/"acquisizione.json",code["INVENTORY"]))
    profiles=json.loads(code["read"](root/"profili-stis.json",PROFILE))
    contents={r["target"]:r for r in acquisition["report"]}
    results=[compare(r,contents[r["target"]],root) for r in profiles["targets"]]
    report=dict(schema="BKL046_STIS_G750M_NII_HALPHA_SPATIAL_PROFILES_V1",
                evidenceSha256=dict(measure=MEASURE,stis=PROFILE,acquisition=code["INVENTORY"]),
                commonDqZeroMask=True, physicalFluxCalibrated=False, bandpassConvolved=False,
                independentNebularLineSeparationQualified=False, rows=results)
    with output.open("x", encoding="utf-8", newline="\n") as f:
        json.dump(report,f,indent=2,allow_nan=False)
        f.write("\n")


if __name__=="__main__":
    main(*map(Path,sys.argv[1:]))
