"""Compare center sampling and finite ZTF pixel integration on the same held stars."""

from hashlib import sha256
import json
from pathlib import Path
import sys


SOURCE = "BKL046-ZTF-M20-PS1-PSF-20261207/misura.py"
PIN = "3b8631cbc9c986ec55d6db4dcd4bb630a5f3c335f459ace806d43da28c7ccce6"
FWHM = 2.3548200450309493


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def trial(np, stars, stamps, xy, groups, nights):
    def separable(values, kernel):
        along = lambda image: np.apply_along_axis(np.convolve, 1, image, kernel, "same")
        return along(along(values).T).T

    def bilinear(data, x, y):
        xi, yi = np.floor(x).astype(int), np.floor(y).astype(int)
        need((xi >= 0).all() and (yi >= 0).all()
             and (xi+1 < data.shape[1]).all() and (yi+1 < data.shape[0]).all(), "WCS_STAMP_BOUNDARY")
        a, b = x-xi, y-yi
        return ((1-a)*(1-b)*data[yi,xi]+a*(1-b)*data[yi,xi+1]
                +(1-a)*b*data[yi+1,xi]+a*b*data[yi+1,xi+1])

    def prediction(source, target, delta):
        data, mask, scale, pswcs, psx, psy, px0, py0, _ = source
        _, valid, _, zwcs, zx, zy, x0, y0, weights = target
        sigma = np.sqrt(delta)/scale
        radius = int(np.ceil(4*sigma))
        interval = np.arange(-radius,radius+1)
        kernel = np.exp(-0.5*(interval/sigma)**2)
        kernel /= kernel.sum()
        coverage = separable(mask.astype(float),kernel)
        smooth = separable(np.where(mask,data,0),kernel)
        yy, xx = np.nonzero(valid & (weights[-1]>0))
        aperture = [weight[yy,xx] for weight in weights]
        center_x, center_y = pswcs.world_to_pixel(zwcs.pixel_to_world(zx,zy))

        def evaluate(samples):
            offsets = (np.arange(samples)+0.5)/samples-0.5
            ox, oy = np.meshgrid(offsets,offsets)
            wx, wy = pswcs.world_to_pixel(zwcs.pixel_to_world(xx[:,None]+x0+ox.ravel(),
                                                             yy[:,None]+y0+oy.ravel()))
            wx, wy = wx+psx-center_x-px0, wy+psy-center_y-py0
            observed = bilinear(coverage,wx,wy)
            if np.min(observed) < 0.99:
                return None
            value = np.mean(bilinear(smooth,wx,wy)/observed,axis=1)
            flux = np.array([value @ weight for weight in aperture])
            if not np.isfinite(flux).all() or flux[-1] <= 0:
                return None
            return flux[:-1]/flux[-1]

        return [evaluate(samples) for samples in (1,5,9)]

    def metrics(errors):
        return dict(medianAbs=np.median(np.abs(errors),axis=0).tolist(),
                    p90Abs=np.percentile(np.abs(errors),90,axis=0).tolist(),
                    medianSigned=np.median(errors,axis=0).tolist())

    source_width = np.array([row["ps1"]["momentGaussianEquivalentFwhmArcsec"] for row in stars])
    native = np.array([row["ps1"]["enclosedFractionArcsec"] for row in stars])
    results = {}
    for night in nights:
        obs = np.array([row["night"][night]["enclosedFractionArcsec"] for row in stars])
        ztf_width = np.array([row["night"][night]["momentGaussianEquivalentFwhmArcsec"] for row in stars])
        deltas = (ztf_width**2-source_width**2)/FWHM**2
        estimates = np.full((len(stars),3,3),np.nan)
        for group in range(4):
            training = groups!=group
            delta = np.median(deltas[training])
            need(delta>0 and training.sum()>=24,"TRAINING_KERNEL")
            for i in np.flatnonzero(~training):
                key = stars[i]["id"]
                for j, values in enumerate(prediction(stamps[key,"PS1"],stamps[key,night],delta)):
                    if values is not None:
                        estimates[i,j] = values
        paired = np.isfinite(estimates).all(axis=(1,2))
        need(paired.sum()>=24 and all((paired & (groups==group)).sum()>=4
                                    for group in range(4)),"HELD_SUPPORT")
        actual = obs[paired]
        center, fine5, fine9 = estimates[paired].transpose(1,0,2)
        results[night] = dict(paired=int(paired.sum()),
            groups=[int((paired & (groups==group)).sum()) for group in range(4)],
            native=metrics(native[paired]-actual), ztfCenter=metrics(center-actual),
            ztfPixel5=metrics(fine5-actual), ztfPixel9=metrics(fine9-actual),
            numericalDifference5vs9=metrics(fine5-fine9),
            fractionImproved9OverCenter=np.mean(np.abs(fine9-actual)<np.abs(center-actual),axis=0).tolist())
    return results


def main(root, work):
    raw = (root/SOURCE).read_bytes()
    need(sha256(raw).hexdigest()==PIN,"STELLAR_DRIVER_HASH")
    source = raw.decode("utf-8-sig")
    replacements = {
        "    record={}":"    record={}\n    stamps={}",
        "def shape(image,wcs,sky,valid_at):":"def shape(image,wcs,sky,valid_at,key):",
        '            return dict(\n                momentGaussianEquivalentFwhmArcsec':
            '            weights=[aperture_fraction(sx,sy,r/scale) for r in (1.,2.,3.,5.)]\n'
            '            stamps[key]=(data,valid,scale,wcs,cx,cy,ix-radius,iy-radius,weights)\n'
            '            return dict(\n                momentGaussianEquivalentFwhmArcsec',
        'shape(ps_image,ps_wcs,coord,ps_valid)':'shape(ps_image,ps_wcs,coord,ps_valid,(star["objID"],"PS1"))',
        'shape(image,wcs,coord,valid)':'shape(image,wcs,coord,valid,(star["objID"],name))',
        "        ps1_width=":
            '        record["pixelTransfer"]=trial(np,by_star,stamps,xy,groups,nights)\n        ps1_width=',
    }
    for old,new in replacements.items():
        need(source.count(old)==1,"STELLAR_DRIVER_INTERFACE")
        source=source.replace(old,new)
    scope=dict(__name__="m20_pixels",trial=trial)
    exec(compile(source,str(root/SOURCE),"exec"),scope)
    parent=scope["main"](root,work)
    return dict(schema="BKL046_M20_HELD_STELLAR_PIXEL_TRANSFER_V1",driverSha256=PIN,
                nativeStars=parent["result"]["jointStars"], parentPins=parent["pins"],
                aperturesArcsec=[1,2,3], normalizerArcsec=5, subsamplesPerAxis=[1,5,9],
                coverageMinimum=0.99, sourceCentroidsMeasuredInEachSurvey=True,
                results=parent["result"]["pixelTransfer"], nativeExecutions=0, scientificClosures=0)


if __name__=="__main__":
    report=main(Path(sys.argv[1]),Path(sys.argv[2]))
    with Path(sys.argv[3]).open("x",encoding="utf-8",newline="\n") as out:
        json.dump(report,out,sort_keys=True,indent=2,allow_nan=False)
        out.write("\n")