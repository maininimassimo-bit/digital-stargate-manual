"""Verify the replay and bind this checkpoint to the complete residual ledger."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from zipfile import ZIP_DEFLATED, ZipFile

root, previous, mirror = map(Path, sys.argv[1:])
name = "BKL046-Drizzle-pacchetto-verifica-v2.zip"
prior_archive = "311330df7f7b829bbac46a244c9b5ea0e3e7c7f7c33b76904269cc1dbf9f1a23"
prior_knowledge = "9615c71c49afd684e6a83c0f35a826dd9cdfa3e8ffcf2a61cf17bdc95be0cd1d"
prior_ledger = "885592dbc069c68448f822f96df32c81a8a1d0ab3dc9e77302ae8936a90fa52f"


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
    parent_name = "BKL046-Drizzle-pacchetto-nativo-v1.zip"
    for parent in (previous/parent_name, mirror/parent_name):
        assert digest(parent.read_bytes()) == prior_archive
    with ZipFile(previous/parent_name) as archive:
        base = archive.read("conoscenza-v223.json")
        ledger = archive.read("rendiconto-v223.json")
    assert digest(base) == prior_knowledge and digest(ledger) == prior_ledger
    base, ledger = json.loads(base), json.loads(ledger)
    assert len(ledger["axes"]) == 25 and all(axis["open"] for axis in ledger["axes"])
    assert len(ledger["ownerCriteria"]) == 19 and ledger["scientificClosuresAdded"] == 0
    raw = (root/"riepilogo.json").read_bytes()
    assert raw == (root/"replay"/"riepilogo.json").read_bytes()
    result = json.loads(raw)
    protocol = (root/"protocollo.json").read_bytes()
    assert result["nativeExecutions"] == result["scientificClosures"] == 0
    assert not result["admissionRequested"] and not result["providerQualified"] and not result["reviewApproved"]
    assert result["archiveReopened"] and result["policyMissingRefused"] and result["bootstrapReadOnly"]
    assert result["packageMembers"] == 51 and result["parentModulesImported"] == 25 and result["runtimeRefusals"] == 3
    candidate = "launcher-candidate.zip"
    bundle = (root/"prova"/candidate).read_bytes()
    assert bundle == (root/"replay"/candidate).read_bytes() and digest(bundle) == result["candidateSha256"]
    assert digest((root/"subject.json").read_bytes()) == result["subjectSha256"]
    keep(mirror/"BKL046-Drizzle-launcher-candidate-v2.zip",bundle)
    report = digest(raw)
    axes = json.loads(protocol)["axes"]
    knowledge = put("conoscenza-v224.json", dict(
        schema="BKL046_KNOWLEDGE_ADDENDUM_V224", baseVersion=base["baseVersion"],
        baseDeliverySha256=base["baseDeliverySha256"], parentSha256=prior_knowledge,
        axes=axes, reportSha256=report, nativePackageCandidateSha256=result["candidateSha256"], nativeEndpointQualified=False,
        impossibleWithinObservedExponents=173, originalFailuresPreserved=580,
        nativeRealizabilityVerified=False, precisionModeOnInstalledRuntimeVerified=False,
        scientificClosures=0, finalKnowledgeAccepted=False))
    for item in ledger["axes"]:
        if item["id"] in axes:
            item["additionalEvidenceV224"] = report
            item["nextScientificStepV224"] = ("Bind the exact production parent, endpoint and PixInsight process and qualify the native 12-byte terminal receipt. "
                "Require exact review and admission for any native test. "
                "Retain all observed outcomes pending a native reproducible qualification.")
    ledger.update(schema="BKL046_RESIDUAL_EVIDENCE_V224_ADDENDUM",
                  previousLedgerSha256=prior_ledger, knowledgeSha256=knowledge)
    put("rendiconto-v224.json", ledger)
    names = ("README.md", "protocollo.json", "riepilogo.json", "consolida.py",
             "conoscenza-v224.json", "rendiconto-v224.json", "subject.json", "operatore.cjs", "bootstrap.py", "misura-runtime.cjs", "misura.py", "prova/launcher-candidate.zip")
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
