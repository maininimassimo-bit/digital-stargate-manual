"""Measure masked native-pixel checkerboard noise in fixed ZTF M20 pairs."""
from hashlib import sha256
import json
from pathlib import Path
import sys

SAMPLER=Path("O:/BKL046-ZTF-M20-Fondo-Locale-2019-20261208/misura.py")
PLAN_HASH="259eaa7f66779a6583a7056762a3af37d4637c6fdb1773373b7280058f883017"
SAMPLER_HASH="57613c6192ce20015ba938f636f3d087ccded1c3a47e49395938692d20589a7e"


def require(ok,reason):
    if not ok:
        raise ValueError(reason)


def pinned(path,want):
    raw=path.read_bytes()
    require(sha256(raw).hexdigest()==want,f"SOURCE_PIN {path.name}")
    return raw


def sample(science, mask, sky, step, lib):
    np=lib["np"]
    pixels,in_bounds=(lib[key] for key in ("pixels","in_bounds"))
    image,h,wcs=science
    flags,mh,mw=mask
    require((h["FIELDID"], h["CCDID"], h["QID"], h["FILTERID"], h["EXPTIME"],h["INFOBITS"])==
            (282,11,2,2,30,0),"SCIENCE_HEADER")
    require(all(h[key]==mh[key] for key in ("FIELDID","FILTERID","OBSJD","EXPTIME")) and
            flags.dtype.kind in "iu","MASK_HEADER")
    center=np.rint(pixels(wcs,sky)).astype(int)
    eligible=np.flatnonzero(in_bounds(center,image.shape)&in_bounds(center+step,image.shape))
    sx,sy=center[:,eligible]
    mask_float=pixels(mw,wcs.pixel_to_world(sx,sy))
    native=np.rint(mask_float).astype(int)
    require(np.max(np.abs(mask_float-native))<.02 and
            np.all(native-center[:,eligible]==(native-center[:,eligible])[:,:1]),"MASK_GRID")
    inside=in_bounds(native,flags.shape,1)&in_bounds(native+step,flags.shape,1)
    eligible=eligible[inside]
    mx,my=native[:,inside]
    good=np.ones(len(eligible),dtype=bool)
    for dx in range(-1,step+2):
        for dy in range(-1,step+2):
            good &= flags[my+dy,mx+dx]==0
    chosen=eligible[good]
    sx,sy=center[:,chosen]
    block=np.array([image[sy,sx],image[sy,sx+step],image[sy+step,sx],
                    image[sy+step,sx+step]],dtype=np.float64)
    center_dn=np.full(len(sky),np.nan)
    response=np.full(len(sky),np.nan)
    center_dn[chosen]=np.median(block,axis=0)
    response[chosen]=.5*(block[0]-block[1]-block[2]+block[3])
    return center_dn,response,float(h["GAIN"])


def measure(before,after,config,np):
    low,base,gain0=before
    high,lunar,gain1=after
    good=np.isfinite(low)&np.isfinite(high)&np.isfinite(base)&np.isfinite(lunar)
    count=int(good.sum())
    fraction=float(good.mean())
    info=dict(nCommon=count,commonFraction=fraction)
    if count<config["minimumCommon"] or fraction<config["minimumFraction"]:
        return dict(**info,status="INSUFFICIENT_SUPPORT")
    def variance(values):
        values=values[good]
        return float((1.482602218505602*np.median(np.abs(values-np.median(values))))**2)
    require(gain0==gain1 and gain0>0,"SAME_GAIN")
    var0,var1=variance(base),variance(lunar)
    signal=float(np.median(high[good]-low[good]))
    predicted=signal/gain0
    observed=var1-var0
    ratio=(observed/predicted if abs(signal)>=config["ratioMinAbsoluteSignalDn"] else None)
    return dict(**info,status="MEASURED",gain=gain0,signalDifferenceDn=signal,baselineNoiseVariance=var0,
                comparisonNoiseVariance=var1,varianceDifferenceDn2=observed,
                poissonOnlyDifferenceDn2=predicted,observedToPoisson=ratio)


def main(root,data,output):
    lib=dict(__name__="native_sampler")
    exec(compile(pinned(SAMPLER,SAMPLER_HASH),str(SAMPLER),"exec"),lib)
    np,u,SkyCoord=(lib[key] for key in ("np","u","SkyCoord"))
    config=json.loads(pinned(root/"protocollo.json",PLAN_HASH))
    baseline=json.loads(pinned(data/"riscontro.json",config["reportSha256"]))
    pairs=[p for p in baseline["pairs"] if "comparisonMinusBaselineDn" in p]
    require(len(pairs)==10 and sum(p["group"]=="lunar" for p in pairs)==7,"PAIR_SCOPE")
    index={}
    for name,pin in config["manifests"].items():
        raw=pinned(data/name,pin)
        rows=json.loads(raw)
        for row in rows:
            key=row["ref"],row["kind"]
            require((name=="acquisizione.json" and key not in index) or
                    (name!="acquisizione.json" and index[key].get("unavailable")),"PRODUCT_SCOPE")
            index[key]=row
    require(len(index)==112,"PRODUCT_ROSTER")
    extent=config["gridExtentArcsec"]
    axis=np.arange(-extent,extent+1,config["gridArcsec"])
    east,north=[a.ravel() for a in np.meshgrid(axis,axis)]
    distance=np.hypot(east,north)
    inner,outer=config["radiiArcsec"]
    keep=(distance>=inner)&(distance<=outer)
    target=SkyCoord(*config["target"],unit="deg",frame="icrs")
    sky=SkyCoord(east[keep]*u.arcsec,north[keep]*u.arcsec,frame=target.skyoffset_frame()).transform_to("icrs")

    def get(ref,kind):
        info=index[ref,kind]
        name=f"ztf_{ref}_000282_zr_c11_o_q2_{kind}.fits"
        require(info["file"]==name,"FITS_FILENAME")
        return lib["read_image"](data/name,info["sha256"])

    rows=[]
    for pair in pairs:
        sample_rows={}
        for step in config["stepsPixels"]:
            before,after=(sample(get(pair[side],"sciimg"),get(pair[side],"mskimg"),sky,step,lib)
                          for side in ("baseline","comparison"))
            sample_rows[str(step)]=measure(before,after,config,np)
        rows.append(dict(group=pair["group"],year=pair["year"],baseline=pair["baseline"],
                         comparison=pair["comparison"],measurements=sample_rows))
    summary={}
    for step in config["stepsPixels"]:
        for group in ("lunar","control"):
            selected=[r["measurements"][str(step)] for r in rows if r["group"]==group]
            valid=[r for r in selected if r["status"]=="MEASURED"]
            ratios=[r["observedToPoisson"] for r in valid if r["observedToPoisson"] is not None]
            summary[f"{group}-{step}"]=dict(candidates=len(selected),measured=len(valid),
                varianceIncrease=sum(r["varianceDifferenceDn2"]>0 for r in valid),
                varianceDifferenceRange=[min(r["varianceDifferenceDn2"] for r in valid),
                                         max(r["varianceDifferenceDn2"] for r in valid)] if valid else None,
                poissonRatioRange=[min(ratios),max(ratios)] if ratios else None,
                poissonRatioMedian=float(np.median(ratios)) if ratios else None)
    result=dict(schema="BKL046_ZTF_M20_NATIVE_PIXEL_NOISE_V1",planSha256=PLAN_HASH,
                skySamples=len(sky),summary=summary,pairs=rows,scientificClosures=0,nativeExecutions=0)
    with output.open("x",encoding="utf-8",newline="\n") as writer:
        writer.write(json.dumps(result,sort_keys=True,indent=2,allow_nan=False)+"\n")
    print(json.dumps(summary,sort_keys=True))


if __name__=="__main__":
    main(*(Path(x) for x in sys.argv[1:]))