"""Verify both replay stages and archive the public input frames on H and K."""
from hashlib import file_digest, sha256
import json
from pathlib import Path
from shutil import copyfileobj
import sys
from zipfile import ZIP_STORED, ZipFile

root, previous, mirror = map(Path, sys.argv[1:])
archive_name = "BKL046-IC1805-IGAPS-bordo-sinistro-v1.zip"
parent_name = "BKL046-IC1805-IGAPS-bordi-coppie-v1.zip"
parent_archive = "19dcfcd0aae54c5ceaf3b176bd4db054f40f3accc26ff03196a24f7b0041e9fc"
parent_knowledge = "fabc94cd633a6ac745e10e95bd531332b47266cc20e642326a553396724a0c54"
parent_ledger = "6a2f938e3b1448105e443acf13399e5df349a04acfc95e05cd232534c302c546"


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
            assert digest(archive.read("conoscenza-v156.json")) == parent_knowledge
            assert digest(archive.read("rendiconto-v156.json")) == parent_ledger
    knowledge_path = previous/"conoscenza-v156.json"
    ledger_path = previous/"rendiconto-v156.json"
    assert digest_file(knowledge_path) == parent_knowledge and digest_file(ledger_path) == parent_ledger
    base = json.loads(knowledge_path.read_bytes())
    ledger = json.loads(ledger_path.read_bytes())
    protocol = json.loads((root/"protocollo.json").read_bytes())
    assert digest_file(previous/"riepilogo.json") == protocol["v156Result"]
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
    assert (trace["totalMeasured"], trace["newlyMeasured"], trace["frames"]) == (93, 4, 30)
    assert (trace["left"], trace["right"], trace["top"], trace["bottom"]) == (13, 14, 17, 19)
    assert trace["adequateAllFourEdges"] and not selection["intensitiesRead"]
    assert selection["maxLeftWithAnySelectedPair"] == selection["leftWithSharedRuns"] == 13
    assert selection["candidatesWithNewLeft"] == 0 and selection["upperBoundLeftWithoutOldRuns"] == 9
    assert selection["strictSelection"] == {} and selection["additionalUniqueRunsWithSharing"] == 6
    assert len(selection["selected"]) == 4
    assert sum(row["addedLeft"] for row in selection["selected"].values()) == 4
    for rank, row in selection["selected"].items():
        measured = trace["traces"][rank]
        assert measured["measured"] == row["cells"]
        assert {tuple(point) for point in row["cellsByCoordinate"]} == {
            (point["x"],point["y"]) for point in measured["cellsByCoordinate"]}
        assert all(point["pairedSites"] >= 40 for point in measured["cellsByCoordinate"])
    mask = trace["maskSensitivity"]
    assert mask["anyView"] == dict(total=59,edges=dict(left=6,right=10,top=8,bottom=13),sufficient=False)
    assert mask["bothViewsWithinPair"] == dict(total=68,edges=dict(left=7,right=12,top=13,bottom=13),sufficient=False)
    assert trace["scientificClosures"] == trace["nativeExecutions"] == 0
    result = digest_file(root/"riepilogo.json")
    keys = set(protocol["axes"])
    knowledge = put("conoscenza-v157.json", dict(
        schema="BKL046_KNOWLEDGE_ADDENDUM_V157", baseVersion=base["baseVersion"],
        baseDeliverySha256=base["baseDeliverySha256"], parentSha256=parent_knowledge,
        axes=sorted(keys), reportSha256=result, pairedCoverageCells=93, measuredLeftEdgeCells=13,
        maskedLeftEdgeCells=[6,7], noAdditionalPairWithoutRunReuse=True,
        wholeFieldMaskQualified=False, scientificClosures=0, finalKnowledgeAccepted=False))
    for row in ledger["axes"]:
        if row["id"] in keys:
            row["additionalEvidenceV157"] = result
            row["nextScientificStepV157"] = "Current matched IGAPS inventory reaches 13 left-edge cells before exclusions and at most seven with either tested mask. Seek wider paired coverage or a distinct tracer rather than counting unknown cells as clean."
    ledger.update(schema="BKL046_RESIDUAL_EVIDENCE_V157_ADDENDUM", previousLedgerSha256=parent_ledger,
                  knowledgeSha256=knowledge)
    put("rendiconto-v157.json", ledger)
    names = ("README.md","protocollo.json","seleziona.py","selezione.json","acquisisci.py",
             "acquisizione.json","misura.py","riepilogo.json","consolida.py","conoscenza-v157.json",
             "rendiconto-v157.json")
    assets = {"fotogrammi/"+row["file"]:row["sha256"] for row in receipt["frames"]}
    assert len(assets) == 30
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
                   frames=30, HReadback=True, KHostedVolumeReadback=True,
                   byteIdenticalSelectionAndIntensityReplay=True, scientificClosures=0)
    put("custodia.json", summary)
    print(json.dumps(summary))


if __name__ == "__main__":
    main()
