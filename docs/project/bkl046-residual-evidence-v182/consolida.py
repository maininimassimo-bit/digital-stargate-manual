"""Verify the replay and bind this checkpoint to the complete residual ledger."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from zipfile import ZIP_DEFLATED, ZipFile

root, previous, mirror = map(Path, sys.argv[1:])
name = "BKL046-Drizzle-PJSR-fumo-v1.zip"
prior_archive = "a99dd59fcb7a5c7c4ae92dba94d59b8ebb5e749d7ee8f2dbf95f97d1f1e6eac1"
prior_knowledge = "338cb4771edd4f2d5f47cfea86956834f4d9bbb4f06b1df14b26422bfc03d3c7"
prior_ledger = "b53addf3576e648dd83cb8750316a3d840c67167b01abbe35b4b2718c4aeccb8"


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
    parent_name = "BKL046-Drizzle-R4-helper-annidato-v1.zip"
    for parent in (previous/parent_name, mirror/parent_name):
        assert digest(parent.read_bytes()) == prior_archive
    with ZipFile(previous/parent_name) as archive:
        base = archive.read("conoscenza-v181.json")
        ledger = archive.read("rendiconto-v181.json")
    assert digest(base) == prior_knowledge and digest(ledger) == prior_ledger
    base, ledger = json.loads(base), json.loads(ledger)
    assert len(ledger["axes"]) == 25 and all(axis["open"] for axis in ledger["axes"])
    assert len(ledger["ownerCriteria"]) == 19 and ledger["scientificClosuresAdded"] == 0
    raw = (root/"riepilogo.json").read_bytes()
    assert raw == (root/"replay"/"riepilogo.json").read_bytes()
    result = json.loads(raw)
    protocol = (root/"protocollo.json").read_bytes()
    assert result["nativeExecutions"] == result["scientificClosures"] == 0
    assert not result["admissionRequested"] and not result["executableReviewed"]
    assert result["simulatedPjsr"] and result["realLocalStorage"]
    spec = json.loads(protocol)
    assert digest((root/"smoke.js").read_bytes()) == result["entrySha256"]
    for item in spec["sources"].values():
        assert digest(Path(item["path"]).read_bytes()) == item["sha256"]
    rows = result["scenarios"]
    assert rows["success"]["result"] == "LAYOUT_ONLY" and len(rows) == 7
    assert all(r["drizzleIntegrationCalls"] == 0 for r in rows.values())
    assert all(r["result"] == "STOPPED" for name,r in rows.items() if name != "success")
    samples = tuple(sorted(p.relative_to(root).as_posix()
                           for p in (root/"prova-definitiva").rglob("layout.f32le")))
    assert len(samples) == 3
    for path in samples:
        assert (root/path).read_bytes() == (root/"replay"/path.removeprefix("prova-definitiva/")).read_bytes()
    report = digest(raw)
    axes = json.loads(protocol)["axes"]
    knowledge = put("conoscenza-v182.json", dict(
        schema="BKL046_KNOWLEDGE_ADDENDUM_V182", baseVersion=base["baseVersion"],
        baseDeliverySha256=base["baseDeliverySha256"], parentSha256=prior_knowledge,
        axes=axes, reportSha256=report, layoutSmokeCandidateSha256=result["entrySha256"], offlineSmokeScenarios=7, nativeEndpointQualified=False,
        impossibleWithinObservedExponents=173, originalFailuresPreserved=580,
        nativeRealizabilityVerified=False, precisionModeOnInstalledRuntimeVerified=False,
        scientificClosures=0, finalKnowledgeAccepted=False))
    for item in ledger["axes"]:
        if item["id"] in axes:
            item["additionalEvidenceV182"] = report
            item["nextScientificStepV182"] = ("Compare input conversion and subtraction before output storage as separate factors. "
                "Require exact review and admission for any native test. "
                "Retain all observed outcomes pending a native reproducible qualification.")
    ledger.update(schema="BKL046_RESIDUAL_EVIDENCE_V182_ADDENDUM",
                  previousLedgerSha256=prior_ledger, knowledgeSha256=knowledge)
    put("rendiconto-v182.json", ledger)
    names = ("README.md", "protocollo.json", "riepilogo.json", "consolida.py",
             "conoscenza-v182.json", "rendiconto-v182.json", "smoke.js", "test_smoke.cjs", *samples)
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
