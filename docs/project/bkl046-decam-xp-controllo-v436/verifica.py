from collections import Counter
import csv
from hashlib import sha256
from io import BytesIO, StringIO
import json
from pathlib import Path
import sys
from urllib.parse import urlencode, urlsplit
from urllib.request import Request, urlopen
import xml.etree.ElementTree as ET


HERE = Path(__file__).parent
PLAN = "8b3be21381b4d03806803f9f709320a88df520d8e204e59c502aa5353252f830"
COLUMNS = ("source_id", *(f"{arm}_{field}" for arm in ("bp", "rp") for field in
             ("basis_function_id", "n_parameters", "coefficients", "coefficient_errors", "coefficient_correlations")))
BANDS = ("g", "r")


def checked(path, expected):
    value = path.read_bytes()
    if sha256(value).hexdigest() != expected:
        raise ValueError(f"Pin differs: {path.name}")
    return value


def library(path, pin):
    namespace = {"__file__": str(path), "__name__": "pinned_dependency"}
    exec(compile(checked(path, pin), str(path), "exec"), namespace)
    return namespace


def store(path, data):
    with path.open("xb") as file:
        file.write(data)


def report(path, data):
    store(path, (json.dumps(data, sort_keys=True, indent=2, allow_nan=False)+"\n").encode())


def acquire(plan, query):
    data = urlencode(dict(REQUEST="doQuery", LANG="ADQL", FORMAT="votable", QUERY=query,
                          MAXREC=186)).encode()
    with urlopen(Request(plan["endpoint"], data=data), timeout=55) as response:
        location = urlsplit(response.url)
        assert response.status == 200 and location.scheme == "https"
        assert location.hostname == "gaia.ari.uni-heidelberg.de"
        raw = response.read(15000001)
    assert 0 < len(raw) <= 15000000
    return raw


def synthetic(plan, inputs, xp, query, weights, runner, rows):
    np = xp["np"]
    # Build the same model once, then reuse the existing evaluator on each row.
    original_creator = runner["basis_model"]
    args = (Path("O:/BKL046-v571-ripristino-da-staging-v1/v571-reconstructed.zip"),
            {"archiveSha256": inputs["capsule"], "modelSha256": inputs["model"]}, len(xp["GRID"]))
    model = original_creator(*args)

    def reused(*current):
        assert current == args
        return model

    helpers = dict(runner, basis_model=reused)
    results, rejected = {}, Counter()
    seen = set()
    for row in rows:
        sid = str(int(row["source_id"]))
        assert sid in query and sid not in seen
        seen.add(sid)
        valid = True
        for arm in ("bp", "rp"):
            for name, count in (("coefficients", 55), ("coefficient_errors", 55),
                                ("coefficient_correlations", 1485)):
                value = row[f"{arm}_{name}"]
                finite = np.isfinite(np.asarray(value, dtype=float)).all()
                if not finite or np.ma.getmaskarray(value).any() or np.size(value) != count:
                    valid = False
        if not valid:
            rejected["invalid_array"] += 1
            continue
        try:
            solution, values = xp["synthesize"](inputs, (row,), helpers, weights)
        except ValueError as exc:
            if str(exc) not in {"Unexpected XP basis", "Invalid correlation matrix", "Invalid flux"}:
                raise
            rejected[str(exc)] += 1
            continue
        results[sid] = values[sid]
    assert len(results) + sum(rejected.values()) == len(seen)
    return int(model[0]), results, dict(rejected), len(seen)


def run(mode, destination):
    plan = json.loads(checked(HERE / "protocollo.json", PLAN))
    base = HERE.parent
    previous = base / "BKL046-DECam-GSPC-controllo-v435"
    scored_prior = json.loads(checked(previous / "riscontro.json", plan["v435ResultSha256"]))
    prep = json.loads(checked(previous / "protocollo.json", plan["v435PlanSha256"]))
    proxy = library(previous / "verifica.py", plan["v435CodeSha256"])
    raw = checked(previous / "gaia-00.csv", plan["gspcCsvSha256"])
    candidates = {row["source_id"] for row in csv.DictReader(StringIO(raw.decode("utf-8-sig")))}
    usable = proxy["parse"](raw, candidates)
    wanted = {sid for sid, value in usable.items() if value is not None}
    assert len(wanted) == plan["expectedGspcIds"] == scored_prior["qualifiedIds"]
    ids = sorted(wanted, key=int)
    assert all(str(int(sid)) == sid and int(sid) > 0 for sid in ids)
    query = (f"SELECT {','.join(COLUMNS)} FROM {plan['catalogue']} WHERE source_id IN "
             f"({','.join(ids)}) ORDER BY source_id")
    capture = HERE / "coefficienti.vot"
    receipt = HERE / "acquisizione.json"
    if mode == "acquire":
        spectrum = acquire(plan, query)
        root = ET.fromstring(spectrum)
        status = [element.get("value") for element in root.findall(".//{*}INFO")
                  if element.get("name") == "QUERY_STATUS"]
        assert status and all(code == "OK" for code in status), status
        store(capture, spectrum)
        report(receipt, {"endpoint": plan["endpoint"], "requested": len(ids), "bytes": len(spectrum),
                         "sha256": sha256(spectrum).hexdigest(), "querySha256": sha256(query.encode()).hexdigest()})
    else:
        assert mode == "replay"
    ticket = json.loads(receipt.read_bytes())
    spectrum = checked(capture, ticket["sha256"])
    assert len(spectrum) == ticket["bytes"] and sha256(query.encode()).hexdigest() == ticket["querySha256"]
    basis = base / "BKL046-DECam-XP-g-r-v327"
    inputs = json.loads(checked(basis / "protocollo.json", plan["v327PlanSha256"]))
    xp = library(basis / "confronta.py", plan["v327CodeSha256"])
    runner = library(base / "BKL046-GaiaXP-ACS-covarianza-standard-v1/verifica.py", inputs["runner"])
    rows = xp["parse_single_table"](BytesIO(spectrum)).to_table(use_names_over_ids=True)
    assert tuple(rows.colnames) == COLUMNS and len(rows) <= len(ids)
    weights = xp["response"](inputs, runner)
    solution, made, rejected, received = synthetic(plan, inputs, xp, wanted, weights, runner, rows)
    refs = {model: {sid: value[model]["ab"] for sid, value in made.items()} for model in weights}
    lib = library(base / "BKL046-DECam-SkyMapper-CCD-escluso-v410/verifica.py", prep["fitterSha256"])
    prospective = library(base / "BKL046-DECam-SkyMapper-decisione-r-v412/verifica.py",
                          prep["prospectiveReplaySha256"])
    visits = []
    for field, pointers in prep["cohorts"].items():
        folder = base / pointers["folder"]
        source = json.loads(checked(folder / "riscontro.json", pointers["resultSha256"]))
        sky = {ccd: proxy["catalogue_mags"](checked(folder / f"{ccd}.vot", pointers["catalogSha256"][ccd]),
                                          ccd, source["stars"]) for ccd in proxy["CCDS"]}
        data = (lib["read_visits"](field, source) if field in lib["INPUTS"]
                else (prospective["prepare_prospective"](source, lib),))
        for exposure, groups in data:
            folds = []
            for ccd in proxy["CCDS"]:
                fit = lib["evaluate_fold"](groups, ccd)
                assert fit["status"] == "DESCRIPTIVE"
                models = {model: proxy["evaluate"](groups[ccd], sky[ccd], ref, fit["trainedOffsets"]["g"], lib)
                          for model, ref in refs.items()}
                folds.append({"detector": ccd, "models": models})
            visits.append({"field": field, "exposures": exposure, "folds": folds})
    flat = [row for visit in visits for row in visit["folds"]]
    report(Path(destination), {
        "schema": "BKL046_DECAM_XP_MATCHED_PASSBAND_RESULT_V1", "protocolSha256": PLAN,
        "catalogSnapshotSha256": ticket["sha256"], "requested": len(ids), "received": received,
        "syntheticQualified": len(made), "rejected": rejected, "modelSolutionId": solution, "visits": visits,
        "passes": {model: sum(row["models"][model].get("passes", False) for row in flat) for model in refs},
        "evaluated": {model: sum(row["models"][model]["status"] == "DESCRIPTIVE" for row in flat) for model in refs},
        "maxColorSigmaUpper": {model: max(v[model]["xpColorSigmaUpperUnknownCross"] for v in made.values())
                               for model in refs},
        "nativeStarted": False, "scientificClosures": 0,
    })


if __name__ == "__main__":
    run(*sys.argv[1:])

