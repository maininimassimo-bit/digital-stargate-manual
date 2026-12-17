"""Compare area-matched pseudo-line measurements between repeated MUSE visits."""
from collections import defaultdict
import hashlib
import json
from pathlib import Path
import sys
import warnings

PIN = "a9e051b3fd710b44bcbe489a687fb4eb766cb49a4ccb42822bf8b0faf23a353a"

def checked(path, expected):
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != expected:
        raise ValueError(f"Digest mismatch: {path.name}")
    return raw

def main(runtime, cubes, roster, protocol):
    sys.path.insert(0, str(runtime))
    import numpy as np
    from astropy.io import fits
    from astropy.wcs import FITSFixedWarning, WCS

    plan = json.loads(checked(protocol, PIN))
    entries = json.loads(checked(roster, plan["cubeRosterSha256"]))["evaluationProducts"]
    train = list(map(tuple, plan["trainWindowsAngstrom"]))
    held = list(map(tuple, plan["heldWindowsAngstrom"]))
    grid = plan["gridCentersPixel"]
    width = plan["apertureWidthPixel"]

    def load(entry):
        path = cubes / entry["name"]
        if path.stat().st_size != entry["bytes"]:
            raise ValueError("Unexpected cube size")
        checked(path, entry["sha256"])
        with fits.open(path, memmap=True, lazy_load_hdus=False) as ff:
            data, stat = ff["DATA"], ff["STAT"]
            if data.shape != stat.shape:
                raise ValueError("DATA/STAT shape mismatch")
            h = data.header
            keys = ("CRVAL3","CRPIX3","CD3_3","CTYPE3","CUNIT3")
            if (any(h[k] != stat.header[k] for k in keys)
                or h["CTYPE3"] != "AWAV" or h["CUNIT3"].casefold() != "angstrom"):
                raise ValueError("DATA/STAT spectral WCS mismatch")
            with warnings.catch_warnings():
                warnings.filterwarnings("ignore", category=FITSFixedWarning, message=".*unitfix.*")
                wcs = WCS(h).celestial
            wave = h["CRVAL3"] + (np.arange(data.shape[0])+1-h["CRPIX3"]) * h["CD3_3"]
            return np.array(data.data,dtype=float), np.array(stat.data,dtype=float), wave, wcs, h["BUNIT"], h["CD3_3"]

    def footprint(center, limit):
        coord = np.arange(limit)
        left, right = center - width/2, center + width/2
        area = np.maximum(0, np.minimum(coord+0.5,right)-np.maximum(coord-0.5,left))
        chosen = area > 1e-8
        if abs(area[chosen].sum()-width) > 1e-7:
            return None
        return coord[chosen], area[chosen]

    def read_aperture(data, var, location):
        ys, xs, weights = location
        pixels, v = data[:,ys[:,None],xs], var[:,ys[:,None],xs]
        valid = np.all(np.isfinite(pixels) & np.isfinite(v) & (v > 0), axis=(1,2))
        return np.einsum("nij,ij->n",pixels,weights), np.einsum("nij,ij->n",v,weights**2), valid

    def residual(w, flux, variance):
        sigma = np.sqrt(variance)
        design = np.column_stack((np.ones_like(w),w-w.mean()))/sigma[:,None]
        q, _ = np.linalg.qr(design,mode="reduced")
        scaled = flux/sigma
        return scaled-q@(q.T@scaled)

    def estimate(w, flux, variance, step, center):
        shape = np.exp(-4*np.log(2)*((w-center)/plan["fwhmAngstrom"])**2)
        shape /= shape.sum()*step
        sigma = np.sqrt(variance)
        design = np.column_stack((np.ones_like(w),w-w.mean(),shape))/sigma[:,None]
        q,r = np.linalg.qr(design,mode="reduced")
        coefficient = np.linalg.solve(r,q.T)[2]
        if not np.allclose(coefficient @ design, [0,0,1], atol=1e-10, rtol=0):
            raise ValueError("Invalid line estimator")
        return float(coefficient@(flux/sigma)), coefficient

    scores, excluded, abstentions, geometry = [], [], [], []
    for left,right in plan["pairs"]:
        a,b = entries[left-1],entries[right-1]
        if a["product"] == b["product"]:
            raise ValueError("Pair reuses one ESO product")
        f1,v1,w1,c1,u1,step = load(a)
        f2,v2,w2,c2,u2,step2 = load(b)
        if u1 != u2 or step != step2 or len(w1)!=len(w2):
            raise ValueError("Incompatible flux or spectral sampling")
        wavelength_shift = float(np.max(np.abs(w1-w2)))
        if wavelength_shift > plan["maximumWavelengthOffsetAngstrom"]:
            raise ValueError("Wavelength offset exceeds frozen tolerance")
        w = (w1+w2)/2
        cy,cx = np.meshgrid(grid,grid,indexing="ij")
        tx,ty = c2.world_to_pixel(c1.pixel_to_world(cx,cy))
        dx,dy = float(np.median(tx-cx)),float(np.median(ty-cy))
        drift = float(max(np.max(abs(tx-cx-dx)),np.max(abs(ty-cy-dy))))
        if drift > plan["maximumSpatialOffsetVariationPixel"]:
            raise ValueError("WCS transformation is not a translation at frozen tolerance")
        geometry.append(dict(pair=[left,right], spatialShiftPixel=[dx,dy], maxSpatialShiftDriftPixel=drift,
                             maxWavelengthOffsetAngstrom=wavelength_shift))
        support = [set(),set()]
        samples = defaultdict(list)
        for iy,y in enumerate(grid):
            for ix,x in enumerate(grid):
                locations = []
                for frame, px, py in ((f1,x,y),(f2,x+dx,y+dy)):
                    ax,ay = footprint(px,frame.shape[2]),footprint(py,frame.shape[1])
                    if ax is None or ay is None:
                        break
                    xs,wx = ax
                    ys,wy = ay
                    locations.append((ys,xs,wy[:,None]*wx))
                if len(locations)!=2:
                    excluded.append(dict(pair=[left,right],pixel=[x,y],reason="INSUFFICIENT_FOOTPRINT"))
                    continue
                for frame,(ys,xs,_) in enumerate(locations):
                    pixels={(int(yy),int(xx)) for yy in ys for xx in xs}
                    if pixels & support[frame]:
                        raise ValueError("Evidence apertures share native pixels")
                    support[frame].update(pixels)
                a_flux,a_var,valid_a=read_aperture(f1,v1,locations[0])
                b_flux,b_var,valid_b=read_aperture(f2,v2,locations[1])
                for lo,hi in train+held:
                    selected=valid_a & valid_b & (w>=lo) & (w<=hi)
                    if selected.sum() < plan["minChannels"]:
                        excluded.append(dict(pair=[left,right],pixel=[x,y],window=[lo,hi],reason="INSUFFICIENT_CHANNELS"))
                        continue
                    samples[(lo,hi),(ix+iy)%2].append((x,y,w[selected],a_flux[selected],b_flux[selected],
                                                     a_var[selected],b_var[selected]))

        for parity in (0,1):
            means=[]
            counts=[]
            for band in train:
                data=samples[band,1-parity]
                counts.append(len(data))
                if len(data)<plan["minTrainingAperturesPerWindow"]:
                    continue
                metrics=[]
                for _,_,wave,aa,bb,vv,uu in data:
                    z=residual(wave,aa-bb,vv+uu)
                    adjacent=np.isclose(np.diff(wave),step,rtol=0,atol=1e-8)
                    x,y=z[:-1][adjacent],z[1:][adjacent]
                    norms=np.linalg.norm(x)*np.linalg.norm(y)
                    if len(x)<3 or norms<=0:
                        raise ValueError("Insufficient training autocorrelation")
                    metrics.append((float(z@z/(len(z)-2)),float(x@y/norms)))
                means.append(np.mean(metrics,axis=0))
            if len(means)!=2:
                abstentions.append(dict(pair=[left,right],heldParity=parity,trainingCounts=counts,
                                       heldCases=sum(len(samples[band,parity]) for band in held)))
                continue
            scale,rho=map(float,np.mean(means,axis=0))
            if scale <=0 or not -1<rho<1:
                raise ValueError("Invalid difference covariance")
            for band in held:
                for x,y,wave,aa,bb,vv,uu in samples[band,parity]:
                    center=sum(band)/2
                    left_amp,left_coef=estimate(wave,aa,vv,step,center)
                    right_amp,right_coef=estimate(wave,bb,uu,step,center)
                    delta,coef=estimate(wave,aa-bb,vv+uu,step,center)
                    lag_float=abs(wave[:,None]-wave[None,:])/step
                    lag=np.rint(lag_float).astype(int)
                    if not np.allclose(lag,lag_float,rtol=0,atol=1e-8):
                        raise ValueError("Channel grid mismatch")
                    sigma=float(np.linalg.norm(coef))
                    sigma_ar=float(np.sqrt(scale*(coef@(rho**lag)@coef)))
                    scores.append(dict(pair=[left,right],pixels=[x,y],window=list(band),
                       trainScale=scale,trainRho=rho,differenceAmplitude=delta,singleAmplitudes=[left_amp,right_amp],
                       z=dict(leftSTAT=left_amp/float(np.linalg.norm(left_coef)),
                              rightSTAT=right_amp/float(np.linalg.norm(right_coef)),differenceSTAT=delta/sigma,
                              differenceScale=delta/(scale**0.5*sigma),differenceScaleAR1=delta/sigma_ar)))

    groups=defaultdict(list)
    for row in scores:
        groups["pooled"].append(row)
        groups["-".join(map(str,row["pair"]))].append(row)
    summary={}
    for group,rows in sorted(groups.items()):
        results={}
        for name in rows[0]["z"]:
            z=np.array([row["z"][name] for row in rows])
            results[name]=dict(cases=len(z),outsideNominal95=int(np.sum(abs(z)>plan["nominalAbsoluteZ"])),
                               absoluteZ95=float(np.quantile(abs(z),.95)))
        summary[group]=results
    return dict(schema="BKL046_NGC1850_REPEAT_VISIT_DIFFERENCE_RESULT_V1",protocolSha256=PIN,geometry=geometry,
                excluded=excluded,abstentions=abstentions,results=scores,summary=summary,
                certifiedAstrophysicalNull=False,nativeExecutions=0,scientificClosures=0)

if __name__=="__main__":
    *inputs,output=map(Path,sys.argv[1:])
    report=main(*inputs)
    with output.open("x",encoding="utf-8",newline="\n") as out:
        json.dump(report,out,sort_keys=True,indent=2,allow_nan=False)
        out.write("\n")
