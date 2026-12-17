from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys
import xml.etree.ElementTree as ET


HERE = Path(__file__).parent
PLAN = "2f328616f7cdfbb29cabcda48ba124a706cb6a96c1c1118d4b47def54c705c67"


def load(path, pin):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != pin:
        raise ValueError(f"Pin differs: {path.name}")
    return raw


def library(path, pin):
    lib = {"__file__": str(path), "__name__": "pinned_dependency"}
    exec(compile(load(path, pin), str(path), "exec"), lib)
    return lib


def run(mode, destination):
    base = HERE.parent
    plan = json.loads(load(HERE / "protocollo.json", PLAN))
    photo_root = base / "BKL046-DECam-NGC7793-SkyMapper-v438"
    photo = json.loads(load(photo_root / "riscontro.json", plan["v438Result"]))
    photo_plan = json.loads(load(photo_root / "protocollo.json", plan["v438Plan"]))
    assert photo["field"] == "NGC7793" and photo["acceptedIdOverlap"] == 0
    assert photo["protocolSha256"] == plan["v438Plan"]
    stars = photo["stars"]
    ids = sorted(stars, key=int)
    assert len(ids) == plan["expectedIds"] == photo["accepted"]
    assert all(str(int(sid)) == sid and int(sid) > 0 for sid in ids)
    prev_root = base / "BKL046-DECam-XP-controllo-v436"
    synth_plan = json.loads(load(prev_root / "protocollo.json", plan["v436Plan"]))
    synth = library(prev_root / "verifica.py", plan["synthesis"])
    proxy = library(base / "BKL046-DECam-GSPC-controllo-v435/verifica.py", plan["v435Reference"])
    assert plan["endpoint"] == synth_plan["endpoint"] and plan["catalogue"] == synth_plan["catalogue"]
    columns = synth["COLUMNS"]
    query = (f"SELECT {','.join(columns)} FROM {plan['catalogue']} WHERE source_id IN "
             f"({','.join(ids)}) ORDER BY source_id")
    capture = HERE / "coefficienti.vot"
    receipt = HERE / "acquisizione.json"
    if mode == "capture":
        raw = synth["acquire"](plan, query)
        root = ET.fromstring(raw)
        statuses = [item.get("value") for item in root.findall(".//{*}INFO")
                    if item.get("name") == "QUERY_STATUS"]
        assert statuses and all(status == "OK" for status in statuses)
        synth["store"](capture, raw)
        synth["report"](receipt, {"bytes": len(raw), "sha256": sha256(raw).hexdigest(),
                                   "requested": len(ids), "querySha256": sha256(query.encode()).hexdigest()})
    else:
        assert mode == "replay"
    ticket = json.loads(receipt.read_bytes())
    raw = load(capture, ticket["sha256"])
    assert len(raw) == ticket["bytes"] and sha256(query.encode()).hexdigest() == ticket["querySha256"]
    basis = base / "BKL046-DECam-XP-g-r-v327"
    inputs = json.loads(load(basis / "protocollo.json", synth_plan["v327PlanSha256"]))
    xp = library(basis / "confronta.py", synth_plan["v327CodeSha256"])
    runner = library(base / "BKL046-GaiaXP-ACS-covarianza-standard-v1/verifica.py", inputs["runner"])
    rows = xp["parse_single_table"](BytesIO(raw)).to_table(use_names_over_ids=True)
    assert tuple(rows.colnames) == columns and len(rows) <= len(ids)
    weights = xp["response"](inputs, runner)
    solution, made, rejected, received = synth["synthetic"](plan, inputs, xp, set(ids), weights, runner, rows)
    refs = {model: {sid: value[model]["ab"] for sid, value in made.items()} for model in weights}
    lib = library(base / "BKL046-DECam-SkyMapper-CCD-escluso-v410/verifica.py", photo_plan["heldCcd"])
    report = []
    for row in photo["folds"]:
        ccd = row["heldDetector"]
        sky = proxy["catalogue_mags"](load(photo_root / f"{ccd}.vot", photo["catalogues"][ccd]["replySha256"]),
                                      ccd, stars)
        sample = {sid: v["raw"] for sid, v in stars.items() if v["ccd"] == ccd}
        assert len(sample) == row["testStars"]
        shift = row["trainedOffsets"]["g"]
        result = {model: proxy["evaluate"](sample, sky, gaia, shift, lib) for model, gaia in refs.items()}
        report.append({"heldDetector": ccd, "models": result})
    synth["report"](Path(destination), {
        "schema": "BKL046_DECAM_NGC7793_XP_REFERENCE_RESULT_V1", "protocolSha256": PLAN,
        "field": photo["field"], "exposures": photo["exposures"], "programme": photo["programme"],
        "requested": len(ids), "received": received, "qualified": len(made), "rejected": rejected,
        "modelSolutionId": solution, "spectraSha256": ticket["sha256"], "folds": report,
        "evaluated": {model: sum(row["models"][model]["status"] == "DESCRIPTIVE" for row in report) for model in refs},
        "passed": {model: sum(row["models"][model].get("passes", False) for row in report) for model in refs},
        "maxColorSigmaUpper": {model: max((v[model]["xpColorSigmaUpperUnknownCross"] for v in made.values()),
                                         default=None) for model in refs},
        "nativeStarted": False, "scientificClosures": 0,
    })


if __name__ == "__main__":
    run(*sys.argv[1:])

