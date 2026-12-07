"""Freeze and acquire a third ZTF field using public IRSA metadata alone."""
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
import csv
from hashlib import sha256
import json
from pathlib import Path
import sys

METADATA = "dbd9d1482e5f99f771172f4ac74cbe0018561c6d691d146758dc5d3b4672f244"
ACQUIRER = "7f1121b13a0e0f9a3f962ba874093b26267e67e97161c04931b16622b7b7f20b"
SIZE = 1800

def frozen(root):
    metadata = root / "metadati.csv"
    data = metadata.read_bytes()
    if sha256(data).hexdigest() != METADATA:
        raise ValueError("Changed metadata")
    groups = defaultdict(list)
    for row in csv.DictReader(data.decode("utf-8-sig").splitlines()):
        if (row["filtercode"] == "zr" and int(row["infobits"]) == 0 and
                row["imgtypecode"] == "o" and float(row["exptime"]) == 30 and 0 < float(row["seeing"]) <= 3.5):
            group = tuple(int(row[n]) for n in ("field", "ccdid", "qid"))
            if group[0] not in (282, 408):
                groups[group].append(row)
    group = min(groups, key=lambda g: (-len({r["filefracday"][:8] for r in groups[g]}), g))
    chosen = []
    for row in sorted(groups[group], key=lambda r: (float(r["obsjd"]), r["filefracday"])):
        if not chosen or float(row["obsjd"]) - float(chosen[-1]["obsjd"]) >= 14:
            chosen.append({key: row[key] for key in ("field", "ccdid", "qid", "filefracday", "obsjd", "ra", "dec",
                                                        "crval1", "crval2", "seeing")})
        if len(chosen) == 4:
            break
    if len(chosen) != 4:
        raise ValueError("Insufficient independent nights")
    return {"metadataSha256": METADATA, "field": "Cygnus", "instrumentGroup": group,
            "fitCutoutArcsec": SIZE, "center": [float(chosen[0][n]) for n in ("crval1", "crval2")],
            "nights": chosen, "selectionUsesPixelValues": False}

def encode(obj):
    return (json.dumps(obj, indent=2, allow_nan=False) + "\n").encode()

def main(root, known, runtime):
    sys.path.insert(0, str(runtime))
    plan = frozen(root)
    plan_path = root / "piano.json"
    payload = encode(plan)
    if plan_path.exists():
        if plan_path.read_bytes() != payload:
            raise ValueError("Changed frozen plan")
    else:
        with plan_path.open("xb") as file:
            file.write(payload)
    (root / "ritagli").mkdir(exist_ok=True)
    data = known.read_bytes()
    if sha256(data).hexdigest() != ACQUIRER:
        raise ValueError("Changed archive client")
    code = data.decode("utf-8-sig").split("def main(", 1)[0]
    code = code.replace("_zr_c08_o", "_zr_c{int(row['ccdid']):02d}_o")
    code = code.replace("_q1_{ROLES[role]}", "_q{row['qid']}_{ROLES[role]}")
    code = code.replace('(int(row["field"]),8,"ZTF_r",30)', '(int(row["field"]),int(row["ccdid"]),"ZTF_r",30)')
    code = code.replace('== (1,-32,0)', '== (int(row["qid"]),-32,0)')
    env = {}
    exec(compile(code, str(known), "exec"), env)
    env["CENTERS"] = {"Cygnus": ",".join(map(str, plan["center"]))}
    with ThreadPoolExecutor(max_workers=2) as pool:
        tasks = [(root, plan, row, role) for row in plan["nights"] for role in ("science", "mask")]
        entries = list(pool.map(lambda task: env["fetch"](*task), tasks))
    if len(entries) != 8 or any("sha256" not in entry for entry in entries):
        raise ValueError("One or more frozen archive objects unavailable")
    for start in range(0, len(entries), 2):
        one, two = entries[start:start+2]
        if one["header"] != two["header"] or one["role"] == two["role"]:
            raise ValueError("Science and DQ headers differ")
    with (root / "acquisizione.json").open("xb") as file:
        file.write(encode({"schema": "BKL046_ZTF_DIFFUSE_INDEPENDENT_ACQUISITION_V1",
                           "planSha256": sha256(payload).hexdigest(), "inputs": entries}))

if __name__ == "__main__":
    main(*(Path(x) for x in sys.argv[1:]))
