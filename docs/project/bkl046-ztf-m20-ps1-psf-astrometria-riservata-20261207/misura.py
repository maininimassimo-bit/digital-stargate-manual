"""Repeat the pixel comparison with ZTF centroid transfer fitted off quadrant."""

from hashlib import sha256
import json
from pathlib import Path
import sys


SOURCE = "BKL046-ZTF-M20-PS1-PSF-Pixel-20261207/misura.py"
PIN = "c9229015ec8e124e7ff21325092977c6cf1af5f794e42da98d7a703dfb830450"


def replace(source, old, updated):
    if source.count(old) != 1:
        raise ValueError("Unexpected parent interface: " + old)
    return source.replace(old, updated)


NEW_TRIAL_TAIL = '''
    arms = ("measured", "wcs", "offset", "plane")
    source_width = np.array([row["ps1"]["momentGaussianEquivalentFwhmArcsec"] for row in stars])
    design = np.column_stack((np.ones(len(stars)),(xy-np.mean(xy,axis=0))/np.std(xy,axis=0)))
    results = {}
    for night in nights:
        obs = np.array([row["night"][night]["enclosedFractionArcsec"] for row in stars])
        ztf_width = np.array([row["night"][night]["momentGaussianEquivalentFwhmArcsec"] for row in stars])
        deltas = (ztf_width**2-source_width**2)/FWHM**2
        estimates = np.full((len(stars),len(arms),2,3),np.nan)
        targets = [stamps[row["id"],night] for row in stars]
        sources = [stamps[row["id"],"PS1"] for row in stars]
        measured = np.array([[target[4],target[5]] for target in targets])
        ideal = np.array([target[3].world_to_pixel(source[3].pixel_to_world(source[4],source[5]))
                          for source,target in zip(sources,targets,strict=True)])
        difference = measured-ideal
        projected = {arm:np.empty_like(measured) for arm in arms}
        projected["measured"][:] = measured
        projected["wcs"][:] = ideal
        for group in range(4):
            training = groups!=group
            delta = np.median(deltas[training])
            need(delta>0 and training.sum()>=24 and np.linalg.matrix_rank(design[training])==3,"TRAINING_KERNEL")
            offset = np.median(difference[training],axis=0)
            plane = np.linalg.lstsq(design[training],difference[training],rcond=None)[0]
            projected["offset"][~training] = ideal[~training]+offset
            projected["plane"][~training] = ideal[~training]+design[~training]@plane
            for i in np.flatnonzero(~training):
                for a, arm in enumerate(arms):
                    pair = prediction(sources[i],targets[i],delta,projected[arm][i])
                    for j, values in enumerate(pair):
                        if values is not None:
                            estimates[i,a,j] = values
        paired = np.isfinite(estimates).all(axis=(1,2,3))
        need(paired.sum()>=24 and all((paired & (groups==group)).sum()>=4
                                    for group in range(4)),"HELD_SUPPORT")
        actual = obs[paired]
        cases = {}
        for a, arm in enumerate(arms):
            center, pixel = estimates[paired,a].transpose(1,0,2)
            offset_arcsec = (projected[arm][paired]-measured[paired])*np.array([t[2] for t in targets])[paired,None]
            radial = np.linalg.norm(offset_arcsec,axis=1)
            cases[arm] = dict(astrometryMedianArcsec=float(np.median(radial)),
                astrometryP90Arcsec=float(np.percentile(radial,90)), ztfCenter=metrics(center-actual),
                ztfPixel9=metrics(pixel-actual),
                fractionImproved9OverCenter=np.mean(np.abs(pixel-actual)<np.abs(center-actual),axis=0).tolist())
        results[night] = dict(paired=int(paired.sum()), groups=[int((paired & (groups==g)).sum()) for g in range(4)],
            methods=cases)
    return results
'''


def main(root, work):
    raw = (root / SOURCE).read_bytes()
    if sha256(raw).hexdigest() != PIN:
        raise ValueError("Unexpected pixel transfer driver")
    source = raw.decode("utf-8-sig")
    source = replace(source, "def prediction(source, target, delta):", "def prediction(source, target, delta, projected):")
    source = replace(source, "zwcs.pixel_to_world(zx,zy)", "zwcs.pixel_to_world(*projected)")
    source = replace(source, "(1,5,9)]", "(1,9)]")
    start = source.index('    source_width = ')
    end = source.index('\n\ndef main(', start)
    source = source[:start] + NEW_TRIAL_TAIL + source[end:]
    scope = dict(__name__="m20_centroid_prediction")
    exec(compile(source,str(root/SOURCE),"exec"),scope)
    report = scope["main"](root,work)
    return {**report,"schema":"BKL046_M20_HELD_STELLAR_ASTROMETRY_TRANSFER_V1",
            "sourcePixelTransferSha256":PIN,"subsamplesPerAxis":[1,9],
            "sourceCentroidsMeasuredInEachSurvey":None,
            "centroidFitExcludesTargetQuadrant":True,"observedCentersUsedForEvaluationApertures":True}


if __name__=="__main__":
    report=main(Path(sys.argv[1]),Path(sys.argv[2]))
    with Path(sys.argv[3]).open("x",encoding="utf-8",newline="\n") as out:
        json.dump(report,out,sort_keys=True,indent=2,allow_nan=False)
        out.write("\n")