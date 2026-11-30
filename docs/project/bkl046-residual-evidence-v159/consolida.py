"""Verify both replay stages and archive the public input frames on H and K."""
from hashlib import file_digest, sha256
import json
from pathlib import Path
from shutil import copyfileobj
import sys
from zipfile import ZIP_STORED, ZipFile

root, previous, mirror = map(Path, sys.argv[1:])
archive_name = "BKL046-IC1805-MDW-maschera-fissa-v1.zip"
parent_name = "BKL046-IC1805-MDW-referencia-v1.zip"
parent_archive = "2005bf4c9bc90d013a14bcc195b1c1896b6e59064e43ec2ac22828da3611d603"
parent_knowledge = "ab3dfc2e73396439c45947776bfe56c0fca919c5e853a72e0b25f91354dc8332"
parent_ledger = "6787231d814a7542afc0d07a8de05ebb0ffe6b358bceaa0279c5f26c3aa8418a"


def digest(raw):
    return sha256(raw).hexdigest()


def digest_file(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def put(name, value):
    raw = (json.dumps(value,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
    path = root / name
    if not path.exists():
        with path.open("xb") as stream:
            stream.write(raw)
    assert path.read_bytes() == raw
    return digest(raw)


def main():
    for path in (previous/parent_name, mirror/parent_name):
        assert digest_file(path) == parent_archive
        with ZipFile(path) as archive:
            assert digest(archive.read("conoscenza-v158.json")) == parent_knowledge
            assert digest(archive.read("rendiconto-v158.json")) == parent_ledger
    knowledge_path = previous/"conoscenza-v158.json"
    ledger_path = previous/"rendiconto-v158.json"
    assert digest_file(knowledge_path) == parent_knowledge and digest_file(ledger_path) == parent_ledger
    base = json.loads(knowledge_path.read_bytes())
    ledger = json.loads(ledger_path.read_bytes())
    protocol = json.loads((root/"protocollo.json").read_bytes())
    assert digest_file(previous/"riepilogo.json") == protocol["mdwReport"]
    assert len(ledger["axes"]) == 25 and all(entry["open"] for entry in ledger["axes"])
    assert len(ledger["ownerCriteria"]) == 19 and ledger["scientificClosuresAdded"] == 0
    assert (root/"riepilogo.json").read_bytes() == (root/"replay/riepilogo.json").read_bytes()
    trace = json.loads((root/"riepilogo.json").read_bytes())
    assert trace["protocolSha256"] == digest_file(root/"protocollo.json")
    assert trace["independentOpticalFieldsForScience"] == 1
    assert trace["masks"] == dict(coveredCells=178,selectedCells=133)
    assert trace["scientificClosures"] == trace["nativeExecutions"] == 0
    assert len(trace["trials"]) == 504 and len(trace["summary"]) == 7
    pass_count = 0
    unresolved = 0
    for trial in trace["trials"]:
        for mode, measure in trial["measures"].items():
            if mode=="oracleDiagnostic" and measure["state"]=="LOW_SPATIAL_SUPPORT":
                unresolved += 1
                assert "models" not in measure
                continue
            assert measure["state"]=="MEASURED"
            for item in measure["models"].values():
                assert item["passed"]==(max(abs(item["relativeFluxError"]),item["relativeL2"])<=.05)
                assert item["passed"]==(mode=="oracleDiagnostic")
            if mode=="oracleDiagnostic":
                pass_count += 1
    assert (pass_count,unresolved)==(144,360)
    assert sum(abs(v["modes"]["mdwFixed"]["byMethod"]["plane"]["medianFluxError"]) <
               abs(v["modes"]["coverageOnly"]["byMethod"]["plane"]["medianFluxError"])
               for v in trace["summary"].values()) == 3
    result = digest_file(root/"riepilogo.json")
    keys = set(protocol["axes"])
    knowledge = put("conoscenza-v159.json", dict(
        schema="BKL046_KNOWLEDGE_ADDENDUM_V159", baseVersion=base["baseVersion"],
        baseDeliverySha256=base["baseDeliverySha256"], parentSha256=parent_knowledge,
        axes=sorted(keys), reportSha256=result, measuredMDWCells=178, maskedFitSupportCells=133,
        allEdgesGeometricallySupported=True, signalPreservationRetrospectivePasses=0, wholeFieldMaskQualified=False, scientificClosures=0, finalKnowledgeAccepted=False))
    for row in ledger["axes"]:
        if row["id"] in keys:
            row["additionalEvidenceV159"] = result
            row["nextScientificStepV159"] = "The broad mask has full geometric support but failed all seven held-out template profiles. Test physically matched tracers and native preservation controls."
    ledger.update(schema="BKL046_RESIDUAL_EVIDENCE_V159_ADDENDUM", previousLedgerSha256=parent_ledger,
                  knowledgeSha256=knowledge)
    put("rendiconto-v159.json", ledger)
    names = ("README.md","protocollo.json","misura.py","riepilogo.json","consolida.py",
             "conoscenza-v159.json","rendiconto-v159.json")
    files = {name:digest_file(root/name) for name in names}
    local = root/archive_name
    if not local.exists():
        with ZipFile(local,"x",ZIP_STORED) as archive:
            for name in files:
                archive.write(root/name, name)
    target = mirror/archive_name
    if not target.exists():
        with local.open("rb") as source, target.open("xb") as dest:
            copyfileobj(source,dest,1<<20)
    archive_sha = digest_file(local)
    assert digest_file(target) == archive_sha
    for path in (local,target):
        with ZipFile(path) as archive:
            assert archive.namelist() == list(files)
            for key,pin in files.items():
                with archive.open(key) as stream:
                    assert file_digest(stream,"sha256").hexdigest() == pin
    summary = dict(reportSha256=result, archiveSha256=archive_sha, files=len(files),
                   digitalTrials=504, HReadback=True, KHostedVolumeReadback=True,
                   byteIdenticalReplay=True, scientificClosures=0)
    put("custodia.json", summary)
    print(json.dumps(summary))


if __name__ == "__main__":
    main()
