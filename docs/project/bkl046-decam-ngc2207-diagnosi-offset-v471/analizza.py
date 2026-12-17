from hashlib import sha256
import json
from math import isclose, sqrt
from pathlib import Path
from statistics import mean, pstdev
import sys


HERE = Path(__file__).parent
BANDS = ("g", "r")
METRICS = ("g", "r", "pairedColor")


def checked(path, pin):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != pin:
        raise ValueError(f"Pin differs: {path.name}")
    return raw


def methods(shift):
    return {"raw": {}, "rOnly": {"r": shift["r"]}, "gOnly": {"g": shift["g"]}, "both": shift}


def donor_losses(compare, donors, refs, order):
    losses = {method: [] for method in order}
    for detector, stars in donors.items():
        shift = compare["offsets"](donors, refs, detector, "transported")
        for method, offsets in methods(shift).items():
            values = compare["rms"](stars, refs[detector], "transported", offsets)
            losses[method].append(mean(values[key] ** 2 for key in METRICS))
    return {method: mean(losses[method]) for method in order}


def residual_components(held, targets, observed_metrics):
    def residual(obs, target):
        g, r = (obs[band] - target[band] for band in BANDS)
        return g, r, g-r

    rows = (residual(obs, targets[sid]["DELVE"]) for sid, obs in held.items())
    components = {}
    for key, values in zip(METRICS, zip(*rows), strict=True):
        bias, scatter = mean(values), pstdev(values)
        if not isclose(sqrt(bias*bias + scatter*scatter), observed_metrics[key], abs_tol=1e-12):
            raise ValueError(f"RMS components differ: {key}")
        components[key] = {"bias": bias, "scatter": scatter}
    return components


def evaluate(compare, measured, samples, spectra, targets, original, order):
    cases = {}
    for variant, nights in original["cases"].items():
        refs = compare["matched"](samples, spectra, variant, "reference")
        cases[variant] = {}
        for night, detectors in nights.items():
            values = {ccd: row["values"] for ccd, row in measured[night].items()}
            results = {}
            for ccd, prior in detectors.items():
                if prior["state"] != "DESCRIPTIVE":
                    raise ValueError("Missing prior fold")
                donors = {name: stars for name, stars in values.items() if name != ccd}
                losses = donor_losses(compare, donors, refs, order)
                chosen = min(order, key=losses.__getitem__)
                shifts = methods(compare["offsets"](values, refs, ccd, "transported"))
                target = {sid: {"DELVE": row} for sid, row in targets[ccd].items() if sid in values[ccd]}
                held = {sid: values[ccd][sid] for sid in target}
                metrics = {m: compare["rms"](held, target, "DELVE", p) for m, p in shifts.items()}
                if len(held) != prior["held"] or metrics != prior["rms"]:
                    raise ValueError("Original fold changed")
                components = residual_components(held, target, metrics["raw"])
                raw = metrics["raw"]
                winning = metrics[chosen]
                for method, offsets in shifts.items():
                    adjustment = [offsets.get("g", 0), offsets.get("r", 0)]
                    adjustment.append(adjustment[0] - adjustment[1])
                    for key, shift in zip(METRICS, adjustment, strict=True):
                        bias = components[key]["bias"] - shift
                        scatter = components[key]["scatter"]
                        if not isclose(sqrt(bias*bias + scatter*scatter), metrics[method][key], abs_tol=1e-12):
                            raise ValueError(f"Offset reconstruction differs: {method}/{key}")
                results[ccd] = {"chosen": chosen, "donorLoss": losses, "rms": metrics, "held": len(held),
                                "heldBiasScatter": components, "detectorShifts": shifts["both"],
                                "improved": [key for key in METRICS if winning[key] < raw[key]],
                                "worsened": [key for key in METRICS if winning[key] > raw[key]]}
            cases[variant][night] = results
    return cases


def main(destination):
    spec_bytes = (HERE / "protocollo.json").read_bytes()
    spec = json.loads(spec_bytes)
    source = Path(spec["source"])
    name = source / "misura.py"
    earlier = {"__file__": str(name), "__name__": "pinned_measurement"}
    exec(compile(checked(name, spec["pins"][name.name]), str(name), "exec"), earlier)
    read = lambda n: json.loads(checked(source / n, spec["pins"][n]))
    previous, plan, pins = (read(n) for n in ("misura.json", "protocollo.json", "riferimenti-misura.json"))
    report = json.loads(checked(source / "riscontro.json", pins["fitsResult"]))
    compare, samples, spectra, targets, coords, photo, evaluator, aperture = earlier["inputs"](
        source.parent, pins, plan["detectors"])
    measured = {night: earlier["measure"](report, night, coords, photo, evaluator, aperture)
                for night in plan["chosenOrder"]}
    cases = evaluate(compare, measured, samples, spectra, targets, previous, spec["tieOrder"])
    report = {"schema": spec["schema"], "protocolSha256": sha256(spec_bytes).hexdigest(),
              "priorFoldRmsReplayed": sum(len(rows) for data in cases.values() for rows in data.values()),
              "selectionUsesHeldDelve": False, "cases": cases, "scope": spec["status"],
              "nativeStarted": False, "scientificClosures": 0}
    with Path(destination).open("x", encoding="utf-8", newline="\n") as out:
        json.dump(report, out, sort_keys=True, indent=2, allow_nan=False)
        out.write("\n")


if __name__ == "__main__":
    main(sys.argv[1])
