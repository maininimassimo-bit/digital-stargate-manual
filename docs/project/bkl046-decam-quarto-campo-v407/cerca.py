from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import sys


HERE = Path(__file__).parent
PLAN = "d2317492046ade013af0e0ae67ceb6a6de4e2347cbc340e23fe834d84dcd970d"


def checked(path, expected):
    data = path.read_bytes()
    if sha256(data).hexdigest() != expected:
        raise ValueError(f"Pin differs: {path.name}")
    return data


def main(mode, output):
    assert mode in ("capture", "replay")
    plan = json.loads(checked(HERE / "protocollo.json", PLAN))
    root = HERE.parent
    previous = root / "BKL046-DECam-coppie-campi-esterni-v403/cerca.py"
    source = {"__file__": str(HERE / "cerca.py"), "__name__": "frozen_v403_search"}
    exec(compile(checked(previous, plan["searchCodeSha256"]), str(previous), "exec"), source)
    catalogue = json.loads(checked(root / "BKL046-DECam-prospettica-pose-lunghe-v1/riscontro.json",
                                   plan["rCatalogueSha256"]))
    items = [(field, anchor["visit"], anchor) for field in plan["fields"]
             for anchor in catalogue["fields"][field]["candidatePairs"]]
    assert len(items) == 11 and len({visit for _, visit, _ in items}) == 11
    with ThreadPoolExecutor(max_workers=3) as pool:
        rows = list(pool.map(lambda item: source["find_pair"](item, plan, mode == "capture"), items))
    by_field = {}
    for field in plan["fields"]:
        candidates = [(row, candidate) for row in rows if row["field"] == field
                      for candidate in row["gCandidates"]
                      if candidate["separationSeconds"] <= 600
                      and candidate["sci"]["exposure"] == row["r"]["sci"]["exposure"]]
        candidates.sort(key=lambda pair: (pair[1]["separationSeconds"], pair[0]["rVisit"],
                                          pair[1]["visit"], pair[1]["version"]))
        by_date = {}
        for r, g in candidates:
            night = r["rVisit"][4:10]
            if g["visit"][4:10] != night:
                continue
            by_date.setdefault(night, {"rVisit": r["rVisit"], "gVisit": g["visit"],
                                       "gVersion": g["version"], "separationSeconds": g["separationSeconds"],
                                       "programme": g["sci"]["proposal"], "exptime": g["sci"]["exposure"]})
        by_field[field] = sorted(by_date.values(), key=lambda row: row["rVisit"])
    rank = sorted((name for name, visits in by_field.items() if visits),
                  key=lambda name: (-len(by_field[name]), min(x["separationSeconds"] for x in by_field[name]), name))
    result = {"schema": "BKL046_DECAM_FOURTH_FIELD_RESULT_V1", "planSha256": PLAN, "rows": rows,
              "perFieldSelected": by_field, "rank": rank, "selectedField": rank[0] if rank else None,
              "nativeStarted": False, "pixelsRead": False, "scientificClosures": 0}
    source["publish"](Path(output), source["canonical"](result))
    print(json.dumps({"rank": rank, "selected": by_field}), flush=True)


if __name__ == "__main__":
    main(*sys.argv[1:])
