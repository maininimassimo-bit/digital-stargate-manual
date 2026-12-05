from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys


HERE = Path(__file__).parent
KEYS = ("g", "r", "pairedColor")


def checked(path, expected):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != expected:
        raise ValueError(f"Pin differs: {path.name}")
    return raw


def library(path, pin):
    context = {"__file__": str(path), "__name__": "pinned_dependency"}
    exec(compile(checked(path, pin), str(path), "exec"), context)
    return context


def inputs(spec):
    rows = spec["inputs"]
    path = lambda key: Path(rows[key]["file"])
    pin = lambda key: rows[key]["sha256"]
    rule = library(path("rule"), pin("rule"))
    replay = library(path("replay"), pin("replay"))
    plan = json.loads(checked(path("plan454"), pin("plan454")))
    prior = json.loads(checked(path("result454"), pin("result454")))
    base = path("replay").parents[1]
    read = lambda folder, digest: json.loads(checked(base / folder / "riscontro.json", digest))
    original = read("BKL046-DECam-NGC1365-SkyMapper-v405", plan["v405Result"])
    des, receipt = replay["catalog"](plan, set(original["stars"]), "replay")
    if dict(receipt, qualified=len(des)) != prior["coverage"]:
        raise ValueError("DES coverage differs")
    v453 = base / "BKL046-DECam-campi-distinti-v453"
    relay = library(v453 / "verifica.py", plan["v453Code"])
    rec = json.loads(checked(v453 / "protocollo.json", plan["v453Plan"]))
    v452 = base / "BKL046-DECam-NGC2207-stesso-sistema-v452"
    compare = library(v452 / "verifica.py", rec["v452Code"])
    plan452 = json.loads(checked(v452 / "protocollo.json", rec["v452Plan"]))
    upstream = read("BKL046-DECam-XP-controllo-v436", rec["v436Result"])
    spectra, captured = relay["replay"](rec, upstream, compare, plan452)
    return rule, compare, prior, spectra, captured, upstream, des


def main(destination):
    raw = (HERE / "protocollo.json").read_bytes()
    spec = json.loads(raw)
    rule, compare, prior, spectra, captured, upstream, des = inputs(spec)
    order = spec["tieOrder"]
    cases = {}
    scored_stars = set()
    for idx, (field, exposures, observed, sky) in enumerate(captured):
        if field != spec["field"]:
            continue
        key = str(idx + 1)
        previous = prior["visits"][key]
        if exposures != previous["exposure"]:
            raise ValueError("Exposure differs")
        groups = {ccd: {sid: value for sid, value in stars.items()
                        if sid in observed[ccd] and sid in spectra} for ccd, stars in sky.items()}
        historical = {item["detector"]: item["models"]["reference"]["shiftG"]
                      for item in upstream["visits"][idx]["folds"]}
        cases[key] = {"exposure": exposures, "variants": {}}
        for variant, prior_rows in previous["cases"].items():
            refs = compare["matched"](groups, spectra, variant, "reference")
            values = compare["residuals"](observed, sky, refs)
            selected = {}
            for ccd, old in prior_rows.items():
                donors = {name: sample for name, sample in values.items() if name != ccd}
                loss = rule["donor_losses"](compare, donors, refs, order)
                method = min(order, key=loss.__getitem__)
                shifts = compare["offsets"](values, refs, ccd, "transported")
                hold = {sid: row for sid, row in values[ccd].items() if sid in des}
                target = {sid: {"DES": des[sid]} for sid in hold}
                scored_stars.update(hold)
                formulas = {"raw": {}, "historicalG": {"g": historical[ccd]},
                            "transportedG": {"g": shifts["g"]}, "transportedBoth": shifts}
                metrics = {m: compare["rms"](hold, target, "DES", offsets)
                           for m, offsets in formulas.items()}
                if metrics != old:
                    raise ValueError("Historical RMS differs")
                winner = compare["rms"](hold, target, "DES", rule["methods"](shifts)[method])
                selected[ccd] = {"method": method, "donorLoss": loss, "held": len(hold),
                                 "raw": metrics["raw"], "winner": winner,
                                 "allImproved": all(winner[k] < metrics["raw"][k] for k in KEYS)}
            cases[key]["variants"][variant] = selected
    if set(cases) != set(prior["visits"]) or len(scored_stars) != 41:
        raise ValueError("Scored cohort differs")
    variants = next(iter(cases.values()))["variants"]
    summary = {}
    for variant in variants:
        cells = [cell for group in cases.values() for cell in group["variants"][variant].values()]
        summary[variant] = {"folds": len(cells), "chosen": dict(Counter(cell["method"] for cell in cells)),
                            "allImproved": sum(cell["allImproved"] for cell in cells)}
    result = {"schema": spec["schema"], "protocolSha256": sha256(raw).hexdigest(),
              "scope": spec["scope"], "field": spec["field"], "scoredStars": len(scored_stars),
              "desUsedOnlyForScoring": True, "archivedRmsReplayExact": True, "cases": cases,
              "summary": summary, "scientificClosures": 0, "nativeStarted": False}
    with Path(destination).open("x", encoding="utf-8", newline="\n") as out:
        json.dump(result, out, sort_keys=True, indent=2, allow_nan=False)
        out.write("\n")


if __name__ == "__main__":
    main(sys.argv[1])
