"""Reconcile the M20 aperture sensitivity result with the unchanged residual ledger."""
import base64
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha1, sha256
import json
from pathlib import Path
import subprocess
import sys
from zipfile import ZipFile


REPO = "maininimassimo-bit/digital-stargate-manual"
PARENT = "9e9ebc46581699069ca49c68d61631e522bc8851"
M20 = "ea0c8a2229466f9897ac31fa671ee912d7802b14"
PREVIOUS_DIR = "docs/project/bkl046-rendiconto-v389/finali/"
M20_DIR = "docs/architecture/evidence/bkl046-m20-lvm-aperture-influence-20261209/"
PREVIOUS_ARCHIVE = ("BKL046-Rendiconto-v389-Covarianza-e-Spettroscopia-20261209.zip",
                    "6916af62a893d0e7c4895443661c4d1feed4d1e1e687eafb004569e3d14c449a")
M20_ARCHIVE = ("BKL046-M20-LVM-Influenza-Aperture-20261209.zip",
               "6254f9b3a9cd68a7949abc8a9b4dce001a27c1281eb099532092b61ac5ded8b0")
H = Path("U:/coordinatore-r4-bkl046")
K = Path("O:/BKL046-archivi-ricollocati-K-20261201")


def gh(path):
    completed = subprocess.run(["gh", "api", f"repos/{REPO}/{path}"], check=True, capture_output=True, timeout=30)
    return json.loads(completed.stdout)


def sha(raw):
    return sha256(raw).hexdigest()


def encode(obj):
    return (json.dumps(obj, sort_keys=True, indent=2, ensure_ascii=False, allow_nan=False) + "\n").encode()


def fetch(job):
    commit, leaf, archive, name = job
    response = gh(f"contents/{leaf}?ref={commit}")
    source = response if response.get("content") else gh(f"git/blobs/{response['sha']}")
    raw = base64.b64decode("".join(source["content"].split()), validate=True)
    git = sha1(f"blob {len(raw)}\0".encode() + raw).hexdigest()
    assert response["path"] == leaf and response["sha"] == git and response["size"] == len(raw), leaf
    filename, pin = archive
    for volume in (H,K):
        local = volume / filename
        assert sha(local.read_bytes()) == pin, local
        with ZipFile(local) as zipped:
            items = [member for member in zipped.namelist() if Path(member).name == name]
            assert items and all(zipped.read(item) == raw for item in items), leaf
    return name,raw,dict(commit=commit,path=leaf,archive=filename,archiveSha256=pin,sha256=sha(raw),gitBlob=git)


def main(output):
    chain = gh(f"compare/{PARENT}...{M20}")
    assert chain["status"] == "ahead" and chain["merge_base_commit"]["sha"] == PARENT
    jobs = [(PARENT,PREVIOUS_DIR+name,PREVIOUS_ARCHIVE,name)
            for name in ("conoscenza-v389.json","rendiconto-v389.json")]
    jobs += [(M20,M20_DIR+name,M20_ARCHIVE,name) for name in ("README.md","verifica.py","riscontro.json")]
    with ThreadPoolExecutor(max_workers=5) as pool:
        rows = list(pool.map(fetch,jobs))
    items = {name:raw for name,raw,_ in rows}
    previous_k = items["conoscenza-v389.json"]
    previous_r = items["rendiconto-v389.json"]
    k,r = json.loads(previous_k),json.loads(previous_r)
    assert sha(previous_k) == "9092837c66f6cbb63fc138a5df9ef4ddda9c2cd7f14efd9bc41725666d96233d"
    assert sha(previous_r) == "ee45d21dae424ed103253f1b625a4590923889c612c90e5a648c10aa093008d9"
    assert r["knowledgeSha256"] == sha(previous_k)
    assert r["coverage"] == dict(criteria=14521,ownerCriteriaOpen=19,requirements=4920,
                               scientificAxesOpen=25,scientificClosures=0,scientificFamiliesOpen=7)
    assert not k["finalKnowledgeAccepted"] and not r["finalKnowledgeAccepted"] and not r["completeGithubTransferVerified"]
    assert len(r["axes"]) == 25 and all(row["open"] for row in r["axes"])
    study = json.loads(items["riscontro.json"])
    assert study["apertures"] == 53 and study["baselineReproduced"] and study["sourceExposure"] == 15922
    assert not (study["absoluteCalibrationAccepted"] or study["nativeTrial"] or study["scientificClosure"])
    folds = study["folds"]
    assert [row["quadrant"] for row in folds] == [[-1,1],[1,1]]
    for fold in folds:
        for model in fold["models"].values():
            assert model["individualDeletions"] == fold["train"]+fold["test"]
            assert min(model["omitTrainOne"]+model["omitTestOne"]) > 0
    evidence = dict(sources=[row for _,_,row in rows], parentKnowledgeCommit=PARENT,
                    scienceCommit=M20, parentIsAncestor=True, verifiedFiles=5, matchedArchiveCopies=2,
                    m20ApertureSensitivity=study, scientificClosure=False)
    note = ("Adding LVM line flux to r and i improves holdout RMSE after each single-aperture deletion "
            "in both estimable quadrants. Gain magnitude is sensitive to individual apertures, particularly "
            "in the northwest quadrant. Two quadrants remain unassessed. Absolute calibration, transfer "
            "to independent exposures and native verification are open.")
    axes = [dict(row,additionalEvidenceV390=dict(note=note,statusChanged=False))
            if row["id"] == "FILTER_COLOR/4" else row for row in r["axes"]]
    assert sum("additionalEvidenceV390" in row for row in axes) == 1
    updated = encode(dict(k,schema="BKL046_KNOWLEDGE_INCREMENT_V390",baseVersion=389,
                          parentSha256=sha(previous_k),incrementV390=evidence))
    ledger = encode(dict(r,schema="BKL046_RESIDUAL_LEDGER_V390",previousLedgerSha256=sha(previous_r),
                         knowledgeSha256=sha(updated),axes=axes,reconciliationV390=evidence))
    output.mkdir()
    (output / "conoscenza-v390.json").write_bytes(updated)
    (output / "rendiconto-v390.json").write_bytes(ledger)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
