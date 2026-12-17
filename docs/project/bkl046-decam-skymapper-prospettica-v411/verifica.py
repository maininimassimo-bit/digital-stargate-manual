from hashlib import sha256
import json
from pathlib import Path
import sys


HERE = Path(__file__).parent
ROOT = HERE.parent
PLAN = "2e98b6e9adbdd92e88fc74f48a222531b5d1837012b6fdaf9ee451492b095b03"
TEMPLATES = ROOT / "BKL046-DECam-NGC5128-geometria-v409"
sys.path.insert(0, str(ROOT / "BKL046-ACS-WFC-runtime-7.2.0"))


def checked(path, expected):
    data = path.read_bytes()
    if sha256(data).hexdigest() != expected:
        raise ValueError(f"Pin differs: {path.name}")
    return data


def replace_once(code, old, new):
    assert code.count(old) == 1, old
    return code.replace(old, new)


def module(path, code, target):
    namespace = {"__file__": str(target / path.name), "__name__": "pinned_dependency"}
    exec(compile(code, str(path), "exec"), namespace)
    return namespace


def hdu(field, mode, directory, plan):
    name = "riscontro-hdu.json" if mode == "capture" else "replica-hdu.json"
    target = TEMPLATES / "verifica-hdu.py"
    raw = checked(target, plan["hduTemplateSha256"]).decode()
    replaced_from = raw.index('    assert field == results["selectedField"]')
    replaced_to = raw.index('    source = HERE.parent / ', replaced_from)
    selection = """    pair, = results["perFieldSelected"][field]
    r, = [row for row in results["rows"] if row["field"] == field and row["rVisit"] == pair["rVisit"]]
    g, = [row for row in r["gCandidates"] if (row["visit"], row["version"]) ==
          (pair["gVisit"], pair["gVersion"])]
    candidates = [(pair, r, g)]
"""
    code = raw[:replaced_from] + selection + raw[replaced_to:]
    code = code.replace("HERE.parent /", "HERE.parent.parent /")
    code = replace_once(code, 'field = plan["field"]', f"field = {field!r}")
    code = replace_once(code, 'require_bytes(HERE / "protocollo.json", PLAN)',
                        'require_bytes(HERE.parent / "protocollo.json", PLAN)')
    code = replace_once(code, '6d8c08739db6bba68bd66a632d29bbaa503db5f6e37edd4283942ce0ae1eb31f', PLAN)
    sys.argv = [str(target), str(directory), mode, name]
    module(target, code, directory)["main"]()
    capture = directory / "riscontro-hdu.json"
    if mode == "replay":
        assert (directory / name).read_bytes() == capture.read_bytes()
    return sha256(capture.read_bytes()).hexdigest()


def measure(field, mode, directory, plan, hdu_pin):
    target = TEMPLATES / "verifica.py"
    raw = checked(target, plan["photometryTemplateSha256"]).decode()
    estimator = ROOT / "BKL046-DECam-SkyMapper-CCD-escluso-v410/verifica.py"
    estimator_code = checked(estimator, plan["estimatorSha256"]).decode()
    fold = module(estimator, estimator_code, directory)["evaluate_fold"]
    raw = replace_once(raw, 'ROOT = HERE.parent', 'ROOT = HERE.parent.parent')
    raw = replace_once(raw, 'BKL046-DECam-NGC5128-FITS-v409', f'BKL046-DECam-{field}-FITS-v411')
    raw = replace_once(raw, '6d8c08739db6bba68bd66a632d29bbaa503db5f6e37edd4283942ce0ae1eb31f', PLAN)
    raw = replace_once(raw, 'a43a6a351e09f509e24354bd7f31b96b617df0f369f12c1082986bdf4ca41fcb', hdu_pin)
    raw = replace_once(raw, 'load(previous / "protocollo.json", PLAN)', 'load(previous.parent / "protocollo.json", PLAN)')
    raw = replace_once(raw, 'source["field"] == "NGC5128"', f'source["field"] == {field!r}')
    first, last = raw.index("    calibr = load("), raw.index("    OUTPUT.mkdir(")
    raw = raw[:first] + "    excluded = set()\n" + raw[last:]
    first, last = raw.index("    summary = {}"), raw.index("    receipt = ")
    raw = raw[:first] + """    cohorts_by_detector = {ccd: {sid: {**star["raw"], "pairedColor": star["raw"]["g"]-star["raw"]["r"]}
                                 for sid, star in accepted.items() if star["ccd"] == ccd}
                           for ccd in plan["detectors"]}
    folds = [evaluate_on_held_detector(cohorts_by_detector, ccd) for ccd in plan["detectors"]]
    summary = {"folds": folds, "foldsPassed": {model: sum(
        item.get("models", {}).get(model, {}).get("passes", False) for item in folds)
        for model in ("gOnly", "bothBands")},
        "status": "DESCRIPTIVE" if geometric_pass else "GEOMETRIC_ABSTENTION"}
""" + raw[last:]
    raw = replace_once(raw, "BKL046_NGC5128_G_ONLY_TRANSFER_RESULT_V1", "BKL046_DECAM_HELD_CCD_PROSPECTIVE_RESULT_V1")
    namespace = module(target, raw, directory)
    namespace["evaluate_on_held_detector"] = fold
    result = directory / ("riscontro.json" if mode == "capture" else "replica.json")
    namespace["main"](mode, str(result))
    if mode == "replay":
        assert (directory / "riscontro.json").read_bytes() == result.read_bytes()


def main(field, mode):
    plan = json.loads(checked(HERE / "protocollo.json", PLAN))
    assert field in plan["fields"] and mode in ("capture", "replay")
    directory = HERE / field
    directory.mkdir(exist_ok=True)
    pin = hdu(field, mode, directory, plan)
    measure(field, mode, directory, plan, pin)


if __name__ == "__main__":
    main(*sys.argv[1:])
