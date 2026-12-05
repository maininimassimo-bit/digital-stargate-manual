"""Verify the replay and bind this checkpoint to the complete residual ledger."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from zipfile import ZIP_DEFLATED, ZipFile

root, previous, mirror = map(Path, sys.argv[1:])
name = "BKL046-Drizzle-client-endpoint-v1.zip"
prior_archive = "2e86efe615d34293e3665e433f3f8c56e782731de6d59e5d7acd600d137ac046"
prior_knowledge = "2b0d3cef53eebb167936ec9f40ac19137cecce65c98f52df2583acee5a4b141a"
prior_ledger = "0032f3716b44dce76e2ae72b72c2426086715a3cf4607ccfe3781d35600e61dc"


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
    parent_name = "BKL046-Drizzle-PJSR-bootstrap-v1.zip"
    for parent in (previous/parent_name, mirror/parent_name):
        assert digest(parent.read_bytes()) == prior_archive
    with ZipFile(previous/parent_name) as archive:
        base = archive.read("conoscenza-v185.json")
        ledger = archive.read("rendiconto-v185.json")
    assert digest(base) == prior_knowledge and digest(ledger) == prior_ledger
    base, ledger = json.loads(base), json.loads(ledger)
    assert len(ledger["axes"]) == 25 and all(axis["open"] for axis in ledger["axes"])
    assert len(ledger["ownerCriteria"]) == 19 and ledger["scientificClosuresAdded"] == 0
    raw = (root/"riepilogo.json").read_bytes()
    assert raw == (root/"replay"/"riepilogo.json").read_bytes()
    result = json.loads(raw)
    protocol = (root/"protocollo.json").read_bytes()
    assert result["nativeExecutions"] == result["scientificClosures"] == 0
    assert not result["admissionRequested"] and not result["canonicalRegistryAccessed"]
    assert result["actualWindowsProcesses"] and result["simulatedPjsrApi"]
    spec = json.loads(protocol)
    assert digest(protocol) == result["protocolSha256"]
    assert digest((root/"chain.cjs").read_bytes()) == spec["chainPin"]
    assert digest((root/"endpoint.cjs").read_bytes()) == spec["endpointPin"]
    rows = result["scenarios"]
    assert rows["valid"]["files"] == 1 and rows["valid"]["released"]
    assert rows["wrong-digest"]["files"] == 0 and rows["wrong-digest"]["retained"]
    samples = tuple(sorted(path.relative_to(root).as_posix() for path in (root/"prova").rglob("*")
                           if path.is_file() and path.suffix != ".lock"))
    assert len(samples) >= 10
    assert (root/"prova/valid-handoff/output/layout.f32le").read_bytes() == (
            root/"replay/valid-handoff/output/layout.f32le").read_bytes()
    report = digest(raw)
    axes = json.loads(protocol)["axes"]
    knowledge = put("conoscenza-v186.json", dict(
        schema="BKL046_KNOWLEDGE_ADDENDUM_V186", baseVersion=base["baseVersion"],
        baseDeliverySha256=base["baseDeliverySha256"], parentSha256=prior_knowledge,
        axes=axes, reportSha256=report, integratedClientEndpointScenarios=2, actualWindowsPipeVerified=True, nativeEndpointQualified=False,
        impossibleWithinObservedExponents=173, originalFailuresPreserved=580,
        nativeRealizabilityVerified=False, precisionModeOnInstalledRuntimeVerified=False,
        scientificClosures=0, finalKnowledgeAccepted=False))
    for item in ledger["axes"]:
        if item["id"] in axes:
            item["additionalEvidenceV186"] = report
            item["nextScientificStepV186"] = ("Compare input conversion and subtraction before output storage as separate factors. "
                "Require exact review and admission for any native test. "
                "Retain all observed outcomes pending a native reproducible qualification.")
    ledger.update(schema="BKL046_RESIDUAL_EVIDENCE_V186_ADDENDUM",
                  previousLedgerSha256=prior_ledger, knowledgeSha256=knowledge)
    put("rendiconto-v186.json", ledger)
    names = ("README.md", "protocollo.json", "riepilogo.json", "consolida.py",
             "conoscenza-v186.json", "rendiconto-v186.json", "misura.py", "endpoint.cjs", "chain.cjs", "authority.py", "guardian.py", *samples)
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
