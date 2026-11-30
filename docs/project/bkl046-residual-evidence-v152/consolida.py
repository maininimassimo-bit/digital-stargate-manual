"""Package the evidence for the scoped off-host reconstruction."""
from hashlib import sha256
import json
from pathlib import Path
from subprocess import run
import sys
from zipfile import ZIP_DEFLATED, ZipFile

root, previous, mirror = map(Path, sys.argv[1:])
parent_knowledge = "64f8c8adec1a2ba3905fe57a8b5fcd309a28f079fca5d3f7f6860b693511c700"
parent_ledger = "4537c2d1b6fcdd69fbff6b1e27fbb45b46ae9b5c4b7103641ff07f9e9ecce2d6"
parent_archive = "a6919b9aee76db522e327f7035d11ccf7871fbcbdfc222b3813d498e2efc518f"
parent_name = "BKL046-IA-unita-provenienza-LMC-v1.zip"
name = "BKL046-consegna-pubblica-replay-v1.zip"


def digest(raw):
    return sha256(raw).hexdigest()


def load(path, expected=None):
    raw = path.read_bytes()
    if expected is not None:
        assert digest(raw) == expected, path
    return json.loads(raw)


def write_new(path, raw):
    if not path.exists():
        with path.open("xb") as stream:
            stream.write(raw)
    assert path.read_bytes() == raw


def put(filename, value):
    raw = (json.dumps(value, indent=2, sort_keys=True, allow_nan=False) + "\n").encode()
    write_new(root / filename, raw)
    return digest(raw)


def main():
    for location in (previous / parent_name, mirror / parent_name):
        assert digest(location.read_bytes()) == parent_archive
        with ZipFile(location) as archive:
            assert digest(archive.read("conoscenza-v151.json")) == parent_knowledge
            assert digest(archive.read("rendiconto-v151.json")) == parent_ledger
    base = load(previous / "conoscenza-v151.json", parent_knowledge)
    ledger = load(previous / "rendiconto-v151.json", parent_ledger)
    assert len(ledger["axes"]) == 25 and all(axis["open"] for axis in ledger["axes"])
    assert len(ledger["ownerCriteria"]) == 19 and ledger["scientificClosuresAdded"] == 0
    protocol_path = root / "protocollo.json"
    protocol = load(protocol_path)
    staged = root / "da-github"
    github = load(staged / "rilettura-pubblica.json")
    source = load(staged / "rilettura-sorgenti.json")
    assert not (github["restrictedArchiveTransferVerified"] or source["restrictedArchiveTransferVerified"])
    assert github["anchor"] == protocol["anchor"] and github["signedAncestry"] == protocol["parents"]
    assert github["githubOnlyV151Replay"] and source["exactReplay"] and source["exitCode"] == 0
    assert (github["ledgerLinksVerified"], github["knowledgeLinksVerified"]) == (3, 3)
    assert len(github["verifiedGitHubObjects"]) == 26
    for asset in github["verifiedGitHubObjects"]:
        body = (staged / asset["localPath"]).read_bytes()
        assert len(body) == asset["bytes"] and digest(body) == asset["sha256"]
    assert source["verifiedOriginalAssets"] == len(source["assets"]) == 16
    assert all(x["expectedSHA256"] == x["observedSHA256"] and x["expectedBytes"] == x["observedBytes"]
               and x["status"] == "MATCHED" for x in source["assets"])
    second = staged / "replay-v151-crosscheck.json"
    if not second.exists():
        folder = staged / protocol["latestFolder"]
        run([sys.executable,"-I","-S","-B",str(folder/"misura.py"),str(folder),str(staged),str(second)], check=True)
    assert second.read_bytes() == (staged/"replay-v151.json").read_bytes()
    assert digest(second.read_bytes()) == github["reportSha256"]
    assert digest((staged/"replay-v150.json").read_bytes()) == source["reportSha256"]
    report_sha = put("riepilogo.json", dict(
        schema=protocol["schema"], anchor=github["anchor"], repositoryPublic=True,
        protocolSha256=digest(protocol_path.read_bytes()), gitObjectsVerified=26, signedAncestorLinks=3,
        knowledgeLinksVerified=3, ledgerLinksVerified=3, publicScientificSourceAssetsVerified=16,
        gitOnlyV151ReplaySha256=github["reportSha256"], publicSourcesV150ReplaySha256=source["reportSha256"],
        githubReceiptSha256=digest((staged/"rilettura-pubblica.json").read_bytes()),
        sourceReceiptSha256=digest((staged/"rilettura-sorgenti.json").read_bytes()),
        scientificClosures=0, restrictedArchiveTransferVerified=False))
    keys = set(protocol["axes"])
    knowledge = put("conoscenza-v152.json", dict(
        schema="BKL046_KNOWLEDGE_ADDENDUM_V152", baseVersion=base["baseVersion"],
        baseDeliverySha256=base["baseDeliverySha256"], parentSha256=parent_knowledge,
        axes=sorted(keys), reportSha256=report_sha, publicSubsetReconstructed=True,
        operationalAdmissionsChanged=False, scientificClosures=0, finalKnowledgeAccepted=False))
    for axis in ledger["axes"]:
        if axis["id"] in keys:
            axis["additionalEvidenceV152"] = report_sha
    ids = {"OWNER_FINAL_COMPLETE_GITHUB_TRANSFER_02", "OWNER_FINAL_COMPLETE_GITHUB_TRANSFER_05",
           "OWNER_FINAL_COMPLETE_GITHUB_TRANSFER_08", "OWNER_FINAL_COMPLETE_GITHUB_TRANSFER_09"}
    assert len([entry for entry in ledger["ownerCriteria"] if entry["id"] in ids]) == len(ids)
    for entry in ledger["ownerCriteria"]:
        if entry["id"] in ids:
            entry["additionalEvidenceV152"] = [report_sha]
            entry["scopeV152"] = "Fresh public-subset reconstruction, two exact replays, full transfer remains to verify."
    ledger.update(schema="BKL046_RESIDUAL_EVIDENCE_V152_ADDENDUM", previousLedgerSha256=parent_ledger,
                  knowledgeSha256=knowledge)
    put("rendiconto-v152.json", ledger)
    for receipt in ("rilettura-pubblica.json", "rilettura-sorgenti.json"):
        write_new(root / receipt, (staged / receipt).read_bytes())
    filenames = ("README.md", "protocollo.json", "ripristina.py", "sorgenti.py", "consolida.py",
                 "riepilogo.json", "conoscenza-v152.json", "rendiconto-v152.json",
                 "rilettura-pubblica.json", "rilettura-sorgenti.json")
    files = {key: (root / key).read_bytes() for key in filenames}
    files.update({"recuperati/"+a["localPath"]: (staged/a["localPath"]).read_bytes()
                  for a in github["verifiedGitHubObjects"]})
    for key in ("replay-v150.json", "replay-v151.json"):
        files[key] = (staged / key).read_bytes()
    target = root / name
    if not target.exists():
        with ZipFile(target, "x", ZIP_DEFLATED) as archive:
            for key, raw in files.items():
                archive.writestr(key, raw)
    raw = target.read_bytes()
    write_new(mirror / name, raw)
    for path in (target, mirror / name):
        with ZipFile(path) as archive:
            assert archive.namelist() == list(files) and all(archive.read(k) == v for k, v in files.items())
    receipt = dict(reportSha256=report_sha, archiveSha256=digest(raw), files=len(files),
                   HReadback=True, KHostedVolumeReadback=True, restrictedArchiveTransferVerified=False)
    put("custodia.json", receipt)
    print(json.dumps(receipt))


if __name__ == "__main__":
    main()
