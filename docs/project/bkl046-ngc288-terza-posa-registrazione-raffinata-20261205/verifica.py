"""Rematch Gaia anchors after a training-only distortion correction for the third short frame."""
from hashlib import file_digest
import json
from pathlib import Path
import runpy
import sys
import warnings

REGISTER_SHA = "034f45197aca7daf90d5848633cdf501d9dd957b94feb2c834c0e5d0a62fed0e"
IMAGE_SHA = "81127d413d2d7a31a71eb85fe3857734f8b28a73cebd188304707b1b31c4bfa0"


def check(path, expected):
    with path.open("rb") as stream:
        if file_digest(stream, "sha256").hexdigest() != expected:
            raise ValueError(f"Fingerprint differs: {path.name}")


def main():
    directory, output = map(Path, sys.argv[1:])
    register = directory / "registra.py"
    check(register, REGISTER_SHA)
    tool = runpy.run_path(str(register))
    old, np, fits, WCS, Time = (tool[key] for key in ("old", "np", "fits", "WCS", "Time"))
    warnings.filterwarnings("ignore", category=old["FITSFixedWarning"])
    image = directory / "j9l929dwq_flc.fits"
    check(image, IMAGE_SHA)
    cfg = json.loads(old["verified"]("astrometria.json"))
    targets = {row["gaiaDR3"] for row in json.loads(old["verified"]("posizioni.json"))}
    scope = {name: old[name] for name in ("ET", "votable", "np", "math", "io")}
    astro = old["functions"]("astrometria.py", {"gaia_sky", "design", "centroid", "fit_anchors"}, scope)

    def coordinates(centre, s, e, q, rows, radius):
        local = dict(cfg, maximumAnchorSearchPx=radius)
        measured = {}
        for index in rows:
            point = astro["centroid"](s, e, q, centre[index], local)
            if point is not None:
                measured[int(index)] = point
        return measured

    def residuals(fitted, measured, indexes):
        return [float(np.linalg.norm(measured[i]-fitted[i])) for i in indexes]

    def metrics(values):
        return {"count": len(values), "p90Px": float(np.quantile(values, .9)),
                "medianPx": float(np.median(values)),
                "overFrozenLimit": sum(value > cfg["maximumHoldoutP90Px"] for value in values)} if values else {"count": 0}

    def chip_measure(s, e, original_q, pos, ids, g, ruwe):
        q = tool["AstrometricQuality"](original_q)
        x, y = pos.T
        finite = np.isfinite(pos).all(axis=1)
        lo, hi = cfg["anchorGmag"]
        isolated = np.zeros(len(pos), dtype=bool)
        inside = finite & (x >= 8) & (x < s.shape[1]-8) & (y >= 8) & (y < s.shape[0]-8)
        allowed = inside & (g >= lo) & (g <= hi) & (ruwe <= cfg["maximumRuWe"])
        allowed &= np.array([str(key) not in targets for key in ids])
        parity = np.array([(int(key)//4096)%2 == 0 for key in ids])
        shift, coarse = tool["coarse_shift"](pos[allowed & parity], tool["peak_map"](s,q), s.shape)
        if coarse["boundary"] or coarse["votes"] < 16 or coarse["votes"]-coarse["secondVotes"] < 5:
            raise ValueError("Coarse shift unresolved")
        ref = pos + shift
        for i in np.flatnonzero(allowed):
            close = np.sum((ref[finite]-ref[i])**2, axis=1)
            isolated[i] = np.count_nonzero(close < cfg["minimumNeighborSeparationPx"]**2) == 1
        rows = np.flatnonzero(allowed & isolated)
        first = coordinates(ref, s,e,q, rows, cfg["maximumAnchorSearchPx"])
        _, previous = tool["register"](s,e,q,pos,ids,g,ruwe,targets,astro,cfg)
        degree = previous["degree"]
        original_model = ref + tool["correction_model"](ref,degree) @ np.asarray(previous["coefficients"])
        original_train = {i for i in first if parity[i]}
        original_test = {i for i in first if not parity[i]}
        initial = metrics(residuals(original_model, first, sorted(original_test)))
        if abs(initial["p90Px"] - previous["holdoutP90Px"]) > 1e-10 or len(original_test) != previous["holdout"]:
            raise ValueError(f"Historical cohort differs: {initial}, expected {previous['holdoutP90Px']}, {previous['holdout']}")
        second = coordinates(original_model, s,e,q, rows, 2)
        fit_ids = sorted(i for i in second if i in original_train)
        if len(fit_ids) < cfg["minTraining"]:
            raise ValueError("Too few stable training anchors")
        coeff, _, fit_n = tool["estimate_adjustment"](ref[fit_ids], np.asarray([second[i] for i in fit_ids]),
                                                      np.ones(len(fit_ids), dtype=bool), degree, cfg["minTraining"])
        fitted = ref + tool["correction_model"](ref,degree) @ coeff
        # Held-out stars do not influence either transform, and unmatched trials are retained.
        final = coordinates(fitted, s,e,q, rows, 2)
        same = sorted(original_test.intersection(final))
        new_holdout = sorted(i for i in final if not parity[i])
        support = len(same)/len(original_test)
        return {"chip": s.header["CCDCHIP"], "coarse": coarse, "degree": degree,
                "trainingStable": len(fit_ids), "trainingRetained": fit_n,
                "baselineAll": initial, "baselineOnPaired": metrics(residuals(original_model, first, same)),
                "refinedOnPaired": metrics(residuals(fitted, final, same)),
                "refinedAllMeasured": metrics(residuals(fitted, final, new_holdout)),
                "oldHoldoutNoLongerMatched": len(original_test-set(final)), "oldHoldoutRetention": support,
                "newHoldoutMatches": len(set(new_holdout)-original_test)}

    with fits.open(image, memmap=False) as dat:
        if dat[0].header["ROOTNAME"] != "j9l929dwq" or dat[0].header["EXPTIME"] != 10:
            raise ValueError("Exposure differs")
        epoch = float(Time(dat[0].header["EXPSTART"],format="mjd",scale="utc").tcb.jyear)
        ra,dec,ids,g,ruwe = astro["gaia_sky"](old["verified"]("gaia.xml"),epoch,cfg)
        results = []
        for sci in (h for h in dat if h.name == "SCI"):
            wcs = WCS(sci.header, dat).celestial
            projected = np.asarray(wcs.all_world2pix(ra,dec,0,quiet=True)).T
            results.append(chip_measure(sci,dat["ERR",sci.ver],dat["DQ",sci.ver],projected,ids,g,ruwe))
    check(image, IMAGE_SHA)
    result = {"schema": "BKL046_NGC288_THIRD_SHORT_FRAME_ASTROMETRIC_REMATCH_V1", "sourceSha256": IMAGE_SHA,
              "predecessorSha256": REGISTER_SHA, "frozenHoldoutP90Px": cfg["maximumHoldoutP90Px"],
              "targetsExcluded": len(targets), "chips": results, "historicalHoldoutReused": True,
              "photometryMeasured": False, "scientificClosure": False}
    with output.open("x", encoding="utf-8", newline="\n") as out:
        json.dump(result,out,indent=2,sort_keys=True,allow_nan=False)
        out.write("\n")


if __name__ == "__main__":
    main()
