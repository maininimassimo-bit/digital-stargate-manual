from hashlib import sha256
import json
from pathlib import Path
import sys
from zipfile import ZipFile, ZIP_DEFLATED

root, mirror = map(Path, sys.argv[1:])
previous = Path("O:/BKL046-Drizzle-pacchetto-verifica-v2")
package = Path("O:/BKL046-Drizzle-pacchetto-console-v3")
replay = Path("O:/BKL046-Drizzle-riproduzione-console-v3")
candidate = package/"build-a/launcher-candidate.zip"
isolated = replay/(replay.name+".zip")
subject = package/"build-a/subject.json"

def h(raw):
    return sha256(raw).hexdigest()

def keep(path, data):
    with path.open("xb") as stream:
        stream.write(data)
    assert path.read_bytes() == data

def record(name, value):
    keep(root/name, (json.dumps(value, sort_keys=True, indent=2)+"\n").encode())

def main():
    manifest = json.loads((package/"riscontro.json").read_bytes())
    assert h(candidate.read_bytes()) == manifest["candidateSha256"] == h(
        (mirror/"BKL046-Drizzle-launcher-candidate-console-v3.zip").read_bytes())
    assert h(subject.read_bytes()) == manifest["subjectSha256"]
    with ZipFile(isolated) as archive:
        report = archive.read("riepilogo.json")
    assert report == (replay/"prova/riepilogo.json").read_bytes() == (replay/"replay/riepilogo.json").read_bytes()
    result = json.loads(report)
    assert result["exactCandidateSubject"] == manifest["subjectSha256"]
    assert h(isolated.read_bytes()) == h((mirror/isolated.name).read_bytes())
    assert result["nativeExecutions"] == result["scientificClosures"] == 0
    assert result["pjsrApisSimulated"] and not result["canonicalRegistryAccessed"]
    knowledge = (previous/"conoscenza-v224.json").read_bytes()
    ledger_bytes = (previous/"rendiconto-v224.json").read_bytes()
    ledger = json.loads(ledger_bytes)
    assert h(knowledge) == ledger["knowledgeSha256"]
    assert len(ledger["axes"]) == 25 and all(x["open"] for x in ledger["axes"])
    assert len(ledger["ownerCriteria"]) == 19 and ledger["scientificClosuresAdded"] == 0
    axes = ("CFA_DITHER_DRIZZLE/3", "VERSION_BACKEND/2")
    evidence = dict(schema="BKL046_DRIZZLE_CONSOLE_V3_EVIDENCE_V1", candidateSha256=manifest["candidateSha256"],
                    subjectSha256=manifest["subjectSha256"], isolatedArchiveSha256=h(isolated.read_bytes()),
                    isolatedReportSha256=h(report), scope=manifest["r4Scope"], changedMembers=manifest["changedMembers"],
                    pending=["actual interactive provider qualification", "exact independent ARB", "exact independent RQ",
                             "authenticated deployment", "canonical R4 admission", "native 12-byte layout verification"],
                    nativeExecutions=0, scientificClosures=0, canonicalAdmissionRequested=False)
    record("evidence.json",evidence)
    record("conoscenza-v225.json",dict(schema="BKL046_KNOWLEDGE_ADDENDUM_V225", baseVersion=json.loads(knowledge)["baseVersion"],
            parentSha256=h(knowledge), evidenceSha256=h((root/"evidence.json").read_bytes()), axes=axes,
            scientificClosures=0, finalKnowledgeAccepted=False))
    for axis in ledger["axes"]:
        if axis["id"] in axes:
            axis["additionalEvidenceV225"]=evidence["isolatedReportSha256"]
            axis["nextScientificStepV225"]="Qualify the live console provider and native 12-byte layout on the approved and admitted subject."
    ledger.update(schema="BKL046_RESIDUAL_EVIDENCE_V225_ADDENDUM", previousLedgerSha256=h(ledger_bytes),
                  knowledgeSha256=h((root/"conoscenza-v225.json").read_bytes()))
    record("rendiconto-v225.json",ledger)
    keep(root/"subject.json", subject.read_bytes())
    keep(root/"replay-report.json", report)
    files={name:(root/name).read_bytes() for name in (
        "README.md","evidence.json","conoscenza-v225.json","rendiconto-v225.json",
        "subject.json","replay-report.json","consolida.py")}
    files.update({"candidate.zip":candidate.read_bytes(),"isolated-replay.zip":isolated.read_bytes()})
    name=root.name+".zip"
    with ZipFile(root/name, "x", ZIP_DEFLATED) as archive:
        for leaf, raw in files.items():
            archive.writestr(leaf,raw)
    keep(mirror/name,(root/name).read_bytes())
    with ZipFile(mirror/name) as archive:
        assert {leaf:archive.read(leaf) for leaf in archive.namelist()} == files
    print(h((root/name).read_bytes()))

if __name__ == "__main__":
    main()
