"""Verify the replay and bind this checkpoint to the complete residual ledger."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from zipfile import ZIP_DEFLATED, ZipFile

root, previous, mirror = map(Path, sys.argv[1:])
name = "BKL046-Drizzle-centering-binding-v1.zip"
prior_archive = "07f64a30f20da5f53f551087eea96d9a03932915674f77637ea65bd5d080ac56"
prior_knowledge = "7306b9c24210c0f68bf6fcc1ccf5909f4047f889a732f740ae4896ff7050e6c2"
prior_ledger = "219c996114cd97b9a7c89b7a0dc3c09e2880bdf275cceaca7e45bc5b88fbeb93"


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
    parent_name = "BKL046-Drizzle-adattatore-custodia-v1.zip"
    for parent in (previous/parent_name, mirror/parent_name):
        assert digest(parent.read_bytes()) == prior_archive
    with ZipFile(previous/parent_name) as archive:
        base = archive.read("conoscenza-v169.json")
        ledger = archive.read("rendiconto-v169.json")
    assert digest(base) == prior_knowledge and digest(ledger) == prior_ledger
    base, ledger = json.loads(base), json.loads(ledger)
    assert len(ledger["axes"]) == 25 and all(axis["open"] for axis in ledger["axes"])
    assert len(ledger["ownerCriteria"]) == 19 and ledger["scientificClosuresAdded"] == 0
    raw = (root/"riepilogo.json").read_bytes()
    assert raw == (root/"replay"/"riepilogo.json").read_bytes()
    result = json.loads(raw)
    protocol = (root/"protocollo.json").read_bytes()
    assert result["protocolSha256"] == digest(protocol)
    assert result["nativeExecutions"] == result["scientificClosures"] == 0
    assert not result["admissionRequested"] and not result["captureAdapterQualified"]
    assert (result["boundInputs"],result["boundSidecars"],result["boundPackets"],result["runtimeFiles"]) == (4,8,8,3)
    assert result["pathTraversalCasesRejected"] == 4 and len(result["negativeTemplateChecks"]) == 3
    factory_raw = (root/"factory-riscontro.json").read_bytes()
    assert factory_raw == (root/"replay"/"factory-riscontro.json").read_bytes()
    factory = json.loads(factory_raw)
    assert factory["simulatedPacketsChecked"] == 8 and len(factory["refusals"]) == 5
    assert factory["executeGlobalCalls"] == 0 and not factory["nativePropertyReadbackVerified"]
    assert digest((root/"factory.js").read_bytes()) == factory["factorySha256"]
    bound_raw = (root/"inputs"/"binding.json").read_bytes()
    assert digest(bound_raw) == result["bindingSha256"]
    bound = json.loads(bound_raw)
    assert not bound["nativeLaunchAuthorized"] and not bound["operationEnrolled"]
    bound_files = {"inputs/binding.json":digest(bound_raw)}
    for item in bound["arms"]:
        for prefix in ("typedInput","boundSidecar","boundPacket"):
            entry = "inputs/" + Path(item[prefix+"Path"]).name
            pin = item[prefix+"Sha256"]
            assert digest((root/entry).read_bytes()) == pin
            bound_files[entry] = pin
    assert len(bound_files) == 21
    report = digest(raw)
    axes = json.loads(protocol)["axes"]
    knowledge = put("conoscenza-v170.json", dict(
        schema="BKL046_KNOWLEDGE_ADDENDUM_V170", baseVersion=base["baseVersion"],
        baseDeliverySha256=base["baseDeliverySha256"], parentSha256=prior_knowledge,
        axes=axes, reportSha256=report, boundDrizzlePacketCount=8, boundKitSha256=result["bindingSha256"], runtimeSetterVerified=False,
        impossibleWithinObservedExponents=173, originalFailuresPreserved=580,
        nativeRealizabilityVerified=False, precisionModeOnInstalledRuntimeVerified=False,
        scientificClosures=0, finalKnowledgeAccepted=False))
    for item in ledger["axes"]:
        if item["id"] in axes:
            item["additionalEvidenceV170"] = report
            item["nextScientificStepV170"] = ("Compare input conversion and subtraction before output storage as separate factors. "
                "Require exact review and admission for any native test. "
                "Retain all observed outcomes pending a native reproducible qualification.")
    ledger.update(schema="BKL046_RESIDUAL_EVIDENCE_V170_ADDENDUM",
                  previousLedgerSha256=prior_ledger, knowledgeSha256=knowledge)
    put("rendiconto-v170.json", ledger)
    names = ("README.md", "protocollo.json", "misura.py", "riepilogo.json", "consolida.py",
             "conoscenza-v170.json", "rendiconto-v170.json", "factory.js", "test_factory.cjs", "factory-riscontro.json", *sorted(bound_files))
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
