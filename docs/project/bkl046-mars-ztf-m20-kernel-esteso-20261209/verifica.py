"""Run a wider variance-matched kernel on the M20 exposures previously excluded."""
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys
from tempfile import TemporaryDirectory

from astropy.wcs.utils import proj_plane_pixel_scales
import numpy as np
from scipy.ndimage import convolve1d, maximum_filter


PARENT = "BKL046-MARS-ZTF-notti-indipendenti-20261206"
ENGINE_PIN = "75e79687302283d579180bdedb930390640b411573480cb69c71461cea9bc78d"
ARCHIVE_PIN = "9a8328322bfe1db17a3a8766b88b96d2b2d4a0d9d7371a09b0180bc3f5df6486"
MASK = np.uint16(0xffff ^ 2050)
LIMIT = 2


def weights(variance):
    if not 0 <= variance < LIMIT:
        raise ValueError("Five-tap variance outside range")
    if variance < 1:
        result = np.array([0, variance/2, 1-variance, variance/2, 0])
    else:
        step = np.array([variance/4, 1-variance/2, variance/4])
        result = np.convolve(step, step)
    if np.min(result) < 0 or not np.isclose(result.sum(), 1, atol=1e-14, rtol=0):
        raise ValueError("Kernel normalization differs")
    if not np.isclose(result @ np.square(np.arange(-2,3)), variance, atol=1e-14, rtol=0):
        raise ValueError("Kernel variance differs")
    return result


def filtered(data, variance):
    w = weights(variance)
    return convolve1d(convolve1d(data,w,axis=0),w,axis=1)[2:-2,2:-2]


def cut(data, dq, peak, stamp):
    x,y = map(int,peak)
    if not (14 <= x < data.shape[1]-14 and 14 <= y < data.shape[0]-14):
        return None
    image, mask = stamp(data,peak,14), stamp(dq,peak,14)
    finite = np.isfinite(image)
    bad = maximum_filter(~finite | ((mask & MASK) != 0), size=5)
    bad_sky = maximum_filter(~finite | (mask != 0), size=5)
    flags = np.where(bad, 1, np.where(bad_sky, 2, 0)).astype(np.uint16)
    return np.where(finite,image,0), flags[2:-2,2:-2]


def extended_experiment(shape_path, expected, derivation, name, moments):
    source = shape_path.read_bytes()
    if sha256(source).hexdigest() != expected:
        raise ValueError("Frozen experiment source differs")
    text = source.decode("utf-8")
    gate = "assert max(max(v) for v in variances) < 1"
    if text.count(gate) != 1:
        raise ValueError("Unexpected kernel domain guard")
    namespace = {"__name__":"m20_archived_shape", "__file__":str(shape_path)}
    exec(compile(text.replace(gate,gate[:-1]+"2"),str(shape_path),"exec"),namespace)
    namespace.update(cut=cut, filtered=filtered)
    return namespace["experiment"]({name:derivation},moments)


def summaries(comparison):
    output = []
    for fold in comparison["folds"]:
        metrics = {}
        for index, recipe in enumerate(("unconvolved","header","trainingMoments")):
            rows = fold["test"]
            if rows:
                values = [abs(np.log(row["ratios"][index]["3"] / row["ratios"][index]["7"])) for row in rows]
                metrics[recipe] = dict(p90AbsoluteLogGrowth=float(np.quantile(values,.9)))
            if fold["statistics"]:
                metrics[recipe]["stats"] = fold["statistics"][recipe]
        output.append(dict(trainingGroup=fold["trainingGroup"], momentTraining=fold["starsUsedForMomentFit"],
            photometricTrain=fold["commonPhotometricTrain"], photometricHoldout=fold["commonPhotometricTest"],
            excluded=fold["excluded"], variances=fold["kernelVariancesPixel2"],
            adequateForFrozenPhotometry=bool(fold["statistics"]), recipes=metrics))
    return output


def main(root):
    folder = root/PARENT
    archived = (folder/"riscontro.json").read_bytes()
    if sha256(archived).hexdigest() != ARCHIVE_PIN:
        raise ValueError("Previous M20 result differs")
    [original] = [row for row in json.loads(archived)["fields"] if row["field"] == "M20"]
    prior = {tuple(row["referenceIds"]):row for row in original["pairs"]}
    engine = folder/"misura-coppie.py"
    if sha256(engine.read_bytes()).hexdigest() != ENGINE_PIN:
        raise ValueError("Previous remeasurement code differs")
    scope = runpy.run_path(str(engine))
    shape_path = root/"BKL046-MARS-ZTF-kernel-empirico-20261206"/"collauda-flusso.py"

    def replay(ids, left, right, catalogue, geometry, core, aperture, moment, shape):
        if tuple(ids) not in prior:
            return dict(skipped=True)
        old = scope["measure_pair"](ids,left,right,catalogue,geometry,core,aperture,moment,shape)
        if old["state"] != prior[tuple(ids)]["state"] or old["pairedStars"] != prior[tuple(ids)]["pairedStars"]:
            raise ValueError("Old kernel support did not replay")
        stars, apertures, _ = scope["baseline"](left,right,catalogue,geometry,core,aperture)
        derivation = old["empiricalMoments"]
        deltas = [[r["moments"]["radius6Signed"][1]["varianceArcsec2"]-r["moments"]["radius6Signed"][0]["varianceArcsec2"]
            for r in derivation["stars"] if sum(r["sector"])%2==g and "radius6Signed" in r["moments"]] for g in (0,1)]
        if min(map(len,deltas)) < 5:
            raise ValueError("Moment training support changed")
        scales = [float(np.sqrt(np.prod(proj_plane_pixel_scales(v[2]))))*3600 for v in (left,right)]
        requested = [derivation["headerVarianceChangeArcsec2"], *(float(np.median(v)) for v in deltas)]
        max_variance = max(max(0,d)/scales[0]**2 if d >= 0 else -d/scales[1]**2 for d in requested)
        evaluator = extended_experiment(shape_path, scope["PINS"]["collauda-flusso.py"], derivation,
                                        right[-1]["FILENAME"], moment["moments"])
        wide = evaluator(left,right,stars,apertures,core,aperture)
        return dict(referenceIds=ids, originalState=old["state"], matchedStars=old["pairedStars"],
            oldFolds=summaries(old["comparison"]) if "comparison" in old else [],
            maxAppliedVariancePixel2=max_variance, fitsFiveTapDomain=1 <= max_variance < LIMIT,
            newFolds=summaries(wide), wideFootprintExclusions=wide["footprintExclusions"])

    scope["run"].__globals__["measure_pair"] = replay
    with TemporaryDirectory(prefix="m20-wide-") as name:
        target = Path(name)/"result.json"
        scope["run"](root,folder,target)
        [field] = [row for row in json.loads(target.read_bytes())["fields"] if row["field"] == "M20"]
    return dict(schema="BKL046_ZTF_M20_WIDE_KERNEL_DIAGNOSTIC_V1", fields=[field], previousResultSha256=ARCHIVE_PIN,
        guardRadiusPixels=2, kernelVarianceLimitPixel2=LIMIT, usesArchivedNewExposures=True,
        nativeExecutions=0, scientificClosure=False)


if __name__ == "__main__":
    print(json.dumps(main(Path(sys.argv[1])),sort_keys=True,allow_nan=False))
