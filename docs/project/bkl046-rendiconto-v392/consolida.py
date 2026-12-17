"""Reconcile five verified M20 studies into the BKL-046 knowledge ledger."""
import base64
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha1, sha256
import json
from pathlib import Path
import subprocess
import sys
from zipfile import ZipFile


REPO = "maininimassimo-bit/digital-stargate-manual"
H = Path("U:/coordinatore-r4-bkl046")
K = Path("O:/BKL046-archivi-ricollocati-K-20261201")
PARENT = "d8ad3b6b70c637d7f62b785c8212d02c929e0143"
PARENT_ARCHIVE = ("BKL046-Rendiconto-v391-Copertura-MARS-M20-20261209.zip",
                  "b7078449e7b4dbecb83d090c3bd2bb50e8779e6a20074eea48f4596b3f66a9c0")
STUDIES = {
    "museCohort": ("f4f378f96dd0255f1d9249e9cb21c1d61e2ead8b",
                   "bkl046-m20-muse-aperture-20261209",
                   "BKL046-M20-MUSE-Aperture-20261209.zip",
                   "6031395fa0da02793a87b7287fb4e9b0e5a32d04c9dab2e66646c72a8d7c7e4a"),
    "integratedFootprint": ("6e3f04059ee342b482dc5fee86a50a664aefef83",
                            "bkl046-m20-lvm-sensibilita-perimetro-20261209",
                            "BKL046-M20-LVM-Sensibilita-Perimetro-20261209.zip",
                            "107d810a77bdfe992a30d934d0ae26e5f9abcfcd8cc05926d79469de0aa499d1"),
    "fiberComparison": ("6e870193cec430d5aa536b408d231b8033f41c0a",
                        "bkl046-m20-muse-soda-fibra1658-20261209",
                        "BKL046-M20-MUSE-SODA-Fibra1658-20261209.zip",
                        "d4d48c8a7ccf74f59981882d32044ceacbd1a3e3b8353e1309b49ac4ebde3530"),
    "centeredHoldout": ("413eb0d3e00dc6cdac5c08b7ff0f076fb95bc9df",
                        "bkl046-m20-lvm-ricentraggio-holdout-20261209",
                        "BKL046-M20-LVM-Ricentraggio-Holdout-20261209.zip",
                        "1b83db6800eeaf7c5fa276ab5d5f61312fda8fc1187cb6ff57e10f5b20d7ab6a"),
    "fiberGeometry": ("a3fb8b3e8e820ac73a348794055d91a96bdae03d",
                      "bkl046-m20-muse-sensibilita-apertura1658-20261209",
                      "BKL046-M20-MUSE-Sensibilita-Apertura1658-20261209.zip",
                      "b497d9d498a9fb004818e98a8a4bd2bffdca650459803ab8c2b441ea47b80001"),
}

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




def check_study(task):
    label,(commit,location,archive,pin) = task
    chain = gh(f"compare/{PARENT}...{commit}")
    assert chain["status"] == "ahead" and chain["merge_base_commit"]["sha"] == PARENT
    leaf = f"docs/project/{location}/riscontro.json"
    _, raw, provenance = fetch((commit,leaf,(archive,pin),"riscontro.json"))
    return label,json.loads(raw),provenance


def outcome(results):
    footprint = results["museCohort"]
    assert footprint["cohortApertures"] == 53 and len(footprint["candidates"]) == 15
    assert footprint["fullApertures"] == 1 and footprint["possibleApertures"] == 6
    assert not footprint["pixelCoverageMeasured"]
    integrated = results["integratedFootprint"]
    assert integrated["matchedFiberPool"] == 1630 and integrated["regions"] == 151
    n = integrated["summaries"]["nitrogenToHalpha"]
    assert n["direct"]["straddlesPaper"] and not n["pmkel"]["straddlesPaper"]
    fiber = results["fiberComparison"]
    muse, = [row for row in fiber["muse"] if row["radiusArcsec"] == 17.65]
    assert fiber["fiber"] == 1658 and muse["coverage"] == 1 and not fiber["psfMatched"]
    centered = results["centeredHoldout"]
    assert centered["apertures"] == 53 and centered["baselineReproduced"]
    assert [row["quadrant"] for row in centered["folds"]] == [[-1,1],[1,1]]
    for row in centered["folds"]:
        assert min(row["reductions"].values()) > 0
        assert min(min(bounds) for bounds in row["centeredSingleDeletionSensitivity"].values()) > 0
    geometry = results["fiberGeometry"]
    assert geometry["tested"] == 75 and geometry["nominalReproduced"] and not geometry["psfMeasured"]
    assert all(row["closestToLvm"] > .059 for row in geometry["summary"].values())
    assert all(not study["scientificClosure"] for study in results.values())
    return dict(museAvailableCubes=15, cohortApertures=53, fullyCoveredMUSEApertures=1,
                possibleMUSEApertures=6, integratedGeometrySensitivity=n,
                integratedJointMinimax=integrated["jointMinimax"], fiber=1658,
                fiberRatios=dict(muse=muse["nii6583ToHalpha"],lvm=fiber["lvm"]["nii6583ToHalpha"]),
                centeredHoldoutFolds=centered["folds"], localGeometrySensitivity=geometry["summary"],
                independentlyValidatedField=False, absoluteCalibrationAccepted=False,
                scientificClosure=False)


def main(output):
    parent_names = ("conoscenza-v391.json","rendiconto-v391.json")
    jobs = [(PARENT,"docs/project/bkl046-rendiconto-v391/finali/"+name,PARENT_ARCHIVE,name)
            for name in parent_names]
    with ThreadPoolExecutor(max_workers=7) as pool:
        parent = list(pool.map(fetch,jobs))
        studies = list(pool.map(check_study,STUDIES.items()))
    (_,knowledge_raw,_),(_,ledger_raw,_) = parent
    assert sha(knowledge_raw) == "6c81392f61fe0727bceaf50d785dfb5f9350c9dca1945f23ed36dcc904ed5fc9"
    assert sha(ledger_raw) == "b986af341de271ec2216c4f6e2b0ed28910b9cf0be89b1a6749b714fbf4a3dd4"
    knowledge,ledger = json.loads(knowledge_raw),json.loads(ledger_raw)
    assert ledger["knowledgeSha256"] == sha(knowledge_raw)
    assert ledger["coverage"] == dict(criteria=14521,ownerCriteriaOpen=19,requirements=4920,
                                      scientificAxesOpen=25,scientificClosures=0,scientificFamiliesOpen=7)
    assert not knowledge["finalKnowledgeAccepted"] and not ledger["completeGithubTransferVerified"]
    explanation = ("Centered LVM line extraction preserves the M20 held-out gains in two quadrants. "
                   "MUSE supplies one independent aperture with a persistent line-ratio difference. "
                   "Geometry trials and integrated footprint sensitivity bound the tested effects. "
                   "The field-wide independent comparison, absolute calibration and native acceptance remain open.")
    axes = [dict(row,additionalEvidenceV392=dict(note=explanation,statusChanged=False))
            if row["id"] == "FILTER_COLOR/4" else row for row in ledger["axes"]]
    assert len(axes) == 25 and all(row["open"] for row in axes)
    assert sum("additionalEvidenceV392" in row for row in axes) == 1
    evidence = dict(parentKnowledgeCommit=PARENT, verifiedFiles=7, matchedArchiveCopies=2,
                    predecessor=[row for _,_,row in parent],
                    sources={label:row for label,_,row in studies},
                    outcome=outcome({label:result for label,result,_ in studies}))
    next_knowledge = encode(dict(knowledge,schema="BKL046_KNOWLEDGE_INCREMENT_V392",baseVersion=391,
                                 parentSha256=sha(knowledge_raw),incrementV392=evidence))
    next_ledger = encode(dict(ledger,schema="BKL046_RESIDUAL_LEDGER_V392",previousLedgerSha256=sha(ledger_raw),
                              knowledgeSha256=sha(next_knowledge),axes=axes,reconciliationV392=evidence))
    output.mkdir()
    (output / "conoscenza-v392.json").write_bytes(next_knowledge)
    (output / "rendiconto-v392.json").write_bytes(next_ledger)


if __name__ == "__main__":
    main(Path(sys.argv[1]))

