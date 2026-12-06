"""Acquire the fixed M20 exposures at the larger declared footprint."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys

PLAN = "9422952a2c0294e89d41ab314014a5947218a6d06ffd029686d58a63e859e4e6"
ENGINE = "7f1121b13a0e0f9a3f962ba874093b26267e67e97161c04931b16622b7b7f20b"


def run(root, folder, output):
    base = root/"BKL046-MARS-ZTF-notti-indipendenti-20261206"/"acquisisci-notti.py"
    assert sha256(base.read_bytes()).hexdigest() == ENGINE
    engine = runpy.run_path(str(base))
    data = (folder/"piano.json").read_bytes()
    assert sha256(data).hexdigest() == PLAN
    plan = json.loads(data)
    field, = plan["fields"]
    assert field["field"] == "M20" and field["fitCutoutArcsec"] == 1800 and len(field["pairs"]) == 2
    (folder/"ritagli").mkdir(exist_ok=True)
    jobs = [(folder,field,row,role) for pair in field["pairs"] for row in pair for role in engine["ROLES"]]
    with ThreadPoolExecutor(2) as pool:
        items = list(pool.map(lambda item:engine["fetch"](*item),jobs))
    ids = {i["referenceId"] for i in items}
    assert len(items) == 8 and len(ids) == 4
    exposures = []
    for id_ in sorted(ids):
        science,mask = [r for r in items if r["referenceId"]==id_]
        if all("sha256" in i for i in (science,mask)):
            assert science["header"] == mask["header"]
            assert science["role"] == "science" and mask["role"] == "mask"
            exposures.append(id_)
    with output.open("x", encoding="utf-8", newline="\n") as f:
        json.dump({"schema":"BKL046_M20_FIXED_PAIRS_FOOTPRINT_DOWNLOAD_V1","planSha256":PLAN,
                   "acquisitionEngineSha256":ENGINE,"completeExposures":exposures,"inputs":items},f,indent=2)
        f.write("\n")


if __name__ == "__main__":
    run(*map(Path,sys.argv[1:]))
