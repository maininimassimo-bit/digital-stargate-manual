"""Check ZTF aperture transfer after a variance kernel trained in other sectors."""
from collections import Counter
import json
from hashlib import sha256
import math
from pathlib import Path
import runpy
import sys
import tempfile

from astropy.wcs.utils import proj_plane_pixel_scales
import numpy as np
from scipy.ndimage import convolve1d, maximum_filter

PARENT = "BKL046-MARS-ZTF-momenti-stellari-20261206"
MOSHA = "231d408c9a2f47809581bbbde2a7b2d14a9fe50809be6dba49c29d844b1a7f7b"
CODE = "a66aea295ba6d29a8bab5d87b92e64e79ead8acc2637e8c6ea4cfafe817e0cc3"
TREATMENTS = ("unconvolved", "header", "trainingMoments")
CLEAN = np.uint16(0xffff ^ 2050)
yy, xx = np.mgrid[-12:13,-12:13]
ring = (xx**2+yy**2 >= 64) & (xx**2+yy**2 <= 144)


def cut(data, dq, peak, stamp):
    x,y = map(int,peak)
    if not (13 <= x < data.shape[1]-13 and 13 <= y < data.shape[0]-13):
        return None
    image, mask = stamp(data,peak,13), stamp(dq,peak,13)
    finite = np.isfinite(image)
    bad = maximum_filter(~finite | ((mask & CLEAN) != 0), size=3)
    bad_sky = maximum_filter(~finite | (mask != 0), size=3)
    flags = np.where(bad, 1, np.where(bad_sky, 2, 0)).astype(np.uint16)
    return np.where(finite,image,0), flags[1:-1,1:-1]


def filtered(data, variance):
    assert 0 <= variance < 1
    w = np.array([variance/2,1-variance,variance/2])
    return convolve1d(convolve1d(data,w,axis=0),w,axis=1)[1:-1,1:-1]


def experiment(moment_records, moment_fn):
    def compare(ref, control, stars, prior, core, aperture):
        left,ldq,lwcs,lh = ref
        right,rdq,rwcs,rh = control
        truth = moment_records[rh["FILENAME"]]
        old_ids = {row["id"] for row in prior["rows"]}
        assert old_ids == {row["id"] for row in truth["stars"]}
        scales = [float(np.sqrt(np.prod(proj_plane_pixel_scales(w))))*3600 for w in (lwcs,rwcs)]
        nominal = ((rh["SEEING"]*scales[1])**2-(lh["SEEING"]*scales[0])**2)/(8*math.log(2))
        assert abs(nominal-truth["headerVarianceChangeArcsec2"]) < 1e-14
        by_group = np.array([sum(r["sector"])%2 for r in truth["stars"] if "radius6Signed" in r["moments"]])
        delta = np.array([r["moments"]["radius6Signed"][1]["varianceArcsec2"]-r["moments"]["radius6Signed"][0]["varianceArcsec2"]
                          for r in truth["stars"] if "radius6Signed" in r["moments"]])
        stamps, excluded = [], Counter()
        for row in stars:
            if row["gaiaSource"] not in old_ids:
                continue
            p, lc = core["centroid"](left,ldq,row["peak"])
            q, _ = core["centroid"](right,rdq,np.asarray(rwcs.world_to_pixel(lwcs.pixel_to_world(*lc))))
            a = cut(left,ldq,p,core["image_stamp"])
            b = cut(right,rdq,q,core["image_stamp"])
            if a is None or b is None:
                excluded["guard_outside_image"] += 1
                continue
            stamps.append((row["gaiaSource"],sum(row["sector"])%2,a,b))
        folds = []
        for g in (0,1):
            training = delta[by_group == g]
            assert len(training) >= 5
            empirical = float(np.median(training))
            variances = [(max(0,d)/scales[0]**2,max(0,-d)/scales[1]**2) for d in (0,nominal,empirical)]
            assert max(max(v) for v in variances) < 1
            by_role = {"train": [], "test": []}
            failures = Counter()
            for id_,group,(a,ma),(b,mb) in stamps:
                ratios, moments = [], []
                common_sky = ring & (ma == 0) & (mb == 0)
                for va,vb in variances:
                    x,y = filtered(a,va),filtered(b,vb)
                    try:
                        result = aperture["paired_apertures"](x,y,ma,mb)
                    except aperture["PairDomainError"] as exc:
                        failures[str(exc)] += 1
                        break
                    pair = [moment_fn(im,scale,common_sky,6,False) for im,scale in zip((x,y),scales,strict=True)]
                    if None in pair:
                        failures["INVALID_POST_MOMENTS"] += 1
                        break
                    ratios.append({r: p["treatedDn"]/p["referenceDn"] for r,p in result["flux"].items()})
                    moments.append(pair[1]["varianceArcsec2"]-pair[0]["varianceArcsec2"])
                if len(ratios) == len(TREATMENTS):
                    by_role["train" if group==g else "test"].append(dict(id=id_, ratios=ratios, moments=moments))
            assert sum(map(len,by_role.values()))+sum(failures.values()) == len(stamps)
            train,test = by_role["train"],by_role["test"]
            evaluated = len(train)>=5 and len(test)>=5
            comparison = {}
            if evaluated:
                for i, recipe in enumerate(TREATMENTS):
                    norm = {r: float(np.median([s["ratios"][i][r] for s in train])) for r in ("3","7")}
                    phot = {r: core["summarize"]([s["ratios"][i][r]/norm[r]-1 for s in test]) for r in norm}
                    comparison[recipe] = {
                        "trainFluxScale": norm, "flux": phot,
                        "testMomentDifferenceArcsec2": core["summarize"]([s["moments"][i] for s in test]),
                    }
            folds.append({
                "trainingGroup": g, "starsUsedForMomentFit": len(training), "kernelVariancesPixel2": variances,
                "empiricalMomentDeltaArcsec2": empirical, "commonPhotometricTrain": len(train),
                "commonPhotometricTest": len(test), "excluded": dict(sorted(failures.items())),
                "statistics": comparison, "test": test,
            })
        return {
            "epoch": rh["FILENAME"], "headerMomentDeltaArcsec2": nominal,
            "footprintExclusions": dict(excluded), "baselineStars": len(old_ids), "folds": folds,
        }
    return compare


def main(root, output):
    folder = root/PARENT
    script = folder/"misura-momenti.py"
    source = (folder/"riscontro.json").read_bytes()
    assert sha256(script.read_bytes()).hexdigest() == CODE and sha256(source).hexdigest() == MOSHA
    moments = {c["epoch"]:c for field in json.loads(source)["fields"] for c in field["controls"]}
    scope = runpy.run_path(str(script))
    scope["run"].__globals__["compare"] = experiment(moments, scope["moments"])
    with tempfile.TemporaryDirectory(prefix="ztf-empirical-kernel-") as directory:
        report = Path(directory)/"base.json"
        scope["run"](root,report)
        data = json.loads(report.read_bytes())
    out = {
        "schema": "BKL046_ZTF_EMPIRICAL_KERNEL_PHOTOMETRIC_HOLDOUT_V1",
        "momentReportSha256": MOSHA, "momentEngineSha256": CODE, "fitsSources": data["sourcePins"],
        "treatments": TREATMENTS, "sameGuardBothImages": True, "guardRadiusPixels": 1,
        "trainAndTestDisjointDetectorSectors": True, "independentAcquisitionReplications": False,
        "empiricalPsfAbsoluteQualified": False, "nativePixInsightExecution": False, "fields": data["fields"],
    }
    with output.open("x", encoding="utf-8", newline="\n") as f:
        json.dump(out,f,separators=(",",":"),allow_nan=False)
        f.write("\n")


if __name__ == "__main__":
    main(Path(sys.argv[1]),Path(sys.argv[2]))
