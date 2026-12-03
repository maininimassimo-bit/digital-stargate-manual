"""Screen two short reference exposures for NGC 6341 cores flagged ADC."""
from hashlib import file_digest, sha256
import io
import json
from pathlib import Path
import sys


MASK_SHA = "3c1b105a0fd9c7ac0b11b1a69e3fdf4cddfcc4d75c4638c8e40b3cc1eb16a94c"
BRIEF_NAME = "j8f866kdq_flc.fits"
BRIEF_SHA = "63f72aebcbfbbda4aff3f19542478354f6ffc6cf6449701f54cb9e5dd4e620b7"


def load_mask(path):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != MASK_SHA:
        raise ValueError("Pinned masked-PSF program changed")
    old = '        short_anchor: """            for point in seed[parity]:'
    new = '''        short_anchor: """            ANCHOR_SKY.extend(wcs.all_pix2world(seed[~parity], 0))
            TARGET_SKY.extend(wcs.all_pix2world(seed[parity], 0))
            FRAMES.append(wcs_to_celestial_frame(wcs))
            for point in seed[parity]:'''
    scope_old = '             "SHORT": [], "LONG": {}, "STATES": []}'
    scope_new = '             "SHORT": [], "LONG": {}, "STATES": [], "ANCHOR_SKY": [], "TARGET_SKY": [], "FRAMES": []}'
    program = raw.decode()
    for before, after in ((old, new), (scope_old, scope_new)):
        if program.count(before) != 1:
            raise ValueError("Pinned cohort instrumentation changed")
        program = program.replace(before, after)
    scope = {"__name__": "pinned_mask_program", "__file__": str(path)}
    exec(compile(program, str(path), "exec"), scope)
    return scope


def main(mask, source, expected, epsf, model_file, *args):
    *inputs, output = args
    _, pilot, detector, centroid_file, old, _ = inputs
    shared = load_mask(mask)
    scope = shared["replay"](source, expected, inputs)
    import numpy as np
    from astropy.io import fits
    from astropy.wcs import NoConvergence, WCS
    from astropy.wcs.utils import wcs_to_celestial_frame

    detector_methods = scope["module"](pilot, scope["PILOT_SHA"])["load_methods"](detector)
    centroid = scope["module"](centroid_file, scope["HELPER_SHA"])["centroid"]
    epsf_methods = {"__name__": "pinned_epsf", "__file__": str(epsf)}
    exec(compile(shared["pinned"](epsf, shared["PINS"][2]), str(epsf), "exec"), epsf_methods)
    model_raw = shared["pinned"](model_file, shared["PINS"][3])
    model = fits.getdata(io.BytesIO(model_raw)).astype(float)
    if model.shape != (90, 101, 101) or not np.isfinite(model).all():
        raise ValueError("ePSF geometry")

    states = scope["STATES"]
    adc = {}
    for (index, _), stamp in scope["LONG"].items():
        if states[0][index] == "QUALITY" and stamp is not None:
            flags = int(np.bitwise_or.reduce(stamp["dq"]))
            if flags & 2048:
                adc[index] = flags
    if len(adc) != 319 or len(scope["TARGET_SKY"]) != len(scope["SHORT"]):
        raise ValueError("Unexpected baseline ADC cohort")
    ids = sorted(adc)
    sky = np.asarray(scope["TARGET_SKY"])[ids]
    anchors = np.asarray(scope["ANCHOR_SKY"])
    short_file = old / BRIEF_NAME
    with short_file.open("rb") as stream:
        if file_digest(stream, "sha256").hexdigest() != BRIEF_SHA:
            raise ValueError("Subsecond exposure changed")
    matches = {index: [] for index in ids}
    fit_details = []

    def project(wcs, worlds):
        try:
            return wcs.all_world2pix(worlds, 0, tolerance=1e-6, maxiter=50)
        except NoConvergence as exc:
            best = exc.best_solution.copy()
            for indices in (exc.divergent, exc.slow_conv):
                if indices is not None:
                    best[indices] = np.nan
            return best

    with fits.open(short_file, mode="readonly", memmap=True) as image:
        hdr = image[0].header
        if (hdr["PROPOSID"], hdr["EXPTIME"], hdr["FILTER1"]) != (9453, .5079, "F606W"):
            raise ValueError("Subsecond metadata")
        for extension in (1, 2):
            sci = image["SCI", extension]
            dq = image["DQ", extension].data
            if sci.header["BUNIT"].strip().upper() != "ELECTRONS":
                raise ValueError("Unknown science unit")
            wcs = WCS(sci.header, image, key="A")
            if not all(frame.is_equivalent_frame(wcs_to_celestial_frame(wcs)) for frame in scope["FRAMES"]):
                raise ValueError("Sky frames differ")
            height, width = sci.data.shape
            def inside(coords):
                x, y = coords.T
                return np.isfinite(coords).all(axis=1) & (x >= 16) & (y >= 16) & (x < width-16) & (y < height-16)
            predicted = project(wcs, anchors)
            training = predicted[inside(predicted)]
            detections = detector_methods["training_detections"](np, sci.data, dq, even_only=False, limit=64)
            offset, _ = detector_methods["translation"](np, detections, training)
            detector_methods["ANCHORS"].clear()
            _, fit = detector_methods["affine"](np, detections, training, offset)
            used = detections[detector_methods["ANCHORS"]]
            fit_details.append({"extension": extension, "fit": fit})
            coords = project(wcs, sky)
            coords += np.column_stack((np.ones(len(sky)), (coords-2048)/2048)) @ np.asarray(fit["coefficients"])
            for i in np.flatnonzero(inside(coords)):
                point = coords[i]
                if np.any(np.sum((used-point)**2, axis=1) <= 4):
                    matches[ids[i]].append(("near_anchor", None))
                    continue
                _, refusal = centroid(np, sci.data, dq, point)
                stamp = shared["capture"](np, sci.data, dq, point, sci.header["CCDCHIP"])
                matches[ids[i]].append((refusal or "measured", stamp))

    def report(indices):
        rejected = {}
        ratios = []
        def decline(reason):
            rejected[reason] = rejected.get(reason, 0) + 1
        for index in indices:
            candidate = matches[index]
            if len(candidate) != 1:
                decline("footprint_absent_or_ambiguous")
                continue
            status, brief = candidate[0]
            if status != "measured":
                decline("subsecond_" + status)
                continue
            short = scope["SHORT"][index]
            if short is None or brief is None or short["dq"].any() or brief["dq"].any():
                decline("nonzero_DQ_or_missing_short_core")
                continue
            five_amp = shared["fit"](np, model, epsf_methods, short, short["dq"] == 0)
            brief_amp = shared["fit"](np, model, epsf_methods, brief, brief["dq"] == 0)
            if five_amp is None or brief_amp is None:
                decline("short_fit_refused")
                continue
            ratios.append((brief_amp / .5079) / (five_amp / 5.0) - 1)
        if len(ratios) + sum(rejected.values()) != len(indices):
            raise ValueError("Candidate accounting")
        return {"candidates": len(indices), "refusals": rejected,
                "briefOverFiveSecondsRateMinusOne": shared["metrics"](np, ratios)}

    result = {
        "schema": "BKL046_NGC6341_ADC_TWO_SHORT_REFERENCE_SCREEN_V1",
        "shortExposureSeconds": [5.0, .5079],
        "sourcePins": [MASK_SHA, BRIEF_SHA, *shared["PINS"]],
        "registration": fit_details,
        "no4096InLongCore": report([i for i in ids if not adc[i] & 4096]),
        "also4096InLongCore": report([i for i in ids if adc[i] & 4096]),
        "longADCFluxRecoveryTested": False,
        "absoluteFluxVerified": False,
        "nativeExecutions": 0,
        "scientificClosures": 0,
    }
    with output.open("x", encoding="utf-8", newline="\n") as out:
        json.dump(result, out, sort_keys=True, indent=2, allow_nan=False)
        out.write("\n")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
