"""Verify the replay and bind this checkpoint to the complete residual ledger."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from zipfile import ZIP_DEFLATED, ZipFile

root, previous, mirror = map(Path, sys.argv[1:])
name = "BKL046-Primary2048-effetti-selettori-v1.zip"
prior_archive = "7301e317a902782e6ca403631a6680e9683269bda0fdd6913958acd60ea3948f"
prior_knowledge = "9b373c07c96b1f4c14753e420a4040d6a435f3e16f2294133382288340cdb13e"
prior_ledger = "79cdad0305822eddf28d14d7dec502f1ef9540b9de37c9be3f5e38bfc1151549"


def digest(raw):
    return sha256(raw).hexdigest()


def keep(path, content):
    if not path.exists():
        with path.open("xb") as stream:
            stream.write(content)
    assert path.read_bytes() == content


def put(filename, data):
    raw = (json.dumps(data, indent=2, sort_keys=True) + "\n").encode()
    keep(root/filename, raw)
    return digest(raw)


def main():
    parent_name = "BKL046-Primary2048-vincoli-condivisi-v1.zip"
    for parent in (previous/parent_name, mirror/parent_name):
        assert digest(parent.read_bytes()) == prior_archive
    with ZipFile(previous/parent_name) as archive:
        base = archive.read("conoscenza-v162.json")
        ledger = archive.read("rendiconto-v162.json")
    assert digest(base) == prior_knowledge and digest(ledger) == prior_ledger
    base, ledger = json.loads(base), json.loads(ledger)
    assert len(ledger["axes"]) == 25 and all(axis["open"] for axis in ledger["axes"])
    assert len(ledger["ownerCriteria"]) == 19 and ledger["scientificClosuresAdded"] == 0
    raw = (root/"riepilogo.json").read_bytes()
    assert raw == (root/"replay"/"riepilogo.json").read_bytes()
    result = json.loads(raw)
    protocol = (root/"protocollo.json").read_bytes()
    assert result["protocolSha256"] == digest(protocol)
    counts = result["counts"]
    assert counts["targetedFailuresReplayed"] == 407 and result["originalFailuresPreserved"] == 580
    assert counts["minimum1UlpPairs"] == 350 and counts["minimum2UlpPairs"] == 3
    assert counts["affectedEstimated"] > counts["targetedFailuresReplayed"]
    assert counts["tilesPreservingAllExistingPasses"] <= counts["tilesExamined"]
    assert result["nativeExecutions"] == result["scientificClosures"] == 0
    report = digest(raw)
    axes = json.loads(protocol)["axes"]
    knowledge = put("conoscenza-v163.json", dict(
        schema="BKL046_KNOWLEDGE_ADDENDUM_V163", baseVersion=base["baseVersion"],
        baseDeliverySha256=base["baseDeliverySha256"], parentSha256=prior_knowledge,
        axes=axes, reportSha256=report, jointMinimumUlpReplay=counts,
        impossibleWithinObservedExponents=173, originalFailuresPreserved=580,
        nativeRealizabilityVerified=False, affectedHistoricalSelectorsRecomputed=True,
        scientificClosures=0, finalKnowledgeAccepted=False))
    for item in ledger["axes"]:
        if item["id"] in axes:
            item["additionalEvidenceV163"] = report
            item["nextScientificStepV163"] = ("Keep the 173 representation-limited historical witnesses "
                "separate when reviewing a higher-precision native diagnostic. "
                "Retain all observed outcomes pending a native reproducible qualification.")
    ledger.update(schema="BKL046_RESIDUAL_EVIDENCE_V163_ADDENDUM",
                  previousLedgerSha256=prior_ledger, knowledgeSha256=knowledge)
    put("rendiconto-v163.json", ledger)
    names = ("README.md", "protocollo.json", "misura.py", "riepilogo.json", "consolida.py",
             "conoscenza-v163.json", "rendiconto-v163.json")
    files = {key: (root/key).read_bytes() for key in names}
    local = root/name
    if not local.exists():
        with ZipFile(local, "x", ZIP_DEFLATED) as archive:
            for key, value in files.items():
                archive.writestr(key, value)
    archive_raw = local.read_bytes()
    keep(mirror/name, archive_raw)
    for path in (local, mirror/name):
        with ZipFile(path) as archive:
            assert archive.namelist() == list(files)
            assert all(archive.read(key) == value for key, value in files.items())
    summary = dict(reportSha256=report, archiveSha256=digest(archive_raw), files=len(files),
                   HReadback=True, KHostedVolumeReadback=True, byteIdenticalReplay=True,
                   scientificClosures=0)
    put("custodia.json", summary)
    print(json.dumps(summary))


if __name__ == "__main__":
    main()
