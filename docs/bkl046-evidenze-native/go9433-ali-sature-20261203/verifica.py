"""Fit the unsaturated PSF wings on a frozen full-well-saturated ACS cohort."""
from hashlib import sha256
import io
import json
from pathlib import Path
import sys


PINS = {
    "source": "823b4d65f2495b30b55ada5a48bc2f5e86de023abc869ac6be0f6a5d9e5e5783",
    "ledger": "20a3701dde7c3c507bd387912db3b4e718fe17c53100210fd277e454bc9350b3",
    "epsf": "1e3c0ce1d9bc89800f4f249c49d34a1b8852e34fad9f377804eb9b26d4ec978c",
    "model": "6a8d9af2f12d7961686a58c95584faea0132f277eee5592a87412577eca8a892",
}
LABELS = {"j6mf01b0q": "visit01", "j6mf95l3q": "visit95"}


def pinned(path, role):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != PINS[role]:
        raise ValueError(f"Different {role}")
    return raw


def stamp(np, data, dq, pam, xy, chip):
    x, y = np.rint(xy).astype(int)
    if not (6 <= x < data.shape[1]-6 and 6 <= y < data.shape[0]-6):
        raise ValueError("Invalid baseline measurement center")
    dy, dx = np.mgrid[-6:7, -6:7]
    r2 = dx**2 + dy**2
    annulus = (r2 > 9) & (r2 <= 36)
    return {
        "xy": xy.copy(), "chip": chip, "x": x + dx[annulus], "y": y + dy[annulus],
        "data": data[y-6:y+7, x-6:x+7][annulus].astype(float),
        "good": dq[y-6:y+7, x-6:x+7][annulus] == 0,
        "pam": float(pam[y, x]),
    }


def replay(source_path, ledger_path, args):
    raw = pinned(source_path, "source").decode()
    anchor = "            status[i]=compare(p1,p2,a,adq,b,bdq,pams[chip],ae,be)"
    hook = """
            if status[i]["status"] == "SATURATED_CORE":
                STAMPS.setdefault(short, {})[i] = (
                    wing_stamp(np, a, adq, pams[chip], p1, chip),
                    wing_stamp(np, b, bdq, pams[chip], p2, chip),
                )
"""
    if raw.count(anchor) != 1:
        raise ValueError("Previous aperture program differs")
    scope = {"__name__": "pinned_aperture", "__file__": str(source_path),
             "STAMPS": {}, "wing_stamp": stamp, "print": lambda *_: None}
    old = sys.argv
    try:
        sys.argv = [str(x) for x in (source_path, *args)]
        exec(compile(raw.replace(anchor, anchor + "\n" + hook), str(source_path), "exec"), scope)
    finally:
        sys.argv = old
    baseline = json.loads(pinned(ledger_path, "ledger"))
    if json.loads((args[2] / "flux-ledger.json").read_bytes()) != baseline:
        raise ValueError("Previous aperture ledger did not replay")
    return scope["STAMPS"], baseline


def estimate(np, methods, model, item, valid, free):
    x, y = item["x"][valid], item["y"][valid]
    data = item["data"][valid]
    if len(data) < 32 or not np.isfinite(data).all():
        return None
    psf = methods["psf_at"](np, model, item["xy"], item["chip"])
    center = methods["solve"](np, psf, x, y, data, item["xy"]) if free else item["xy"]
    if center is None:
        return None
    weights = methods["sample"](np, psf, x-center[0], y-center[1])
    amp, _ = np.linalg.lstsq(np.column_stack((weights, np.ones(len(weights)))), data, rcond=None)[0]
    if not (np.isfinite(amp) and amp > 0):
        return None
    return float(amp * item["pam"])


def summarize(np, values):
    return {
        "count": len(values),
        "medianSigned": float(np.median(values)),
        "p90Absolute": float(np.quantile(np.abs(values), .9)),
        "within5Percent": sum(abs(x) <= .05 for x in values),
        "within10Percent": sum(abs(x) <= .10 for x in values),
    } if values else None


def main(source, ledger, epsf, model_file, fixture, matches, scratch, packages, pams, output):
    stamps, baseline = replay(source, ledger, (fixture, matches, scratch, packages, pams))
    import numpy as np
    from astropy.io import fits
    methods = {"__name__": "pinned_epsf", "__file__": str(epsf)}
    exec(compile(pinned(epsf, "epsf"), str(epsf), "exec"), methods)
    model = fits.getdata(io.BytesIO(pinned(model_file, "model"))).astype(float)
    if model.shape != (90, 101, 101) or not np.isfinite(model).all():
        raise ValueError("ePSF geometry")
    cohort = [r for r in baseline["sources"]
              if r["visit01"]["status"] == r["visit95"]["status"] == "SATURATED_CORE"]
    if len(cohort) != 64:
        raise ValueError("Predeclared cohort differs")
    reports = {}
    for root, visit in LABELS.items():
        reports[visit] = {}
        for variant in ("fixed", "free"):
            result = []
            support = []
            for record in cohort:
                short, long = stamps[root][record["sourceOrdinal"]]
                valid = short["good"] & long["good"]
                support.append(int(valid.sum()))
                a = estimate(np, methods, model, short, valid, variant == "free")
                b = estimate(np, methods, model, long, valid, variant == "free")
                if a is not None and b is not None:
                    result.append((b/a/34-1, record[visit]["ratioNormalized"]-1))
            reports[visit][variant] = {
                "wingFit": summarize(np, [w for w, _ in result]),
                "sameSourcesChargeAperture": summarize(np, [a for _, a in result]),
                "wingMinusChargeAperture": summarize(np, [w-a for w, a in result]),
                "refusals": len(cohort) - len(result),
                "minimumSharedWingPixels": min(support),
            }
    receipt = {
        "schema": "BKL046_GO9433_SATURATED_CORE_WING_PHOTOMETRY_V1",
        "pins": PINS,
        "sharedCohort": len(cohort),
        "apertureLedgerReproduced": True,
        "variants": {"fixed": "WCS and translation centers fixed", "free": "Pinned ePSF position search"},
        "wingRule": "3 < radius <= 6 px, DQ zero in both exposures at each relative offset, minimum 32 pixels",
        "pamRule": "Center PAM value multiplied into each fitted amplitude",
        "visits": reports,
        "absoluteFluxVerified": False,
        "nativeExecutions": 0,
        "scientificClosures": 0,
    }
    with output.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(receipt, stream, sort_keys=True, indent=2, allow_nan=False)
        stream.write("\n")


if __name__ == "__main__":
    main(*(Path(item) for item in sys.argv[1:]))
