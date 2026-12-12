from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import runpy

HERE = Path(__file__).parent
ROOT = HERE.parent
CORE = ROOT / "BKL046-F656N-NGC6440-coorte-integrale-20261204"
CROSS = ROOT / "BKL046-F656N-campi-ripetuti-guida-20261204"
PRIOR_PLAN = "e1fc4791a614721231b4cabddac265b00dc5a22e989b72becc4e8e55ec0c3d84"
PRIOR_INTAKE = "7842465f67aa73062e140bf0a9c24016e7ca8df12f188fa59f1df144f44d0e43"
PRIOR_REPORT = "fe5f4c6eebd3df62e889c00c949b158daebfd53c725fce1064e5cf5914dda767"
CROSS_GEOMETRY = "85c8b6fc27fb4b7873292782d26ef063409d91dc0e26de1b0a1115935a3a2ea4"
CROSS_INTAKE = "60f0aac11bb24974daed1ed0b0519482131d227c8dcbf96159151199da4c6940"
FETCH_SHA = "7e6c97520772ad14b5fc9b16f93b1fd73b68edaa4cd08aa641edc080408cd060"


def checked(path, expected):
    data = path.read_bytes()
    if sha256(data).hexdigest() != expected:
        raise ValueError(f"Pin differs for {path.name}")
    return data


def write(path, obj):
    data = (json.dumps(obj, indent=2, sort_keys=True) + "\n").encode()
    with path.open("xb") as file:
        file.write(data)
    return sha256(data).hexdigest()


def main():
    geometry = json.loads(checked(CROSS / "riscontro.json", CROSS_GEOMETRY))
    old_intake = json.loads(checked(CROSS / "ingressi.json", CROSS_INTAKE))
    prior = json.loads(checked(CORE / "protocollo.json", PRIOR_PLAN))
    checked(CORE / "ingressi.json", PRIOR_INTAKE)
    checked(CORE / "riscontro.json", PRIOR_REPORT)
    helper = ROOT / "BKL046-F656N-HH399-due-chip-20261204/acquisisci-DQ.py"
    checked(helper, FETCH_SHA)
    tools = runpy.run_path(str(helper))
    fetch = tools["fetch"]
    fetch.__globals__["HERE"] = HERE
    rows = {key: value for key, value in geometry["exposures"].items()
            if value["dataset"] == "IDQE01020" and value["program"] == 15403}
    if len(rows) != 4 or {row["date"] for row in rows.values()} != {"2017-10-30"}:
        raise ValueError("Frozen cohort differs")
    prior_keys = sorted(set(prior["previous"] + prior["new"]))
    pairs = [[a, b] for a in prior_keys for b in sorted(rows)]
    if len(pairs) != 120:
        raise ValueError("Cross-program cohort differs")
    plan = {"firstProgram": 13410, "secondProgram": 15403, "crossProgramPairs": pairs,
            "priorPlanSha256": PRIOR_PLAN, "priorIntakeSha256": PRIOR_INTAKE,
            "priorReportSha256": PRIOR_REPORT, "crossGeometrySha256": CROSS_GEOMETRY,
            "reusedCrossIntakeSha256": CROSS_INTAKE, "gaiaSha256": prior["gaiaSha256"],
            "minimum": prior["minimum"]}
    pin = write(HERE / "protocollo.json", plan)
    reused = next(row for row in old_intake["files"] if row["root"] == "idqe01bjq")
    path = CROSS / reused["file"]
    if path.stat().st_size != reused["bytes"] or tools["digest"](path) != reused["sha256"]:
        raise ValueError("Archived cross-program image changed")
    with ThreadPoolExecutor(max_workers=3) as pool:
        fresh = list(pool.map(fetch, [(key, rows[key]) for key in sorted(rows) if key != reused["root"]]))
    print(write(HERE / "ingressi.json", {"protocolSha256": pin, "gaiaSha256": prior["gaiaSha256"],
                                        "archived": {"directory": CROSS.name, **reused}, "files": fresh}))


if __name__ == "__main__":
    main()