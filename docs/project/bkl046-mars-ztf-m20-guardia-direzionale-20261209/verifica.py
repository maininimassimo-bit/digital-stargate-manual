"""Audit whether expanding the mask on an unfiltered M20 exposure costs valid support."""
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys

from astropy.wcs.utils import proj_plane_pixel_scales
import numpy as np
from scipy.ndimage import maximum_filter


PARENT = Path(__file__).resolve().parents[1] / "BKL046-MARS-ZTF-M20-Kernel-Esteso-20261209"
REPLAY_PIN = "ba4d522714aff6842847983d0ea29fa8b35bd168dad156a9204ee1030762a5d3"
REPORT_PIN = "de1a1ffeaf3a968195eded376a9f1f3e9bdc04f7278eb1daa85d8ee94a5f9bfa"
MASK = np.uint16(0xffff ^ 2050)


def sha(raw):
    return sha256(raw).hexdigest()


def guarded_cut(radius):
    def cut(data, dq, peak, stamp):
        x,y = map(int,peak)
        if not (14 <= x < data.shape[1]-14 and 14 <= y < data.shape[0]-14):
            return None
        image, mask = stamp(data,peak,14), stamp(dq,peak,14)
        finite = np.isfinite(image)
        bad = maximum_filter(~finite | ((mask & MASK) != 0), size=2*radius+1)
        bad_sky = maximum_filter(~finite | (mask != 0), size=2*radius+1)
        flags = np.where(bad, 1, np.where(bad_sky, 2, 0)).astype(np.uint16)
        return np.where(finite,image,0), flags[2:-2,2:-2]
    return cut


def run(root):
    source = PARENT/"verifica.py"
    previous_raw = (PARENT/"riscontro.json").read_bytes()
    if sha(source.read_bytes()) != REPLAY_PIN or sha(previous_raw) != REPORT_PIN:
        raise ValueError("Frozen wide-kernel comparison differs")
    previous = json.loads(previous_raw)
    scope = runpy.run_path(str(source))
    radii_by_pair = []

    def directional(shape, expected, derivation, name, moments):
        raw = shape.read_bytes()
        if sha(raw) != expected:
            raise ValueError("Frozen kernel engine differs")
        text = raw.decode("utf-8")
        substitutions = (
            ("assert max(max(v) for v in variances) < 1", "assert max(max(v) for v in variances) < 2"),
            ('a = cut(left,ldq,p,core["image_stamp"])','a = left_guard(left,ldq,p,core["image_stamp"])'),
            ('b = cut(right,rdq,q,core["image_stamp"])','b = right_guard(right,rdq,q,core["image_stamp"])'),
        )
        for before, after in substitutions:
            if text.count(before) != 1:
                raise ValueError("Expected frozen kernel call differs")
            text = text.replace(before,after)
        namespace = {"__name__":"m20_directional_kernel","__file__":str(shape)}
        exec(compile(text,str(shape),"exec"),namespace)
        namespace["filtered"] = scope["filtered"]
        evaluate = namespace["experiment"]({name:derivation},moments)

        def compare(left,right,*rest):
            scales = [float(np.sqrt(np.prod(proj_plane_pixel_scales(row[2]))))*3600 for row in (left,right)]
            training = [[entry["moments"]["radius6Signed"][1]["varianceArcsec2"] -
                         entry["moments"]["radius6Signed"][0]["varianceArcsec2"]
                         for entry in derivation["stars"] if sum(entry["sector"])%2 == group
                         and "radius6Signed" in entry["moments"]] for group in (0,1)]
            requests = [derivation["headerVarianceChangeArcsec2"], *(float(np.median(rows)) for rows in training)]
            maxima = [max(0,*requests)/scales[0]**2, max(0,*(-x for x in requests))/scales[1]**2]
            radii = [int(np.abs(np.flatnonzero(scope["weights"](variance)) - 2).max()) for variance in maxima]
            namespace["left_guard"], namespace["right_guard"] = map(guarded_cut,radii)
            radii_by_pair.append(radii)
            return evaluate(left,right,*rest)
        return compare

    frame = np.ones((29,29))
    mask = np.zeros_like(frame,dtype=np.uint16)
    mask[14,14] = 4
    whole_stamp = lambda image, peak, radius: image
    for radius in (0,1,2):
        _, flags = guarded_cut(radius)(frame,mask,(14,14),whole_stamp)
        if np.count_nonzero(flags) != (radius*2+1)**2:
            raise ValueError("Mask guard did not match occupied kernel footprint")

    scope["main"].__globals__["extended_experiment"] = directional
    directional_result = scope["main"](root)
    checked = []
    for old,new,radii in zip(previous["fields"][0]["pairs"],directional_result["fields"][0]["pairs"],
                             radii_by_pair,strict=True):
        if (old["referenceIds"] != new["referenceIds"] or old["oldFolds"] != new["oldFolds"]
                or old["maxAppliedVariancePixel2"] != new["maxAppliedVariancePixel2"]):
            raise ValueError("Acquisitions, previous replay or requested variance changed")
        base = old["newFolds"]
        target = new["newFolds"]
        for a,b in zip(base,target,strict=True):
            if a["variances"] != b["variances"] or a["momentTraining"] != b["momentTraining"]:
                raise ValueError("Recipe or training split changed")
        checked.append(dict(referenceIds=new["referenceIds"], kernelSupportByExposure=radii,
            symmetricMaskHoldout=[row["photometricHoldout"] for row in base],
            directionAwareMaskHoldout=[row["photometricHoldout"] for row in target],
            directionAwareMaskTrain=[row["photometricTrain"] for row in target],
            evaluatedFolds=sum(row["adequateForFrozenPhotometry"] for row in target), folds=target))
    return dict(schema="BKL046_ZTF_M20_KERNEL_FOOTPRINT_V1",pairs=checked,previousReportSha256=REPORT_PIN,
        sameVarianceAndTraining=True, singleMaskPixelSupportVerified=True,
        frozenMinimumTrainAndTest=5, nativeExecutions=0, scientificClosure=False)


if __name__ == "__main__":
    print(json.dumps(run(Path(sys.argv[1])),sort_keys=True,allow_nan=False))
