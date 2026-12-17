from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from io import BytesIO
import itertools
import json
from pathlib import Path
import sys
import xml.etree.ElementTree as ET


HERE = Path(__file__).parent
PLAN = "3f9b69bee66d385df3b99731e9585bdad9551f7db945617bf90fb83a066b17db"


def checked(path, expected):
    value = path.read_bytes()
    if sha256(value).hexdigest() != expected:
        raise ValueError(f"Pin differs: {path.name}")
    return value


def loaded(path, pin):
    return json.loads(checked(path, pin))


def library(path, pin):
    namespace = {"__file__": str(path), "__name__": "pinned_dependency"}
    exec(compile(checked(path, pin), str(path), "exec"), namespace)
    return namespace


def spectral_rows(mode, ids, plan, synth, parser):
    source_ids = sorted(ids, key=int)
    width = plan["queryBatch"]
    columns = synth["COLUMNS"]
    jobs = []
    for offset in range(0, len(source_ids), width):
        batch = source_ids[offset:offset+width]
        label = f"xp-{offset//width:02d}"
        assert all(int(sid) > 0 and str(int(sid)) == sid for sid in batch)
        query = (f"SELECT {','.join(columns)} FROM {plan['catalogue']} WHERE source_id IN "
                 f"({','.join(batch)}) ORDER BY source_id")
        jobs.append((label, batch, query))
    receipt = HERE / "acquisizione.json"

    def capture(job):
        label, batch, query = job
        raw = synth["acquire"](plan, query)
        root = ET.fromstring(raw)
        statuses = [item.get("value") for item in root.findall(".//{*}INFO")
                    if item.get("name") == "QUERY_STATUS"]
        assert statuses and all(status == "OK" for status in statuses)
        synth["store"](HERE / (label+".vot"), raw)
        return label, {"bytes": len(raw), "sha256": sha256(raw).hexdigest(),
                       "requestCount": len(batch), "querySha256": sha256(query.encode()).hexdigest()}

    if mode == "capture":
        with ThreadPoolExecutor(max_workers=2) as pool:
            fetched = dict(pool.map(capture, jobs))
        synth["report"](receipt, fetched)
    else:
        assert mode == "replay"
    snapshots = json.loads(receipt.read_bytes())
    all_rows = []
    for label, batch, query in jobs:
        item = snapshots[label]
        raw = checked(HERE / (label+".vot"), item["sha256"])
        assert len(raw) == item["bytes"] and len(batch) == item["requestCount"]
        assert sha256(query.encode()).hexdigest() == item["querySha256"]
        table = parser(BytesIO(raw)).to_table(use_names_over_ids=True)
        assert tuple(table.colnames) == columns and len(table) <= len(batch)
        assert {str(int(row["source_id"])) for row in table} <= set(batch)
        all_rows.append(table)
    return itertools.chain.from_iterable(all_rows), sha256(receipt.read_bytes()).hexdigest()


def run(mode, path):
    base = HERE.parent
    plan = loaded(HERE / "protocollo.json", PLAN)
    previous = base / "BKL046-DECam-NGC2207-calibrata-v448"
    calibrated = loaded(previous / "riscontro.json", plan["v448Result"])
    previous_plan = loaded(previous / "protocollo.json", plan["v448Plan"])
    photos = base / "BKL046-DECam-NGC2207-fotometria-v443"
    targets = loaded(photos / "riscontro.json", previous_plan["v443Result"])
    first = next(iter(targets["commonStarMeasurements"].values()))
    ids = set().union(*(row.keys() for row in first.values()))
    assert len(ids) == calibrated["commonStars"] == plan["expectedCohort"]
    prior_xp = base / "BKL046-DECam-XP-controllo-v436"
    recipe = loaded(prior_xp / "protocollo.json", plan["v436Plan"])
    assert plan["endpoint"] == recipe["endpoint"] and plan["catalogue"] == recipe["catalogue"]
    synth = library(prior_xp / "verifica.py", plan["v436Code"])
    proxy = library(base / "BKL046-DECam-GSPC-controllo-v435/verifica.py", plan["v435Code"])
    xp_root = base / "BKL046-DECam-XP-g-r-v327"
    inputs = loaded(xp_root / "protocollo.json", recipe["v327PlanSha256"])
    xp = library(xp_root / "confronta.py", recipe["v327CodeSha256"])
    runner = library(base / "BKL046-GaiaXP-ACS-covarianza-standard-v1/verifica.py", inputs["runner"])
    rows, receipt = spectral_rows(mode, ids, plan, synth, xp["parse_single_table"])
    weights = xp["response"](inputs, runner)
    solution, made, rejected, received = synth["synthetic"](plan, inputs, xp, ids, weights, runner, rows)
    refs = {model: {sid: value[model]["ab"] for sid, value in made.items()} for model in weights}
    source = previous / "verifica.py"
    loader = checked(source, plan["v448Code"]).decode()
    stop = loader.index("    programmes = sorted(")
    namespace = {"__file__": str(source), "__name__": "pinned_v448_loader"}
    exec(compile(loader[:stop]+"    return observed, cohorts, offsets, zero\n", str(source), "exec"), namespace)
    assert namespace["PLAN"] == plan["v448Plan"] == calibrated["protocolSha256"]
    observed, cohorts, offsets, zero = namespace["run"](None)
    assert len(observed) == 6 and zero == calibrated["zeroPointProvenance"]
    assert set().union(*(row.keys() for row in cohorts.values())) == ids
    p443 = loaded(photos / "protocollo.json", previous_plan["v443Plan"])
    p438 = loaded(base / "BKL046-DECam-NGC7793-SkyMapper-v438/protocollo.json", p443["v438Plan"])
    fitter = library(base / "BKL046-DECam-SkyMapper-CCD-escluso-v410/verifica.py", p438["heldCcd"])
    nights = {}
    for day, by_ccd in observed.items():
        nights[day] = {}
        for ccd, sample in by_ccd.items():
            value = offsets[day][ccd]
            assert value == calibrated["nightly"][day][ccd]["trainedOffsets"]["g"]
            nights[day][ccd] = {model: proxy["evaluate"](sample, cohorts[ccd], gaia, value, fitter)
                                for model, gaia in refs.items()}
    cases = [row for by_ccd in nights.values() for row in by_ccd.values()]
    summary = {model: dict(Counter("PASS" if row[model].get("passes") else
                                   "FAIL" if row[model]["status"] == "DESCRIPTIVE" else "INSUFFICIENT"
                                   for row in cases)) for model in refs}
    synth["report"](Path(path), {
        "schema": "BKL046_DECAM_NGC2207_XP_SIX_NIGHTS_RESULT_V1", "protocolSha256": PLAN,
        "catalogueReceiptSha256": receipt, "requested": len(ids), "received": received, "qualified": len(made),
        "rejected": rejected, "modelSolutionId": solution, "spectralCoverageByCcd": {
            ccd: len(set(stars) & set(made)) for ccd, stars in cohorts.items()},
        "recoveredNight": calibrated["recoveredNight"], "zeroPointProvenance": zero, "nights": nights,
        "summary": summary, "absoluteCalibrationQualified": False, "nativeStarted": False,
        "scientificClosures": 0,
    })


if __name__ == "__main__":
    run(*sys.argv[1:])

