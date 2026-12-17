"""Verify both replay stages and archive the public input frames on H and K."""
from hashlib import file_digest, sha256
import json
from pathlib import Path
from shutil import copyfileobj
import sys
from zipfile import ZIP_STORED, ZipFile

root, previous, mirror = map(Path, sys.argv[1:])
archive_name = "BKL046-IC1805-IGAPS-bordi-coppie-v1.zip"
parent_name = "BKL046-IC1805-maschera-IGAPS-v1.zip"
parent_archive = "140d3bfbb4703fba956fdc45798a18e7217334fbafcd8b7cda49dd64b3ef61df"
parent_knowledge = "87bda8fcf53388790d6f21b4bb9a174a575609622fcca2ab79f48d679727b7ad"
parent_ledger = "20e9503d192accba32ff74cf952c52696204530cb371446b8a3631c3f9d68941"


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
            assert digest(archive.read("conoscenza-v155.json")) == parent_knowledge
            assert digest(archive.read("rendiconto-v155.json")) == parent_ledger
    knowledge_path = previous/"conoscenza-v155.json"
    ledger_path = previous/"rendiconto-v155.json"
    assert digest_file(knowledge_path) == parent_knowledge and digest_file(ledger_path) == parent_ledger
    base = json.loads(knowledge_path.read_bytes())
    ledger = json.loads(ledger_path.read_bytes())
    protocol = json.loads((root/"protocollo.json").read_bytes())
    assert digest_file(previous/"riepilogo.json") == protocol["previousReport"]
    assert len(ledger["axes"]) == 25 and all(entry["open"] for entry in ledger["axes"])
    assert len(ledger["ownerCriteria"]) == 19 and ledger["scientificClosuresAdded"] == 0
    for name in ("selezione.json","riepilogo.json"):
        assert (root/name).read_bytes() == (root/"replay"/name).read_bytes()
    selection = json.loads((root/"selezione.json").read_bytes())
    trace = json.loads((root/"riepilogo.json").read_bytes())
    receipt = json.loads((root/"acquisizione.json").read_bytes())
    assert selection["protocolSha256"] == digest_file(root/"protocollo.json")
    assert trace["selectionSha256"] == receipt["selectionSha256"] == digest_file(root/"selezione.json")
    assert trace["receiptSha256"] == digest_file(root/"acquisizione.json")
    assert (trace["totalMeasured"], trace["newlyMeasured"], trace["frames"]) == (89, 34, 44)
    assert (trace["left"], trace["right"], trace["top"], trace["bottom"]) == (9, 14, 16, 17)
    assert not trace["adequateAllFourEdges"] and not selection["intensitiesRead"]
    assert selection["candidateUniverseLeft"] == 13 and selection["nonemptyPairs"] == 83
    assert sum(row["added"] for row in selection["selected"].values()) == 34
    for rank, row in selection["selected"].items():
        measured = trace["traces"][rank]
        assert measured["measured"] == row["cells"]
        assert {tuple(point) for point in row["cellsByCoordinate"]} == {
            (point["x"],point["y"]) for point in measured["cellsByCoordinate"]}
        assert all(point["pairedSites"] >= 40 for point in measured["cellsByCoordinate"])
    assert trace["scientificClosures"] == trace["nativeExecutions"] == 0
    result = digest_file(root/"riepilogo.json")
    keys = set(protocol["axes"])
    knowledge = put("conoscenza-v156.json", dict(
        schema="BKL046_KNOWLEDGE_ADDENDUM_V156", baseVersion=base["baseVersion"],
        baseDeliverySha256=base["baseDeliverySha256"], parentSha256=parent_knowledge,
        axes=sorted(keys), reportSha256=result, pairedCoverageCells=89, measuredLeftEdgeCells=9,
        wholeFieldMaskQualified=False, scientificClosures=0, finalKnowledgeAccepted=False))
    for row in ledger["axes"]:
        if row["id"] in keys:
            row["additionalEvidenceV156"] = result
            row["nextScientificStepV156"] = "Seek additional independent paired coverage at the left edge before qualifying the whole-field mask."
    ledger.update(schema="BKL046_RESIDUAL_EVIDENCE_V156_ADDENDUM", previousLedgerSha256=parent_ledger,
                  knowledgeSha256=knowledge)
    put("rendiconto-v156.json", ledger)
    names = ("README.md","protocollo.json","seleziona.py","selezione.json","acquisisci.py",
             "acquisizione.json","misura.py","riepilogo.json","consolida.py","conoscenza-v156.json",
             "rendiconto-v156.json")
    assets = {"fotogrammi/"+row["file"]:row["sha256"] for row in receipt["frames"]}
    assert len(assets) == 44
    files = {name:digest_file(root/name) for name in names}
    files.update(assets)
    assert all(digest_file(root/name) == pin for name,pin in assets.items())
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
                   frames=44, HReadback=True, KHostedVolumeReadback=True,
                   byteIdenticalSelectionAndIntensityReplay=True, scientificClosures=0)
    put("custodia.json", summary)
    print(json.dumps(summary))


if __name__ == "__main__":
    main()
