from hashlib import sha256
import json
from math import isclose
from pathlib import Path
from statistics import median
import sys


HERE = Path(__file__).parent
PLAN = "519cafe450f42eb15b2b55f5f48297c6cfb461cb4e7ad4c63573471a67dd803d"
BANDS = ("g", "r", "pairedColor")
CCDS = ("N4", "N12", "S4", "S12")
FOLDERS = {"NGC1365": "BKL046-DECam-NGC1365-SkyMapper-v405",
           "NGC5128": "BKL046-DECam-NGC5128-geometria-v409",
           "NGC55": "BKL046-DECam-SkyMapper-prospettica-v411/NGC55",
           "NGC300": "BKL046-DECam-SkyMapper-prospettica-v411/NGC300"}


def checked(path, expected):
    data = path.read_bytes()
    if sha256(data).hexdigest() != expected:
        raise ValueError(f"Pin differs: {path.name}")
    return data


def prepare_prospective(source, lib):
    stars = source["stars"]
    assert {row["ccd"] for row in stars.values()} == set(CCDS)
    groups = {ccd: {sid: {**v["raw"], "pairedColor": v["raw"]["g"]-v["raw"]["r"]}
                    for sid, v in stars.items() if v["ccd"] == ccd} for ccd in CCDS}
    folds = [lib["evaluate_fold"](groups, ccd) for ccd in CCDS]
    published = source["summary"]["folds"]
    for measured, original in zip(folds, published, strict=True):
        assert all(measured[name] == original[name] for name in
                   ("heldDetector", "testStars", "trainingStarsByCcd", "status", "trainedOffsets"))
        assert all(isclose(measured["rawRms"][band], original["rawRms"][band], abs_tol=1e-12, rel_tol=0)
                   for band in BANDS)
        for model, result in measured["models"].items():
            old = original["models"][model]
            assert result["passes"] == old["passes"] and result["degradedBands"] == old["degradedBands"]
            assert all(isclose(result["adjustedRms"][band], old["adjustedRms"][band], abs_tol=1e-12, rel_tol=0)
                       for band in BANDS)
    return {band: source["inputs"][band+"-sci"]["identity"]["EXPNUM"] for band in ("g", "r")}, groups


def guard(data, held, lib):
    outer = lib["evaluate_fold"](data, held)
    if outer["status"] != "DESCRIPTIVE":
        return {**outer, "decision": "insufficient_support", "passes": False}
    training = {ccd: stars for ccd, stars in data.items() if ccd != held}
    assert held not in training
    scores = []
    rms = lib["rms"]
    for target, sample in training.items():
        donors = {name: stars for name, stars in training.items() if name != target}
        pooled = [v["r"] for stars in donors.values() for v in stars.values()]
        shift = median(pooled)
        residuals = [star["r"] for star in sample.values()]
        raw, adjusted = rms(residuals), rms([value - shift for value in residuals])
        scores.append({"internalHeld": target, "internalDonors": sorted(donors), "offset": shift,
                       "rawRms": raw, "adjustedRms": adjusted, "strictlyImproved": adjusted < raw})
    enable = all(row["strictlyImproved"] for row in scores)
    model = "bothBands" if enable else "gOnly"
    evaluated = outer["models"][model]
    return {"outerHeld": held, "testStars": outer["testStars"], "internal": scores,
            "decision": "apply_r" if enable else "skip_r",
            "passes": evaluated["passes"], "degradedBands": evaluated["degradedBands"],
            "rawRms": outer["rawRms"], "adjustedRms": evaluated["adjustedRms"],
            "unconditional": outer["models"], "trainedOffsets": outer["trainedOffsets"]}


def main(destination):
    plan = json.loads(checked(HERE / "protocollo.json", PLAN))
    base = HERE.parent
    source_path = base / "BKL046-DECam-SkyMapper-CCD-escluso-v410/verifica.py"
    namespace = {"__file__": str(source_path), "__name__": "v410_fold"}
    exec(compile(checked(source_path, plan["estimatorSha256"]), str(source_path), "exec"), namespace)
    visits = []
    for field, folder in FOLDERS.items():
        source = json.loads(checked(base / folder / "riscontro.json", plan["inputHashes"][field]))
        assert not source["nativeStarted"] and source["scientificClosures"] == 0
        data = namespace["read_visits"](field, source) if field in namespace["INPUTS"] else (
            prepare_prospective(source, namespace),)
        for exposure, groups in data:
            folds = [guard(groups, held, namespace) for held in CCDS]
            summary = {decision: sum(item["decision"] == decision for item in folds)
                       for decision in ("apply_r", "skip_r", "insufficient_support")}
            visits.append({"field": field, "exposures": exposure, "folds": folds, "decisions": summary,
                           "passed": sum(row["passes"] for row in folds)})
    flat = [row for visit in visits for row in visit["folds"]]
    result = {"schema": "BKL046_DECAM_R_DECISION_RESULT_V1", "planSha256": PLAN, "visits": visits,
              "nativeStarted": False, "scientificClosures": 0, "totalFolds": len(flat),
              "passed": sum(row["passes"] for row in flat),
              "enabledR": sum(row["decision"] == "apply_r" for row in flat)}
    with Path(destination).open("x", encoding="utf-8", newline="\n") as file:
        json.dump(result, file, sort_keys=True, indent=2, allow_nan=False)
        file.write("\n")


if __name__ == "__main__":
    main(sys.argv[1])
