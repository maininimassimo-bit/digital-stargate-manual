from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys


HERE = Path(__file__).parent
REFERENCE = Path("O:/BKL046-DECam-NGC2207-prospettica-v457")
RULE = HERE.parent / "BKL046-DECam-NGC2207-diagnosi-offset-v471" / "analizza.py"
PROTOCOL = "7561eb1db64dae2ef6b7c8f6b5f05c103095fe9fd97040d779687d1c36ea7ec1"
MEASURE = "066b28111f9a4db133fca015cde38afe40d344903be2e823d724da7b388b5102"
PINS = "7eb810e3e995b77479859ef4be62a9b14c10f4444368a4c7df1a6a581fe1a229"
METRICS = ("g", "r", "pairedColor")


def checked(path, expected):
    value = path.read_bytes()
    if sha256(value).hexdigest() != expected:
        raise ValueError(f"Pin differs: {path.name}")
    return value


def library(path, pin):
    context = {"__file__": str(path), "__name__": "pinned_dependency"}
    exec(compile(checked(path, pin), str(path), "exec"), context)
    return context


def score(compare, rule, plan, measured, samples, spectra, targets):
    output = {}
    counts = {}
    order = plan["tieOrder"]
    for variant in plan["variants"]:
        refs = compare["matched"](samples, spectra, variant, "reference")
        output[variant] = {}
        for night, detectors in measured.items():
            results = {}
            values = {name: cell["values"] for name, cell in detectors.items()}
            for ccd, sample in values.items():
                hold = {sid: mag for sid, mag in sample.items() if sid in targets[ccd]}
                donors = {name: group for name, group in values.items() if name != ccd}
                sizes = {name: len(group) for name, group in donors.items()}
                if len(hold) < 3 or min(sizes.values()) < 3:
                    results[ccd] = {"eligible": False, "held": len(hold), "donorSizes": sizes}
                    continue
                loss = rule["donor_losses"](compare, donors, refs, order)
                method = min(order, key=loss.__getitem__)
                shifts = compare["offsets"](values, refs, ccd, "transported")
                target = {sid: {"DELVE": targets[ccd][sid]} for sid in hold}
                metrics = {m: compare["rms"](hold, target, "DELVE", p)
                           for m, p in rule["methods"](shifts).items()}
                win, raw = metrics[method], metrics["raw"]
                improved = [k for k in METRICS if win[k] < raw[k]]
                worsened = [k for k in METRICS if win[k] > raw[k]]
                results[ccd] = {"eligible": True, "held": len(hold), "donorSizes": sizes,
                                "method": method, "donorLoss": loss, "rms": metrics,
                                "improved": improved, "worsened": worsened,
                                "criterionMet": not worsened and bool(improved)}
            output[variant][night] = results
        cells = [cell for rows in output[variant].values() for cell in rows.values()]
        counts[variant] = {"eligible": sum(cell["eligible"] for cell in cells), "planned": len(cells),
                           "met": sum(cell.get("criterionMet", False) for cell in cells),
                           "methods": dict(Counter(cell["method"] for cell in cells if cell["eligible"]))}
    return output, counts


def main(acquisition_pin, destination):
    plan = json.loads(checked(HERE / "protocollo.json", PROTOCOL))
    report = json.loads(checked(HERE / "acquisizione.json", acquisition_pin))
    checked(HERE / "acquisizione-replica.json", acquisition_pin)
    if report["protocolSha256"] != PROTOCOL or report["photometryEvaluated"] is not False:
        raise ValueError("Acquisition not bound to protocol")
    rule = library(RULE, plan["sourcePins"]["rule"])
    earlier = library(REFERENCE / "misura.py", MEASURE)
    pins = json.loads(checked(REFERENCE / "riferimenti-misura.json", PINS))
    compile_inputs = earlier["inputs"]
    compare, samples, spectra, targets, coords, photo, evaluator, aperture = compile_inputs(
        REFERENCE.parent, pins, plan["detectors"])
    nights = [row["night"] for row in plan["datesAndProducts"]]
    if set(nights) != set(report["filesByNight"]):
        raise ValueError("Identities from acquisition differ")
    measured = {night: earlier["measure"](report, night, coords, photo, evaluator, aperture)
                for night in nights}
    cases, totals = score(compare, rule, plan, measured, samples, spectra, targets)
    support = {night: {ccd: {"paired": len(row["values"]), "rejects": row["rejects"]}
                       for ccd, row in detectors.items()} for night, detectors in measured.items()}
    central = totals["DR4-figure"]
    if central["planned"] != 16:
        raise ValueError("Frozen fold count differs")
    result = {"schema": "BKL046_NGC2207_SELECTOR_PROSPECTIVE_RESULT_V1", "protocolSha256": PROTOCOL,
              "acquisitionSha256": acquisition_pin, "primaryMet": central["eligible"] == central["met"] == 16,
              "nights": nights, "reusedStarCohort": True, "summary": totals, "cases": cases, "support": support,
              "automaticSelectionQualified": False, "scientificClosures": 0, "nativeStarted": False}
    with Path(destination).open("x", encoding="utf-8", newline="\n") as out:
        json.dump(result, out, sort_keys=True, indent=2, allow_nan=False)
        out.write("\n")


if __name__ == "__main__":
    main(*sys.argv[1:])
