"""Bind the MUSE staged-input payload to project knowledge."""
import base64
import hashlib
import json
from pathlib import Path
import subprocess
import sys

REPO = "maininimassimo-bit/digital-stargate-manual"
HEAD = "8da786d40e25d96f11f3be5c29e5b498bbd70e98"
KNOWLEDGE = "docs/dsg-conoscenza-bkl046-bkl051-v68-20261206/conoscenza.json"


def pin(path, raw):
    blob = hashlib.sha1(f"blob {len(raw)}\0".encode() + raw).hexdigest()
    return dict(path=path, gitBlob=blob, length=len(raw), sha256=hashlib.sha256(raw).hexdigest())


def remote(path):
    item = json.loads(subprocess.check_output(
        ["gh", "api", f"repos/{REPO}/contents/{path}?ref={HEAD}"], timeout=20))
    raw = base64.b64decode(item["content"])
    record = pin(path, raw)
    if (item["path"], item["size"], item["sha"]) != (path, record["length"], record["gitBlob"]):
        raise ValueError(f"{path}: GitHub readback differs")
    return record, json.loads(raw)


def encoded(value):
    return (json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n").encode()


def main(directory):
    previous,knowledge=remote("docs/dsg-conoscenza-bkl046-bkl051-v67-20261206/conoscenza.json")
    assert previous["sha256"]=="b45e6844f229b3ceae03c00a06d959401bb3f1da964c77e2ad5dd10bea343102"
    matrix_pin,matrix=remote(knowledge["annexedClosureMatrix"]["path"])
    assert matrix_pin==knowledge["annexedClosureMatrix"]
    bounds,bound=remote("docs/project/bkl046-a826-payload-memoria-scipost-20261206/riscontro.json")
    assert bounds["sha256"]=="cc6a23ff6c61a7537096d33740487920ef7b4dba5f93d8483f2c80442ee50889"
    assert (len(matrix["families"]),len(matrix["openAxes"]),len(matrix["openOwnerCriteria"]),
            matrix["scientificClosures"],matrix["criteriaPromoted"])==(7,25,19,0,0)
    assert not knowledge["establishedScientificClosuresByTheseRecords"] and not knowledge["BKL051"]["canonicalAdmission"]
    assert bound["verifiedFitsHeadersOnly"] and not bound["measuredPeakRam"] and not bound["scientificClosure"]
    assert len(bound["poses"])==4 and len({r["stage"] for r in bound["poses"]})==4
    budgets=[]
    for pose in bound["poses"]:
        members=pose["members"]
        assert len(members)==len({m["name"] for m in members})==24
        assert all(m["columnBytes"]==28*m["rows"] for m in members)
        assert pose["fixedWidthColumnBytes"]==sum(m["columnBytes"] for m in members)
        assert pose["rows"]==sum(m["rows"] for m in members)
        budgets.append({k:pose[k] for k in ("stage","rows","fixedWidthColumnBytes")})
    knowledge["BKL046"]["a826ScipostFixedWidthInputPayload"]=dict(
        evidence=bounds,stagedPoses=budgets,verifiedHeaderCount=96,
        estimatedRuntimePeakRam=False,operationCompleted=False,scientificClosure=False)
    knowledge.update(schema="DSG_BKL046_BKL051_PUBLIC_KNOWLEDGE_V68",inputHeadCommit=HEAD,
                     evidence=[matrix_pin,previous,bounds])
    directory.mkdir()
    with (directory/"conoscenza.json").open("xb") as file:
        raw=encoded(knowledge)
        file.write(raw)
    print("conoscenza.json",hashlib.sha256(raw).hexdigest())


if __name__=="__main__":
    main(Path(sys.argv[1]))
