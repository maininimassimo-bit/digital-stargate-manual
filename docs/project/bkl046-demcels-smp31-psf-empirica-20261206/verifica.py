"""Compare empirical and Gaussian stellar PSF cross-convolution on real SMP31 images."""
from hashlib import sha256
import json
from pathlib import Path
import sys

from astropy import units as u
import numpy as np
from scipy.ndimage import map_coordinates
from scipy.signal import fftconvolve


ROOT = Path(__file__).parent.parent
NATIVE = ROOT / "BKL046-DeMCELS-SMP31-recupero-reale-controllo-590s-20261206"
NIGHTS = ROOT / "BKL046-DeMCELS-SMP31-riferimento-notti-distinte-20261206"
CODE_SHA = "619e86929c7d6b487ecbb646e101954207f4de3ed7b55790a677ec71adc3bd9c"
NIGHTS_SHA = "057320c3fdb55903f6e0423b60be37825110a064da7471e59446772ad78056f4"
STEP = .26
HALF = 29
KERNEL_HALF = 13
GRID = np.meshgrid(np.arange(-HALF,HALF+1)*STEP,np.arange(-HALF,HALF+1)*STEP)
R = np.hypot(*GRID)
KGRID = np.meshgrid(np.arange(-KERNEL_HALF,KERNEL_HALF+1)*STEP,np.arange(-KERNEL_HALF,KERNEL_HALF+1)*STEP)
KR = np.hypot(*KGRID)
WINDOW = np.clip((3.3-KR)/.6,0,1)


def pinned(path, digest):
    data = path.read_bytes()
    if sha256(data).hexdigest() != digest:
        raise ValueError(f"{path.name}: fingerprint differs")
    return data


def sample(frame, point):
    image,dq,wcs,t = frame
    sky = point.spherical_offsets_by(GRID[0]*u.arcsec,GRID[1]*u.arcsec)
    x,y = wcs.world_to_pixel(sky)
    if np.min(x)<0 or np.min(y)<0 or np.max(x)>=image.shape[1]-1 or np.max(y)>=image.shape[0]-1:
        raise ValueError("Tangent stamp crosses detector edge")
    x0,y0 = int(np.floor(np.min(x))),int(np.floor(np.min(y)))
    x1,y1 = int(np.ceil(np.max(x)))+1,int(np.ceil(np.max(y)))+1
    cut = image[y0:y1,x0:x1]
    good = (dq[y0:y1,x0:x1] == 0) & np.isfinite(cut)
    coordinates = np.stack((y-y0,x-x0))
    val = map_coordinates(np.where(good,cut,0.),coordinates,order=1,mode="constant")
    support = map_coordinates(good.astype(float),coordinates,order=1,mode="constant") >= .999
    sky_ring = support & (R>=5) & (R<=7)
    if sky_ring.sum() < 400:
        raise ValueError("Insufficient DQ-zero sky-ring support")
    return (val-np.median(val[sky_ring]))/t,support


def normed(k):
    if float(k.sum()) <= 0:
        raise ValueError("Kernel with no positive integral")
    return k/k.sum()


def kernels(stars):
    items = []
    for image,support in stars:
        sel = slice(HALF-KERNEL_HALF,HALF+KERNEL_HALF+1)
        if not np.all(support[sel,sel][WINDOW>0]):
            continue
        items.append(normed(np.maximum(image[sel,sel],0)*WINDOW))
    if len(items) < 3:
        raise ValueError("Fewer than three training PSF stars with complete core support")
    empirical = normed(np.median(np.stack(items),axis=0))
    xy = np.stack(KGRID,axis=-1)
    center = (empirical[:,:,None]*xy).sum(axis=(0,1))
    dx = xy-center
    cov = np.einsum("ij,ijk,ijl->kl",empirical,dx,dx)
    gauss = normed(np.exp(-.5*np.einsum("ijk,kl,ijl->ij",dx,np.linalg.inv(cov),dx)))
    return dict(empirical=empirical,gaussian=gauss), dict(
        trainingStars=len(items), centerEastNorthArcsec=center.tolist(), covarianceSkyArcsec2=cov.tolist())


def broaden(stamp, kernel):
    value,valid = stamp
    weight = fftconvolve(valid.astype(float),kernel,mode="same")
    keep = weight >= .995
    data = fftconvolve(np.where(valid,value,0),kernel,mode="same")
    return np.divide(data,weight,out=np.zeros_like(data),where=keep),keep


def compare_short(a,b,ka,kb,scale):
    variants = {v:(broaden(a,kb[v]),broaden(b,ka[v])) for v in ("empirical","gaussian")}
    support = np.logical_and.reduce([stamp[1] for pair in variants.values() for stamp in pair])
    sel = (R<=2.5) & support
    if sel.sum() < .995*np.count_nonzero(R<=2.5):
        raise ValueError("Insufficient common convolution support")
    output = {}
    for family, ((short,_),(long,_)) in variants.items():
        src,dst = short[sel],long[sel]
        sums = float(src.sum()),float(dst.sum())
        if min(sums)<=0:
            raise ValueError("Nonpositive flux in evaluation aperture")
        output[family] = dict(
            scaledRmsOverReference=float(np.linalg.norm(src*scale-dst)/np.linalg.norm(dst)),
            shapeOnlyRmsOverReference=float(np.linalg.norm(src/sums[0]-dst/sums[1])/np.linalg.norm(dst/sums[1])),
            signedFluxDifferenceOverReference=sums[0]*scale/sums[1]-1,
        )
    return output


def run():
    code = NATIVE / "verifica.py"
    core = {"__name__":"pinned_code","__file__":str(code)}
    exec(compile(pinned(code,CODE_SHA),str(code),"exec"),core)
    nights = json.loads(pinned(NIGHTS / "riscontro.json",NIGHTS_SHA))
    photo,psf,cal_code,mask = (core["program"](x) for x in
        ("photometry","psf","calibrationCode","mask"))
    stars = dict(cal_code["candidates"](core["read"]("catalog")[1]))
    cal = json.loads(core["read"]("calibration")[1])
    train,held = set(cal["trainingSourceIds"]),set(cal["holdoutSourceIds"])
    assert not train & held and set(stars) == train|held
    rows = {r["observation"]:r for r in json.loads(core["read"]("detectors")[1])["observations"]}
    shorts = sorted({s for group in nights["groups"].values() for s in group})
    assert len(shorts) == 6 and set(shorts) == {s["observation"] for s in cal["shortExposures"]}
    proxy = core["C"]
    center = mask["SOURCE"]
    stellars, models, kernel_history, excluded = {},{},{},{}
    for name in (proxy,*shorts):
        frame = photo["prepare"](core["DETECTORS"],rows[name])
        data,dq,wcs,_ = frame
        joint = np.where(dq==0,data,np.nan)
        current,rejected = {},{}
        for sid,p in sorted(stars.items()):
            try:
                model = psf["width"](joint,wcs,p,0)
                c = wcs.pixel_to_world(*model["centroidXY"])
                current[sid] = sample(frame,c)
            except ValueError as exc:
                rejected[sid] = str(exc)
        stellars[name] = current
        models[name],kernel_history[name] = kernels([current[s] for s in sorted(train & current.keys())])
        excluded[name] = rejected

    reference = sample(photo["prepare"](core["DETECTORS"],rows[proxy]),center)
    reports = []
    for name in shorts:
        f = nights["fits"][name]
        east,north = f["shiftEastNorthArcsec"]
        frame = photo["prepare"](core["DETECTORS"],rows[name])
        src = sample(frame,center.spherical_offsets_by(-east*u.arcsec,-north*u.arcsec))
        narrow = f["scales"][0]
        bkl = compare_short(src,reference,models[name],models[proxy],narrow)
        diagnostic,fail = {},{}
        use = sorted(held & stellars[name].keys() & stellars[proxy].keys())
        for sid in use:
            try:
                diagnostic[sid] = compare_short(stellars[name][sid],stellars[proxy][sid],
                                                models[name],models[proxy],narrow)
            except ValueError as exc:
                fail[sid] = str(exc)
        assert len(diagnostic) >= 2
        reports.append(dict(short=name, heldStars=diagnostic, heldComparisonExclusions=fail, nebula=bkl))

    held_values = [v for r in reports for v in r["heldStars"].values()]
    nebular = [r["nebula"] for r in reports]
    result = {}
    for key, values in (("heldStars",held_values),("nebula",nebular)):
        result[key] = {}
        for m in ("scaledRmsOverReference","shapeOnlyRmsOverReference"):
            delta = [v["empirical"][m]-v["gaussian"][m] for v in values]
            result[key][m] = dict(
                comparisons=len(delta),empiricalImproves=sum(v<0 for v in delta),
                empiricalMedian=float(np.median([v["empirical"][m] for v in values])),
                gaussianMedian=float(np.median([v["gaussian"][m] for v in values])),
                medianPairedChange=float(np.median(delta)),
            )
    return dict(schema="BKL046_SMP31_EMPIRICAL_STELLAR_PSF_CROSS_CONVOLUTION_V1",
                nocturnalControlSha256=NIGHTS_SHA,pixelStepArcsec=STEP,apertureArcsec=2.5,sharedProxy=proxy,
                reciprocalConvolutionWithoutDeconvolution=True, heldStarsExcludedFromAllKernelFits=True,
                usesGaussianCentroidsForBothModels=True, usedNebularFluxToFitPSF=False,
                exactSecondMomentEqualityAfterDiscreteSamplingClaimed=False,
                independentLongProxyReplicates=0, scientificClosure=False,
                kernelAudit=kernel_history,excludedStars=excluded,summary=result,cases=reports)


if __name__ == "__main__":
    result = run()
    with Path(sys.argv[1]).open("x",encoding="utf-8",newline="\n") as out:
        json.dump(result,out,indent=2,allow_nan=False)
        out.write("\n")

