"""Compare masked ePSF amplitudes with short exposures and clean-core controls."""
from hashlib import sha256
import io
import json
from pathlib import Path
import sys


PINS = (
    "686b0660a1dd78b5a2f35c56e232ee14d748c34be6f0026bd2a325f4aaa24b66",
    "0228dc00e6b0d1fe80a6fa9dd34b9ac32ad4098e7891020a49f2f6496e50df7a",
    "1e3c0ce1d9bc89800f4f249c49d34a1b8852e34fad9f377804eb9b26d4ec978c",
    "6a8d9af2f12d7961686a58c95584faea0132f277eee5592a87412577eca8a892",
)


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def pinned(path, digest):
    raw = path.read_bytes()
    require(sha256(raw).hexdigest() == digest, f"Changed bytes {path.name}")
    return raw


def capture(np, sci, dq, xy, chip):
    x, y = np.rint(xy).astype(int)
    if not (4 <= x < sci.shape[1]-4 and 4 <= y < sci.shape[0]-4):
        return None
    dy, dx = np.mgrid[-3:4, -3:4]
    core = dx**2 + dy**2 <= 9
    return {
        "xy": xy.copy(), "chip": int(chip), "offset": xy - [x, y],
        "x": x + dx[core], "y": y + dy[core],
        "signal": sci[y-3:y+4, x-3:x+4][core].astype(float),
        "dq": dq[y-3:y+4, x-3:x+4][core].astype(np.uint16),
    }


def replay(source_path, expected_path, inputs):
    source = pinned(source_path, PINS[0]).decode()
    expected = json.loads(pinned(expected_path, PINS[1]))
    short_anchor = "            cohort.extend((extension, sky)"
    long_anchor = '                    outcomes[int(index)] = status or "MEASURED"'
    state_anchor = "            states.append(by_index)"
    amendments = {
        short_anchor: """            for point in seed[parity]:
                SHORT.append(capture(np, sci.data, dq, point, sci.header["CCDCHIP"]))
""" + short_anchor,
        long_anchor: long_anchor + """
                    if not states:
                        LONG[int(index), extension] = capture(np, sci.data, dq, xy, sci.header["CCDCHIP"])""",
        state_anchor: "            STATES.append(by_index)\n" + state_anchor,
    }
    for before, after in amendments.items():
        require(source.count(before) == 1, "Cohort instrumentation mismatch")
        source = source.replace(before, after)
    scope = {"__name__": "pinned_cohort", "__file__": str(source_path), "capture": capture,
             "SHORT": [], "LONG": {}, "STATES": []}
    exec(compile(source, str(source_path), "exec"), scope)
    require(json.loads(json.dumps(scope["run"](*inputs), allow_nan=False)) == expected, "Cohort replay differs")
    require(len(scope["SHORT"]) == expected["candidateCount"], "Short frame coverage differs")
    return scope


def fit(np, template, methods, stamp, valid):
    if stamp is None or valid.sum() < 22 or np.any(stamp["dq"] & (256 | 2048)):
        return None
    x, y = stamp["x"][valid], stamp["y"][valid]
    y_signal = stamp["signal"][valid]
    if not np.isfinite(y_signal).all():
        return None
    profile = methods["psf_at"](np, template, stamp["xy"], stamp["chip"])
    center = methods["solve"](np, profile, x, y, y_signal, stamp["xy"])
    if center is None:
        return None
    basis = methods["sample"](np, profile, x-center[0], y-center[1])
    amp, _ = np.linalg.lstsq(np.column_stack((basis, np.ones(len(basis)))), y_signal, rcond=None)[0]
    if not (np.isfinite(amp) and amp > 0):
        return None
    return float(amp)


def metrics(np, values):
    if not values:
        return None
    return {
        "count": len(values),
        "medianSigned": float(np.median(values)),
        "p90Absolute": float(np.quantile(np.abs(values), .9)),
        "within5Percent": sum(abs(x) <= .05 for x in values),
        "within10Percent": sum(abs(x) <= .10 for x in values),
    }


def main(source, expected, helper, model, *args):
    *inputs, output = args
    scope = replay(source, expected, inputs)
    import numpy as np
    from astropy.io import fits
    helper_code = pinned(helper, PINS[2])
    methods = {"__name__": "pinned_epsf", "__file__": str(helper)}
    exec(compile(helper_code, str(helper), "exec"), methods)
    template = fits.getdata(io.BytesIO(pinned(model, PINS[3]))).astype(float)
    require(template.shape == (90, 101, 101) and np.isfinite(template).all(), "ePSF cube")
    files = scope["FILES"]
    for name in tuple(files)[:2]:
        with fits.open(inputs[-2] / name, mode="readonly", memmap=True) as hdus:
            require(all(hdus["SCI", ext].header["BUNIT"].strip().upper() == "ELECTRONS" for ext in (1, 2)), "SCI unit")
    states = scope["STATES"]
    natural, controls = [], []
    for (index, _), stamp in sorted(scope["LONG"].items()):
        if stamp is None or states[1][index] != "MEASURED" or states[2][index] != "MEASURED":
            continue
        flags = stamp["dq"]
        if states[0][index] == "QUALITY" and np.bitwise_or.reduce(flags) == 4096:
            natural.append((index, stamp))
        if states[0][index] == "MEASURED":
            require(not flags.any(), "Control mask differs")
            controls.append((index, stamp))
    require(len(natural) == 33 and len(controls) == 312, "Unexpected comparison cohorts")
    require({stamp["chip"] for _, stamp in natural} == {1, 2}, "Missing mask controls for chip")
    require(all(scope["SHORT"][index] is not None for index, _ in natural + controls), "Missing short stamps")

    natural_ratios, control_full, control_masked, removal_effect = [], [], [], []
    for index, stamp in natural:
        short = scope["SHORT"][index]
        a = fit(np, template, methods, short, short["dq"] == 0)
        b = fit(np, template, methods, stamp, stamp["dq"] == 0)
        if a is not None and b is not None:
            natural_ratios.append(b / a / 18 - 1)

    for index, stamp in controls:
        short = scope["SHORT"][index]
        mask_stamp = min(
            (other for _, other in natural if other["chip"] == stamp["chip"]),
            key=lambda other: float(np.sum((other["offset"] - stamp["offset"])**2)),
        )
        a = fit(np, template, methods, short, short["dq"] == 0)
        full = fit(np, template, methods, stamp, stamp["dq"] == 0)
        masked = fit(np, template, methods, stamp, mask_stamp["dq"] == 0)
        if all(value is not None for value in (a, full, masked)):
            control_full.append(full / a / 18 - 1)
            control_masked.append(masked / a / 18 - 1)
            removal_effect.append(masked / full - 1)
    result = {
        "schema": "BKL046_NGC6341_MASKED_EPSF_FLUX_V1",
        "sourcePins": list(PINS),
        "naturalCandidates": len(natural),
        "naturalAccepted": len(natural_ratios),
        "naturalRate90Over5MinusOne": metrics(np, natural_ratios),
        "controls": len(controls),
        "matchedControlFits": len(control_full),
        "cleanControlRate90Over5MinusOne": metrics(np, control_full),
        "maskedControlRate90Over5MinusOne": metrics(np, control_masked),
        "maskOnlyControlEffect": metrics(np, removal_effect),
        "absoluteFluxVerified": False,
        "fitsModified": False,
        "nativeExecutions": 0,
        "scientificClosures": 0,
    }
    with output.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(result, stream, sort_keys=True, indent=2, allow_nan=False)
        stream.write("\n")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
