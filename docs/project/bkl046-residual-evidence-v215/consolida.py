"""Verify the replay and bind this checkpoint to the complete residual ledger."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from zipfile import ZIP_DEFLATED, ZipFile

root, previous, mirror = map(Path, sys.argv[1:])
name = "BKL046-Drizzle-fascicolo-launcher-v1.zip"
prior_archive = "d85ef44777e16f38d63bce3c5441811271360d109c67323651048982f39c6327"
prior_knowledge = "d71c11f41d351d8756f3fb39d8bcc5e2727d90db8b1a51f10d491d8448972be2"
prior_ledger = "8967903eebeb02e2ad48c28013b243137caa089965125f295d42b6730d95cd41"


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
    parent_name = "BKL046-Drizzle-ingresso-R4-v1.zip"
    for parent in (previous/parent_name, mirror/parent_name):
        assert digest(parent.read_bytes()) == prior_archive
    with ZipFile(previous/parent_name) as archive:
        base = archive.read("conoscenza-v214.json")
        ledger = archive.read("rendiconto-v214.json")
    assert digest(base) == prior_knowledge and digest(ledger) == prior_ledger
    base, ledger = json.loads(base), json.loads(ledger)
    assert len(ledger["axes"]) == 25 and all(axis["open"] for axis in ledger["axes"])
    assert len(ledger["ownerCriteria"]) == 19 and ledger["scientificClosuresAdded"] == 0
    raw = (root/"riepilogo.json").read_bytes()
    assert raw == (root/"replay"/"riepilogo.json").read_bytes()
    result = json.loads(raw)
    protocol = (root/"protocollo.json").read_bytes()
    assert result["nativeExecutions"] == result["scientificClosures"] == 0
    assert not result["admissionRequested"] and not result["productionSubject"]
    assert result["rejectsChanges"] and len(result["openItems"]) == 4
    assert result["sourceMembers"] == 39 and result["evidenceReports"] == 6
    capsule = "fascicolo-tecnico.zip"
    assert (root/"prova"/capsule).read_bytes() == (root/"replay"/capsule).read_bytes()
    assert digest((root/"prova"/capsule).read_bytes()) == result["technicalArchiveSha256"]
    assert digest((root/"subject.json").read_bytes()) == result["subjectSha256"]
    report = digest(raw)
    axes = json.loads(protocol)["axes"]
    knowledge = put("conoscenza-v215.json", dict(
        schema="BKL046_KNOWLEDGE_ADDENDUM_V215", baseVersion=base["baseVersion"],
        baseDeliverySha256=base["baseDeliverySha256"], parentSha256=prior_knowledge,
        axes=axes, reportSha256=report, technicalReviewSubjectSha256=result["subjectSha256"], nativeEndpointQualified=False,
        impossibleWithinObservedExponents=173, originalFailuresPreserved=580,
        nativeRealizabilityVerified=False, precisionModeOnInstalledRuntimeVerified=False,
        scientificClosures=0, finalKnowledgeAccepted=False))
    for item in ledger["axes"]:
        if item["id"] in axes:
            item["additionalEvidenceV215"] = report
            item["nextScientificStepV215"] = ("Bind the exact production parent, endpoint and PixInsight process and qualify the native 12-byte terminal receipt. "
                "Require exact review and admission for any native test. "
                "Retain all observed outcomes pending a native reproducible qualification.")
    ledger.update(schema="BKL046_RESIDUAL_EVIDENCE_V215_ADDENDUM",
                  previousLedgerSha256=prior_ledger, knowledgeSha256=knowledge)
    put("rendiconto-v215.json", ledger)
    names = ("README.md", "protocollo.json", "riepilogo.json", "consolida.py",
             "conoscenza-v215.json", "rendiconto-v215.json", "subject.json", "misura.py", "prova/fascicolo-tecnico.zip")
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
