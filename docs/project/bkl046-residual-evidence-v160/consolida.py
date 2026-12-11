"""Verify both replay stages and archive the public input frames on H and K."""
from hashlib import file_digest, sha256
import json
from pathlib import Path
from shutil import copyfileobj
import sys
from zipfile import ZIP_STORED, ZipFile

root, previous, mirror = map(Path, sys.argv[1:])
archive_name = "BKL046-IC1805-Finkbeiner-confronto-v1.zip"
parent_name = "BKL046-IC1805-MDW-maschera-fissa-v1.zip"
parent_archive = "d023b2d5f08fef58fd503cb85faffb2817bd0494e38eeee1a9cd42d02660c958"
parent_knowledge = "542f2961ba2000dc941e1e8c7acf6a7825276f5aa1b69186c3d0754b16a7b0c7"
parent_ledger = "30c6b758aaf1b902c1b1227812161d5460eb05bbbc9b8a5cac387f0c93a3198f"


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
            assert digest(archive.read("conoscenza-v159.json")) == parent_knowledge
            assert digest(archive.read("rendiconto-v159.json")) == parent_ledger
    knowledge_path = previous/"conoscenza-v159.json"
    ledger_path = previous/"rendiconto-v159.json"
    assert digest_file(knowledge_path) == parent_knowledge and digest_file(ledger_path) == parent_ledger
    base = json.loads(knowledge_path.read_bytes())
    ledger = json.loads(ledger_path.read_bytes())
    protocol = json.loads((root/"protocollo.json").read_bytes())
    assert digest_file(previous/"riepilogo.json") == protocol["v159Report"]
    assert len(ledger["axes"]) == 25 and all(entry["open"] for entry in ledger["axes"])
    assert len(ledger["ownerCriteria"]) == 19 and ledger["scientificClosuresAdded"] == 0
    assert (root/"riepilogo.json").read_bytes() == (root/"replay/riepilogo.json").read_bytes()
    trace = json.loads((root/"riepilogo.json").read_bytes())
    assert trace["protocolSha256"] == digest_file(root/"protocollo.json")
    assert trace["scientificClosures"] == trace["nativeExecutions"] == 0
    assert trace["distinctSkyFields"] == 1 and not trace["absoluteFluxTransferValidated"]
    assert trace["nearestMaskCounts"] == {"1":12918,"3":1885,"11":749}
    assert trace["bilinearAllCornersCleanVTSS"] == 1281 and trace["cellsWithCleanVTSSGeometry"] == 15
    assert trace["edgesWithIndependentSixArcminCoverage"] == dict(left=11,right=0,top=7,bottom=0)
    assert trace["commonOpticalCells"] == len(trace["cells"]) == 11
    assert all(row["commonSites"] >= 40 for row in trace["cells"])
    for key in ("compositeRayleigh","mdwSmoothedJy","mdwRawJy"):
        assert len({row[key] for row in trace["cells"]}) == 11
    scores = trace["comparison"]
    assert .99 < scores["mdwSmoothedJy"]["spearmanRank"] < 1
    assert .98 < scores["mdwRawJy"]["spearmanRank"] < .99
    assert all(value["highestQuartileJaccard"] == .5 for value in scores.values())
    result = digest_file(root/"riepilogo.json")
    keys = set(protocol["axes"])
    knowledge = put("conoscenza-v160.json", dict(
        schema="BKL046_KNOWLEDGE_ADDENDUM_V160", baseVersion=base["baseVersion"],
        baseDeliverySha256=base["baseDeliverySha256"], parentSha256=parent_knowledge,
        axes=sorted(keys), reportSha256=result, maskScreenedVTSSCells=15, independentTracerOverlapCells=11,
        wholeFieldMaskQualified=False, scientificClosures=0, finalKnowledgeAccepted=False))
    for row in ledger["axes"]:
        if row["id"] in keys:
            row["additionalEvidenceV160"] = result
            row["nextScientificStepV160"] = "Matched MDW and VTSS give agreement on 11 cells at 6 arcmin, with sparse edge coverage. Qualify additional independent intensity references and keep beam and continuum effects separate."
    ledger.update(schema="BKL046_RESIDUAL_EVIDENCE_V160_ADDENDUM", previousLedgerSha256=parent_ledger,
                  knowledgeSha256=knowledge)
    put("rendiconto-v160.json", ledger)
    names = ("README.md","protocollo.json","misura.py","riepilogo.json","consolida.py",
             "conoscenza-v160.json","rendiconto-v160.json")
    files = {name:digest_file(root/name) for name in names}
    for item in protocol["files"]:
        assert digest_file(root/item["file"]) == item["sha256"]
        files[item["file"]] = item["sha256"]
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
                   byteIdenticalReplay=True, scientificClosures=0)
    put("custodia.json", summary)
    print(json.dumps(summary))


if __name__ == "__main__":
    main()
