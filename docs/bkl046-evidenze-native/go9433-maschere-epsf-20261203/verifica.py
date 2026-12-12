"""Apply the NGC 6341 masked ePSF estimators on independent ACS GO-9433 images."""
from hashlib import sha256
import io
import json
from pathlib import Path
import sys


REGISTRATION = "da30ed4c4930c51b59d632a416ce2d73f9677c2405f990cfc69e27fc84a45050"
LEDGER = "e41bec31da3977f91d0225836945fa2746ddcb198d4ab4e1816bcc38fe3e3e70"
MASK_CODE = "3c1b105a0fd9c7ac0b11b1a69e3fdf4cddfcc4d75c4638c8e40b3cc1eb16a94c"


def pinned(path, digest):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != digest:
        raise ValueError(f"Different input {path.name}")
    return raw


def load(path, source):
    env = {"__name__": "pinned_source", "__file__": str(path)}
    exec(compile(source, str(path), "exec"), env)
    return env


def replay(path, ledger, fixture, matches, scratch, packages, captured, capture):
    old = sys.argv
    sys.argv = [str(x) for x in (path, fixture, matches, scratch, packages)]
    source = pinned(path, REGISTRATION).decode()
    hook = "            status[i]=compare(p1,p2,a,adq,b,bdq)"
    loop = "        for (i,_),p1,p2 in zip(selected,positions,predicted+offset):"
    if source.count(hook) != 1 or source.count(loop) != 1:
        raise ValueError("Frozen registration differs")
    source = source.replace(loop, "        for j, ((i,_),p1,p2) in enumerate(zip(selected,positions,predicted+offset,strict=True)):")
    source = source.replace(hook, hook + """
            if j % 3 == 0 and np.isfinite(p2).all():
                s1=capture(np,a,adq,p1,chip)
                s2=capture(np,b,bdq,p2,chip)
                if s1 is not None and s2 is not None:
                    CAPTURED.setdefault(short, {})[i]=(s1,s2)
""")
    scope = {"__name__": "pinned_registration", "__file__": str(path),
             "CAPTURED": captured, "capture": capture, "print": lambda *_: None}
    try:
        exec(compile(source, str(path), "exec"), scope)
    finally:
        sys.argv = old
    if json.loads((scratch / "flux-ledger.json").read_bytes()) != json.loads(pinned(ledger, LEDGER)):
        raise ValueError("Previous aperture ledger did not replay")


def evaluate(np, stamps, template, methods, metric, estimate):
    natural, controls = [], []
    for index, (a, b) in sorted(stamps.items()):
        if a["dq"].any():
            continue
        flag = int(np.bitwise_or.reduce(b["dq"]))
        if flag == 4096:
            natural.append((index, a, b))
        if flag == 0:
            controls.append((index, a, b))
    available = {b["chip"] for _, _, b in natural}
    values, accepted = [], set()
    full_control, masked_control, effect = [], [], []

    def fit(stamp, keep):
        return estimate(np, template, methods, stamp, keep)

    for index, a, b in natural:
        short = fit(a, a["dq"] == 0)
        long = fit(b, b["dq"] == 0)
        if short is not None and long is not None:
            values.append(long / short / 34 - 1)
            accepted.add(index)
    comparable = 0
    for _, a, b in controls:
        if b["chip"] not in available:
            continue
        comparable += 1
        mask_stamp = min((z for _, _, z in natural if z["chip"] == b["chip"]),
                         key=lambda z: float(np.sum((z["offset"] - b["offset"])**2)))
        short = fit(a, a["dq"] == 0)
        long = fit(b, b["dq"] == 0)
        masked = fit(b, mask_stamp["dq"] == 0)
        if all(value is not None for value in (short, long, masked)):
            full_control.append(long / short / 34 - 1)
            masked_control.append(masked / short / 34 - 1)
            effect.append(masked / long - 1)
    return {
        "sameVisitHeldOutStamps": len(stamps),
        "longCore4096Only": len(natural),
        "longCore4096OnlyAccepted": len(values),
        "longCore4096OnlyRate340Over10MinusOne": metric(np, values),
        "cleanCoreControls": len(controls),
        "controlsWithMaskOnSameChip": comparable,
        "completeControlFits": len(effect),
        "fullControlRate340Over10MinusOne": metric(np, full_control),
        "maskedControlRate340Over10MinusOne": metric(np, masked_control),
        "maskOnlyControlEffect": metric(np, effect),
    }, accepted


def main(source, ledger, mask, epsf, model, fixture, matches, packages, scratch, output):
    helper = load(mask, pinned(mask, MASK_CODE))
    captured = {}
    replay(source, ledger, fixture, matches, scratch, packages, captured, helper["capture"])
    import astropy
    from astropy.io import fits
    import numpy as np
    if (np.__version__, astropy.__version__) != ("2.3.5", "7.2.0"):
        raise ValueError("Runtime differs")
    methods = load(epsf, pinned(epsf, helper["PINS"][2]))
    template = fits.getdata(io.BytesIO(pinned(model, helper["PINS"][3]))).astype(float)
    if template.shape != (90, 101, 101) or not np.isfinite(template).all():
        raise ValueError("Template differs")
    visits, accepted = {}, {}
    for name in ("j6mf01b0q", "j6mf95l3q"):
        visits[name], accepted[name] = evaluate(
            np, captured[name], template, methods, helper["metrics"], helper["fit"]
        )
    result = {
        "schema": "BKL046_GO9433_MASKED_EPSF_FLUX_TRANSFER_V1",
        "acceptedNaturalSameSourceBothVisits": len(set.intersection(*accepted.values())),
        "priorApertureLedgerReproduced": True,
        "registrationsAndInputFITS": "Replayed from exact GO-9433 v758",
        "modelAndThresholds": "Reused from exact NGC 6341 masked ePSF code",
        "nativeExecutions": 0,
        "scientificClosures": 0,
        "visits": visits,
    }
    with output.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(result, stream, sort_keys=True, indent=2, allow_nan=False)
        stream.write("\n")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
