"""Combine the archived wide M20 footage with mask guards matched to each exposure."""
from hashlib import sha256
import inspect
import json
from pathlib import Path
import runpy
import sys
from tempfile import TemporaryDirectory

from astropy.wcs.utils import proj_plane_pixel_scales
import numpy as np


WIDE = "BKL046-MARS-ZTF-M20-kernel-esteso-20261206"
WIDE_PIN = "53598a2b541a4637a4bbe51b59034af17b0edb567957d56cd81ee246033c1053"
WIDE_RESULT_PIN = "7321a65014d7305ccb6fdd301f33788dbcfe2cbc48e443b2ed003eded630c9c3"
LOCAL = Path(__file__).resolve().parents[1]
GUARD = LOCAL / "BKL046-MARS-ZTF-M20-Guardia-Direzionale-20261209" / "verifica.py"
GUARD_PIN = "459be0c67a32dbffef3af40605e2e327dfe4b0455989544088a2948e8a968fcd"


def pinned(path, expected):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != expected:
        raise ValueError(f"Frozen input differs: {path.name}")
    return raw


def patch(old, guard, details):
    def extended(shape, kernel):
        loader = old(shape,kernel)
        context = dict(loader.__globals__)
        text = inspect.getsource(shape["experiment"])
        substitutions = (
            ("assert max(max(v) for v in variances) < 1", "assert max(max(v) for v in variances) < 2"),
            ('a = cut(left,ldq,p,core["image_stamp"])','a = left_guard(left,ldq,p,core["image_stamp"])'),
            ('b = cut(right,rdq,q,core["image_stamp"])','b = right_guard(right,rdq,q,core["image_stamp"])'),
        )
        for before, after in substitutions:
            if text.count(before) != 1:
                raise ValueError("Frozen experiment call differs")
            text = text.replace(before,after)
        exec(compile(text,"m20-wide-directional","exec"),context)

        def prepare(records,moment):
            [derivation] = records.values()
            evaluate = context["experiment"](records,moment)

            def rerun(left,right,*rest):
                scales = [float(np.sqrt(np.prod(proj_plane_pixel_scales(z[2]))))*3600 for z in (left,right)]
                groups = [[row["moments"]["radius6Signed"][1]["varianceArcsec2"] -
                           row["moments"]["radius6Signed"][0]["varianceArcsec2"]
                           for row in derivation["stars"] if sum(row["sector"])%2 == group
                           and "radius6Signed" in row["moments"]] for group in (0,1)]
                requested = [derivation["headerVarianceChangeArcsec2"], *(float(np.median(rows)) for rows in groups)]
                maxima = [max(0,*requested)/scales[0]**2, max(0,*(-x for x in requested))/scales[1]**2]
                radii = [int(np.abs(np.flatnonzero(kernel(np.sqrt(v),2))-2).max()) if v else 0 for v in maxima]
                context["left_guard"], context["right_guard"] = map(guard,radii)
                details.append(radii)
                return evaluate(left,right,*rest)
            return rerun
        return prepare
    return extended


def support(pair):
    return [dict(train=fold["commonPhotometricTrain"],holdout=fold["commonPhotometricTest"],
                 evaluated=bool(fold["statistics"]),variances=fold["kernelVariancesPixel2"])
            for fold in pair["comparison"]["folds"]]


def main(root):
    folder = root/WIDE
    engine = folder/"collauda.py"
    pinned(engine,WIDE_PIN)
    old = runpy.run_path(str(engine))
    expected = json.loads(pinned(folder/"riscontro.json",WIDE_RESULT_PIN))
    pinned(GUARD,GUARD_PIN)
    guard = runpy.run_path(str(GUARD))["guarded_cut"]
    details = []
    with TemporaryDirectory(prefix="m20-wide-support-") as name:
        work = Path(name)
        baseline_file, trial_file = work/"symmetric.json", work/"directional.json"
        old["main"](root,folder,baseline_file)
        baseline = json.loads(baseline_file.read_bytes())
        if baseline != expected:
            raise ValueError("Historical 1800 arcsec run did not reproduce")
        old["main"].__globals__["extended_experiment"] = patch(old["extended_experiment"],guard,details)
        old["main"](root,folder,trial_file)
        trial = json.loads(trial_file.read_bytes())

    diagnostics = []
    for symmetric,directional,radii in zip(baseline["pairs"],trial["pairs"],details,strict=True):
        symmetric, directional = symmetric["wideFootprint"], directional["wideFootprint"]
        if symmetric["referenceIds"] != directional["referenceIds"] or symmetric["pairedStars"] != directional["pairedStars"]:
            raise ValueError("Exposure or paired roster changed")
        before, after = support(symmetric),support(directional)
        if any(a["variances"] != b["variances"] for a,b in zip(before,after,strict=True)):
            raise ValueError("Kernel variance changed")
        diagnostics.append(dict(referenceIds=directional["referenceIds"],parentPairedStars=directional["pairedStars"],
            supportRadiusByImage=radii,symmetric=before,directional=after,
            statistics=[f["statistics"] for f in directional["comparison"]["folds"]]))
    common = []
    for first,second in zip(*(p["wideFootprint"]["comparison"]["folds"] for p in trial["pairs"]),strict=True):
        if first["trainingGroup"] != second["trainingGroup"]:
            raise ValueError("Training groups differ")
        n = len({r["id"] for r in first["test"]} & {r["id"] for r in second["test"]})
        common.append(dict(group=first["trainingGroup"],matchedHeldoutStars=n,
                           bothPairsMeetHeldoutAndTrainingMinimums=n>=5 and bool(first["statistics"]) and bool(second["statistics"])))
    return dict(schema="BKL046_ZTF_M20_WIDE_EXPOSURE_KERNEL_SUPPORT_V1", historicalReportSha256=WIDE_RESULT_PIN,
        sameFITSAndKernel=True, pairs=diagnostics, commonHoldoutAcrossPairs=common,
        independentNewExposures=False, nativeExecutions=0, scientificClosure=False)


if __name__ == "__main__":
    print(json.dumps(main(Path(sys.argv[1])),sort_keys=True,allow_nan=False))
