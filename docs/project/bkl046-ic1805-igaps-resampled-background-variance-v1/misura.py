import csv
from collections import defaultdict
from hashlib import file_digest
import json
from pathlib import Path
import sys

sys.path.insert(0,sys.argv.pop(1))
import numpy as np
from astropy.coordinates import SkyCoord
from astropy.io import fits
from astropy.time import Time
from astropy.wcs import WCS

EDGE=64
SIZES=(1,3,7)
PHASES=((0.,0.),(.5,0.),(.5,.5),(.25,.75))
INDEX_PIN="9f2f44db691c31316754735e2036c85250802210b9dd819a4c51afd68fa63b54"
MAP_PIN="94999d60422202ab0be2c9399744254c82171afbe84a65726a6177a0da66bf48"
GAIA_PIN="d2976d0ce4e7801258ba4d5b878f964e08a09e08ca307883dc10391a46b9f8ad"


def sha(path):
    with path.open("rb") as f:
        return file_digest(f,"sha256").hexdigest()


def seal(path,value):
    raw=(json.dumps(value,indent=2,sort_keys=True,allow_nan=False)+"\n").encode()
    if path.exists():
        if path.read_bytes()!=raw:
            raise ValueError(f"Replay differs: {path}")
    else:
        with path.open("xb") as out:
            out.write(raw)


def taps(tx,ty):
    return [(dy,dx,wx*wy) for dx,wx in enumerate((1-tx,tx))
            for dy,wy in enumerate((1-ty,ty))]


def measured(patch,phase,n):
    resampled=sum(w*patch[dy:dy+EDGE-1,dx:dx+EDGE-1] for dy,dx,w in taps(*phase))
    windows=np.lib.stride_tricks.sliding_window_view(resampled,(n,n))[::n+2,::n+2]
    return float(np.var(windows.sum(axis=(-2,-1)),ddof=1)),int(np.prod(windows.shape[:2]))


def lag_map(patch):
    size=max(SIZES)
    corr=np.fft.irfft2(np.abs(np.fft.rfft2(patch,s=(2*EDGE,2*EDGE)))**2,s=(2*EDGE,2*EDGE))
    return { (dy,dx):float(corr[dy,dx]/((EDGE-abs(dy))*(EDGE-abs(dx))))
             for dy in range(-size,size+1) for dx in range(-size,size+1) }


def predict(cov,phase,n):
    weights=np.zeros((n+1,n+1))
    local=taps(*phase)
    for dy,dx,w in local:
        weights[dy:dy+n,dx:dx+n]+=w
    yd,xd=np.nonzero(weights)
    values=weights[yd,xd]
    diag=n*n*sum(w*w for _,_,w in local)*cov[0,0]
    sharing=float(values@values)*cov[0,0]
    full=sum(float(a*b)*cov[ya-yb,xa-xb] for ya,xa,a in zip(yd,xd,values,strict=True)
             for yb,xb,b in zip(yd,xd,values,strict=True))
    return dict(diagonalOutput=diag,independentInputSharing=sharing,rawLagCovariance=full)


def main():
    b,source,upstream,catalog=map(Path,sys.argv[1:])
    paths=(source/"acquisizione.json",upstream/"acquisizione-confmap.json",catalog)
    if tuple(sha(p) for p in paths)!=(INDEX_PIN,MAP_PIN,GAIA_PIN):
        raise ValueError("Illuminated input pin differs")
    protocol=dict(schema="BKL046_IC1805_IGAPS_RESAMPLED_BACKGROUND_V1",axes=["NOISE_FLUX/3"],
        phases=PHASES,squareApertures=SIZES,tileSize=EDGE,tileCenterStride=256,
        fields=["0834o_nov2003","0834o_nov2013"],band="r_i",
        selection="64x64 native detector tiles, confidence >=80 throughout, no catalog Gaia source within 64 pixels of the center, no saturation, reject extreme residuals beyond 15 robust sigma.",
        filtering="Remove a fitted planar background from each tile before covariance estimation.",
        holdout="Two parity partitions of predetermined tile lattice. Covariance is estimated from training tiles and compared to errors in heldout tiles. Apertures are separated by two output pixels.",
        robustComparison="Alongside the average covariance, report the median training-tile predicted variance for each aperture.",
        interpretation="Variance of residuals in illuminated images after fixed masks and detrending, with possible unresolved sky structure. No estimate of read noise or validation of a native PixInsight resampling operator.")
    seal(b/"protocollo-finale.json",protocol)
    acquisition=json.loads(paths[0].read_bytes())
    maps=json.loads(paths[1].read_bytes())
    with catalog.open(newline="",encoding="utf-8-sig") as f:
        stars=list(csv.DictReader(f))
    def cols(name):
        return np.array([float(r[name]) if r[name] else np.nan for r in stars])
    ra,dec,pr,pd,ref=map(cols,("ra","dec","pmra","pmdec","ref_epoch"))
    known=np.isfinite(pr+pd+ref)
    sy,sx=np.mgrid[:EDGE,:EDGE]
    design=np.column_stack((np.ones(EDGE*EDGE),(sx.ravel()-EDGE/2)/EDGE,(sy.ravel()-EDGE/2)/EDGE))
    project=np.linalg.pinv(design)
    trials=[]
    selections=[]
    for r in acquisition:
        if r["band"]!="r_i":
            continue
        m=maps[r["confmap"]]
        original=source/r["file"]
        confpath=upstream/"confmap"/m["file"]
        if (sha(original),sha(confpath))!=(r["sha256"],m["sha256"]):
            raise ValueError("Image or confidence map differs")
        with fits.open(original,memmap=False) as raw,fits.open(confpath,memmap=False) as cf:
            h,data=raw[1].header,raw[1].data
            quality=cf[r["ccd"]]
            if h["IMAGEID"]!=r["ccd"] or h["RUN"]!=r["run"] or h["CCDNAME"]!=quality.header["CCDNAME"]:
                raise ValueError("Detector identity differs")
            dt=Time(h["MJD-OBS"],format="mjd").jyear-ref[known]
            stars_ra,stars_dec=ra.copy(),dec.copy()
            stars_ra[known]+=pr[known]*dt/(3.6e6*np.cos(np.deg2rad(dec[known])))
            stars_dec[known]+=pd[known]*dt/3.6e6
            gx,gy=WCS(h,naxis=2).world_to_pixel(SkyCoord(stars_ra,stars_dec,unit="deg"))
            eligible=[]
            reasons=defaultdict(int)
            for iy,y in enumerate(range(128,data.shape[0]-128,256)):
                for ix,x in enumerate(range(128,data.shape[1]-128,256)):
                    arr=data[y-32:y+32,x-32:x+32].astype(float)
                    qc=quality.data[y-32:y+32,x-32:x+32]
                    state="ACCEPTED"
                    if np.any((gx-x)**2+(gy-y)**2<=64**2):
                        state="GAIA_NEIGHBOR"
                    elif not np.isfinite(arr).all() or np.min(qc)<80 or np.max(arr)>=.8*h["SATURATE"]:
                        state="DETECTOR_QUALITY"
                    else:
                        a=arr.ravel()
                        a=a-design@(project@a)
                        sigma=1.4826*np.median(np.abs(a-np.median(a)))
                        if sigma<=0 or np.max(np.abs(a))/sigma>15:
                            state="EXTREME_OR_DEGENERATE_RESIDUAL"
                        else:
                            patch=a.reshape(EDGE,EDGE)
                            eligible.append(dict(ix=ix,iy=iy,parity=(ix+iy)%2,patch=patch,cov=lag_map(patch)))
                    reasons[state]+=1
            selections.append(dict(frame=r["file"],field=r["field"],ccd=r["ccd"],selection=dict(reasons),
                                   splitCounts=[sum(v["parity"]==p for v in eligible) for p in (0,1)],
                                   neighborsInTrainingSource=len(ra)))
        for parity in (0,1):
            train=[p for p in eligible if p["parity"]==parity]
            held=[p for p in eligible if p["parity"]!=parity]
            if min(len(train),len(held))<8:
                continue
            cov={k:float(np.mean([v["cov"][k] for v in train])) for k in train[0]["cov"]}
            for phase in PHASES:
                for n in SIZES:
                    expected=predict(cov,phase,n)
                    component=[predict(v["cov"],phase,n) for v in train]
                    for mode in ("independentInputSharing","rawLagCovariance"):
                        expected["medianTrainingTile-"+mode]=float(np.median([v[mode] for v in component]))
                    for tile in held:
                        obs,k=measured(tile["patch"],phase,n)
                        trials.append(dict(frame=r["file"],field=r["field"],ccd=r["ccd"],split=parity,
                            tile=[tile["ix"],tile["iy"]],phase=phase,apertureSide=n,samples=k,
                            measuredVariance=obs,predicted=expected,inputNeighborCovarianceRatio=[
                                cov[0,1]/cov[0,0],cov[1,0]/cov[0,0]],
                            errors={mode:abs(value/obs-1) if value>0 and obs>0 else None
                                    for mode,value in expected.items()}))
    generator=np.random.default_rng(571)
    probe=generator.normal(size=(EDGE,EDGE))
    expected=lag_map(probe)
    for dy,dx in [(0,0),(0,1),(2,-3),(-7,2)]:
        a=probe[max(dy,0):EDGE+min(dy,0),max(dx,0):EDGE+min(dx,0)]
        other=probe[max(-dy,0):EDGE+min(-dy,0),max(-dx,0):EDGE+min(-dx,0)]
        if abs(expected[dy,dx]-float(np.mean(a*other)))>1e-12:
            raise ValueError("Direct covariance calculation differs from FFT")
    white={(dy,dx):float(dy==dx==0) for dy,dx in expected}
    if not all(np.isclose(predict(white,phase,n)["rawLagCovariance"],
                         predict(white,phase,n)["independentInputSharing"])
               for phase in PHASES for n in SIZES):
        raise ValueError("White-input calculation differs")
    rows=[]
    for phase in PHASES:
        for n in SIZES:
            data=[r for r in trials if r["phase"]==phase and r["apertureSide"]==n]
            if not data:
                continue
            fields={}
            for mode in data[0]["errors"]:
                values=[r["errors"][mode] for r in data if r["errors"][mode] is not None]
                fields[mode]=dict(medianError=float(np.median(values)),within10Percent=sum(v<=.1 for v in values),
                                  nonpositiveOrUndefined=len(data)-len(values))
            rows.append(dict(phase=phase,apertureSide=n,measurements=len(data),methods=fields,
                             empiricalToDiagonal=float(np.median([r["measuredVariance"]/r["predicted"]["diagonalOutput"] for r in data]))))
    out=dict(schema=protocol["schema"],protocolSha256=sha(b/"protocollo-finale.json"),frames=selections,
             verifiedDirectCovarianceControls=True, summary=rows,trials=trials,nativeExecutions=0,scienceClosures=0)
    seal(b/"riscontro-verificato.json",out)
    compact={k:value for k,value in out.items() if k!="trials"}
    compact.update(fullReadbackSha256=sha(b/"riscontro-verificato.json"), comparisons=len(trials))
    seal(b/"riepilogo.json",compact)
    print(json.dumps(dict(frames=len(selections),tiles=sum(v["selection"].get("ACCEPTED",0) for v in selections),
                         compared=len(trials),summary=rows)))


if __name__=="__main__":
    main()
