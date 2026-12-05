"""Verify both replay stages and archive the public input frames on H and K."""
from hashlib import file_digest, sha256
import json
from pathlib import Path
from shutil import copyfileobj
import sys
from zipfile import ZIP_STORED, ZipFile

root, previous, mirror = map(Path, sys.argv[1:])
archive_name = "BKL046-IC1805-MDW-referencia-v1.zip"
parent_name = "BKL046-IC1805-IGAPS-bordo-sinistro-v1.zip"
parent_archive = "0a60343751899a85164047ffb2c01e32d0bb5060127929347121685a9d567bda"
parent_knowledge = "0e8f2547ec8375c365dd8ec9314e8631cbd39b89a56b096d5938bb37f622dd7a"
parent_ledger = "3cb3a7a859149bcfcc52b3b01b721927eb8011dfe728427bd04057d914dce1b8"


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
            assert digest(archive.read("conoscenza-v157.json")) == parent_knowledge
            assert digest(archive.read("rendiconto-v157.json")) == parent_ledger
    knowledge_path = previous/"conoscenza-v157.json"
    ledger_path = previous/"rendiconto-v157.json"
    assert digest_file(knowledge_path) == parent_knowledge and digest_file(ledger_path) == parent_ledger
    base = json.loads(knowledge_path.read_bytes())
    ledger = json.loads(ledger_path.read_bytes())
    protocol = json.loads((root/"protocollo.json").read_bytes())
    assert digest_file(previous/"riepilogo.json") == protocol["igaps"][-1]["sha"]
    assert len(ledger["axes"]) == 25 and all(entry["open"] for entry in ledger["axes"])
    assert len(ledger["ownerCriteria"]) == 19 and ledger["scientificClosuresAdded"] == 0
    for name in ("selezione.json","riepilogo.json"):
        assert (root/name).read_bytes() == (root/"replay"/name).read_bytes()
    selection = json.loads((root/"selezione.json").read_bytes())
    trace = json.loads((root/"riepilogo.json").read_bytes())
    receipt = json.loads((root/"acquisizione.json").read_bytes())
    assert trace["protocolSha256"] == digest_file(root/"protocollo.json")
    assert receipt["selectionSha256"] == digest_file(root/"selezione.json")
    assert selection["candidates"][0]["field"] == "1816"
    assert selection["indexSha256"] == digest_file(root/"campos.csv")
    assert trace["finiteSites"] == trace["nonFilledSites"]+trace["editedSites"] == 15552
    assert trace["contributorsPerStack"] == [12,12] and 3.15 < trace["pixelScaleArcsec"] < 3.18
    assert trace["coveredCells"] == len(trace["cells"]) == 178
    assert all(row["unfilledSites"]>=40 for row in trace["cells"])
    mask = trace["masks"]
    assert mask["unfilledJy"] == dict(excluded=45,free=133,
                                     edges=dict(left=24,right=15,top=22,bottom=24),sufficient=True)
    assert mask["filledJy"]["changedAgainstUnfilled"] == 0
    assert mask["calibratedJy"]["changedAgainstUnfilled"] == 2
    igaps = trace["pairedIGAPSComparisons"]
    scores=[v for row in igaps if row["state"]=="MEASURED" for v in row["jaccardByView"]]
    assert len(igaps)==11 and len(scores)==10 and min(scores)==1/3 and max(scores)==1
    assert trace["scienceClosures"] == trace["nativeExecutions"] == 0
    result = digest_file(root/"riepilogo.json")
    keys = set(protocol["axes"])
    knowledge = put("conoscenza-v158.json", dict(
        schema="BKL046_KNOWLEDGE_ADDENDUM_V158", baseVersion=base["baseVersion"],
        baseDeliverySha256=base["baseDeliverySha256"], parentSha256=parent_knowledge,
        axes=sorted(keys), reportSha256=result, measuredMDWCells=178, maskedFitSupportCells=133,
        allEdgesGeometricallySupported=True, wholeFieldMaskQualified=False, scientificClosures=0, finalKnowledgeAccepted=False))
    for row in ledger["axes"]:
        if row["id"] in keys:
            row["additionalEvidenceV158"] = result
            row["nextScientificStepV158"] = "Test fixed MDW-derived mask signal preservation and transfer with original controls; the sky-grid support criterion now passes."
    ledger.update(schema="BKL046_RESIDUAL_EVIDENCE_V158_ADDENDUM", previousLedgerSha256=parent_ledger,
                  knowledgeSha256=knowledge)
    put("rendiconto-v158.json", ledger)
    names = ("README.md","protocollo.json","seleziona.py","selezione.json","acquisisci.py",
             "acquisizione.json","misura.py","riepilogo.json","consolida.py","conoscenza-v158.json",
             "rendiconto-v158.json","campos.csv")
    assets = {row["file"]:row["sha256"] for row in receipt["sources"].values()}
    assert len(assets) == 2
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
                   fitsProducts=2, HReadback=True, KHostedVolumeReadback=True,
                   byteIdenticalSelectionAndIntensityReplay=True, scientificClosures=0)
    put("custodia.json", summary)
    print(json.dumps(summary))


if __name__ == "__main__":
    main()
