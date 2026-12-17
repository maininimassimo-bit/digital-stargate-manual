"""Verify the replay and bind this checkpoint to the complete residual ledger."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from zipfile import ZIP_DEFLATED, ZipFile

root, previous, mirror = map(Path, sys.argv[1:])
name = "BKL046-Drizzle-R4-autorita-pipe-v1.zip"
prior_archive = "0174b87c44eb7890d7e5a0f8714f325cf2122775f3ca558b5cbbd467e942487c"
prior_knowledge = "7525200f3199f35f18e95007b50263cc2be56364a6fc19abb99eb51cdea235fc"
prior_ledger = "71efcdaba0d396bb5ed3d6ce31560f51e7783dc7050696f5ae8d9624447e1a13"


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
    parent_name = "BKL046-Drizzle-PJSR-pipe-v1.zip"
    for parent in (previous/parent_name, mirror/parent_name):
        assert digest(parent.read_bytes()) == prior_archive
    with ZipFile(previous/parent_name) as archive:
        base = archive.read("conoscenza-v179.json")
        ledger = archive.read("rendiconto-v179.json")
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
    assert result["actualWindowsProcesses"] and digest(protocol) == result["protocolSha256"]
    spec = json.loads(protocol)
    assert digest((root/"guardian.py").read_bytes()) == spec["guardianHarnessPin"]
    rows = result["results"]
    assert set(rows) == set(spec["scenarios"]) and len(rows) == 3
    assert rows["success"] == {"planeWritten": True, "released": True, "retained": False}
    assert all(row == {"planeWritten": False, "released": False, "retained": True}
               for name,row in rows.items() if name != "success")
    samples = tuple(sorted(p.relative_to(root).as_posix() for p in (root/"prova").rglob("*")
                           if p.is_file() and p.suffix != ".lock"))
    assert len(samples) >= 12
    report = digest(raw)
    axes = json.loads(protocol)["axes"]
    knowledge = put("conoscenza-v180.json", dict(
        schema="BKL046_KNOWLEDGE_ADDENDUM_V180", baseVersion=base["baseVersion"],
        baseDeliverySha256=base["baseDeliverySha256"], parentSha256=prior_knowledge,
        axes=axes, reportSha256=report, isolatedAuthorityScenarios=3, liveWindowsAuthorityVerified=True, nativeEndpointQualified=False,
        impossibleWithinObservedExponents=173, originalFailuresPreserved=580,
        nativeRealizabilityVerified=False, precisionModeOnInstalledRuntimeVerified=False,
        scientificClosures=0, finalKnowledgeAccepted=False))
    for item in ledger["axes"]:
        if item["id"] in axes:
            item["additionalEvidenceV180"] = report
            item["nextScientificStepV180"] = ("Compare input conversion and subtraction before output storage as separate factors. "
                "Require exact review and admission for any native test. "
                "Retain all observed outcomes pending a native reproducible qualification.")
    ledger.update(schema="BKL046_RESIDUAL_EVIDENCE_V180_ADDENDUM",
                  previousLedgerSha256=prior_ledger, knowledgeSha256=knowledge)
    put("rendiconto-v180.json", ledger)
    names = ("README.md", "protocollo.json", "riepilogo.json", "consolida.py",
             "conoscenza-v180.json", "rendiconto-v180.json", "misura.py", "authority.py", "original.cjs", "guardian.py", *samples)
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
