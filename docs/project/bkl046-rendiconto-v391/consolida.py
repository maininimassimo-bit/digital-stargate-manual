"""Reconcile the MARS DR2 coverage decision into the BKL-046 knowledge ledger."""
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
PARENT = "fc01d65e544ec9af33cd434936b5d1cccbae5829"
MARS = "46c726678556485d2baac74397a4ea6b1f1c9237"
PARENT_ARCHIVE = ("BKL046-Rendiconto-v390-Influenza-Aperture-M20-20261209.zip",
                  "1af44e4330f5b5d15bcf24ac6106aaa0dbbe25c3a3fda80290630e2ca3ad12c6")
MARS_ARCHIVE = ("BKL046-MARS-DR2-Copertura-Pubblicata-M20-20261209.zip",
                "5b50cbaeaeb6d64e982fa1eb34b88e69905d42a3674a128d08523b3b88c12853")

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
    chain = gh(f"compare/{PARENT}...{MARS}")
    assert chain["status"] == "ahead" and chain["merge_base_commit"]["sha"] == PARENT
    knowledge_name = "conoscenza-v390.json"
    ledger_name = "rendiconto-v390.json"
    scope_parent = "docs/project/bkl046-rendiconto-v390/finali/"
    scope_mars = "docs/project/bkl046-mars-dr2-copertura-pubblicata-m20-20261209/"
    jobs = [(PARENT, scope_parent + name, PARENT_ARCHIVE, name)
            for name in (knowledge_name, ledger_name)]
    jobs += [(MARS, scope_mars + name, MARS_ARCHIVE, name)
             for name in ("README.md", "riscontro.json")]
    with ThreadPoolExecutor(max_workers=4) as pool:
        rows = list(pool.map(fetch, jobs))
    items = {name: raw for name, raw, _ in rows}
    previous_k, previous_r = items[knowledge_name], items[ledger_name]
    knowledge, ledger = json.loads(previous_k), json.loads(previous_r)
    assert sha(previous_k) == "77477ae13aa9ec73d47928e5517eb2d070f5ffa3cdfc753a64814c165348300c"
    assert sha(previous_r) == "be34a960f50b39013a99b0abe2f7b5e8cd10d8ebe4980db4b352c8fee02b5279"
    assert ledger["knowledgeSha256"] == sha(previous_k)
    assert ledger["coverage"] == dict(criteria=14521, ownerCriteriaOpen=19, requirements=4920,
                                      scientificAxesOpen=25, scientificClosures=0, scientificFamiliesOpen=7)
    assert not knowledge["finalKnowledgeAccepted"] and not ledger["completeGithubTransferVerified"]
    study = json.loads(items["riscontro.json"])
    assert study["publishedSouthernDeclinationDeg"] == -15
    assert study["fieldDeclinationUpperBoundDeg"] < -22.79
    assert study["gapFromPublishedSouthernDeclinationDeg"] > 7.79
    assert study["installedFootprints"] == 363 and study["minimumInstalledFootprintGapLowerBoundDeg"] > 2.35
    assert study["nativeExecutions"] == study["scientificClosures"] == 0
    assert not study["distributionVariantsVerified"]
    note = ("Published MARS DR2 extent and measured installed footprints exclude the catalog-centred M20 field. "
            "Use the separately documented VPHAS+ and SDSS LVM evidence in the M20 branch. "
            "Keep the MARS Orion positive control subject to native admission and preserve the unresolved "
            "cross-band and photometric acceptance criteria.")
    axes = [dict(row, additionalEvidenceV391=dict(note=note, statusChanged=False))
            if row["id"] == "FILTER_COLOR/4" else row for row in ledger["axes"]]
    assert len(axes) == 25 and all(row["open"] for row in axes)
    assert sum("additionalEvidenceV391" in row for row in axes) == 1
    evidence = dict(sources=[row for _, _, row in rows], parentKnowledgeCommit=PARENT,
                    coverageCommit=MARS, verifiedFiles=4, matchedArchiveCopies=2,
                    m20MarsCoverage=study, scientificClosure=False)
    updated = encode(dict(knowledge, schema="BKL046_KNOWLEDGE_INCREMENT_V391",
                          baseVersion=390, parentSha256=sha(previous_k), incrementV391=evidence))
    updated_ledger = encode(dict(ledger, schema="BKL046_RESIDUAL_LEDGER_V391",
                                 previousLedgerSha256=sha(previous_r), knowledgeSha256=sha(updated),
                                 axes=axes, reconciliationV391=evidence))
    output.mkdir()
    (output / "conoscenza-v391.json").write_bytes(updated)
    (output / "rendiconto-v391.json").write_bytes(updated_ledger)


if __name__ == "__main__":
    main(Path(sys.argv[1]))

