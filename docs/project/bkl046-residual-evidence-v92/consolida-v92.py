import base64
from hashlib import sha256
import json
from pathlib import Path
from subprocess import check_output
from zipfile import ZipFile, ZIP_DEFLATED

base = Path(__file__).resolve().parent
repo = "maininimassimo-bit/digital-stargate-manual"
prefix = "docs/project/"
v91 = "3cfe4ce2c86757fb05c3d67494ab05a0d30346c1"
omega = "d6f13b3b0a8c095587771e3380e92f0106360b9a"
pins = {
    "ledger": (v91, "bkl046-residual-evidence-v91/rendiconto.json"),
    "knowledge": (v91, "bkl046-residual-evidence-v91/conoscenza.json"),
    "omega": (omega, "bkl046-omega-uvis-f814w-sensibilita-pose-gemelle-v1/riscontro-sensibilita-pose-gemelle.json"),
}

def sha(raw):
    return sha256(raw).hexdigest()

def preserve(path, raw):
    if not path.exists():
        with path.open("xb") as handle:
            handle.write(raw)
    assert path.read_bytes() == raw, path

def encoded(value):
    return (json.dumps(value, sort_keys=True, indent=2, ensure_ascii=False) + "\n").encode()

def fetch(commit, path):
    record = json.loads(check_output(["gh", "api", f"repos/{repo}/contents/{prefix}{path}?ref={commit}"]))
    if record.get("encoding") != "base64":
        record = json.loads(check_output(["gh", "api", f"repos/{repo}/git/blobs/{record['sha']}"]))
    return base64.b64decode(record["content"])

def main():
    raw = {key: fetch(*source) for key, source in pins.items()}
    ledger, result = (json.loads(raw[key]) for key in ("ledger", "omega"))
    assert len(ledger["axes"]) == 25 and all(row["open"] for row in ledger["axes"])
    assert len(ledger["ownerCriteria"]) == 19
    axes = {row["id"]: row for row in ledger["axes"]}
    assert len(axes) == 25 and len({key.split("/")[0] for key in axes}) == 7
    assert ledger["scientificClosuresAdded"] == 0 and result["scientificClosures"] == 0
    assert ledger["finalKnowledgeAccepted"] is False and ledger["completeGithubTransferVerified"] is False
    coverage = ledger["coverage"]
    assert coverage == dict(requirements=4920, criteria=14521, ownerCriteriaOpen=19,
                            scientificAxesOpen=25, scientificClosures=0, scientificFamiliesOpen=7)
    assert result["originalTrialReproduced"] and not result["updatedInstalledMask"]
    trials = result["outcomes"]
    assert len(trials) == len(result["peerDirectTrials"]) == 3
    variants = {}
    for label in ("allFourPeerSamples", "nearestPeerSample"):
        rows = [trial["variants"][label] for trial in trials]
        variants[label] = dict(pixelsReadmitted=sum(row["restored"] for row in rows),
                               measured=sum(row["result"]["status"] == "MEASURED" for row in rows),
                               withinFivePct=sum(row["result"].get("longAgreesWithinFivePct", False) for row in rows))
    assert list(variants.values()) == [dict(pixelsReadmitted=7, measured=0, withinFivePct=0),
                                       dict(pixelsReadmitted=11, measured=3, withinFivePct=1)]
    archived_pass = [row["gaiaDR3"] for row in trials if row["archive"].get("longAgreesWithinFivePct")]
    diagnostic_pass = [row["gaiaDR3"] for row in trials if row["variants"]["nearestPeerSample"]["result"].get("longAgreesWithinFivePct")]
    assert archived_pass == diagnostic_pass == ["6083702088238634880"]
    assert all(row["result"]["status"] != "MEASURED" for row in result["peerDirectTrials"])
    local = (base / "prerequisiti-locali.json").read_bytes()
    readiness = json.loads(local)
    request = json.loads(Path(r"O:\BKL046-Stream34-v11-passaggio-revisione\richiesta-revisione.json").read_bytes())
    assert readiness["subjectSha256"] == request["subjectSha256"] and readiness["archiveSha256"] == request["archiveSha256"]
    assert readiness["nativeExecutions"] == readiness["scientificClosures"] == 0 and not readiness["admissionRequested"]
    assert readiness["approvalLanesInspected"]["authenticatedApprovalsVerified"] is False
    assert not readiness["approvalLanesInspected"]["adjacentFiles"]
    delta = dict(schema="BKL046_RESIDUAL_EVIDENCE_V92_ADDENDUM", coverage=coverage,
                 baselineKnowledge=ledger["baselineKnowledge"], finalKnowledgeAccepted=False,
                 completeGithubTransferVerified=False,
                 sources={key: dict(commit=commit, path=prefix+path, sha256=sha(raw[key])) for key, (commit, path) in pins.items()},
                 axisUpdates=[
                     dict(axis=key, criterion=axes[key]["closureCriterion"], open=True, evidence="omega",
                          scope="Retrospective veto sensitivity in three long-exposure cases")
                     for key in ("SATURATION_BLEND/1", "SATURATION_BLEND/4")
                 ] + [dict(axis="CFA_DITHER_DRIZZLE/3", criterion=axes["CFA_DITHER_DRIZZLE/3"]["closureCriterion"],
                           open=True, evidence="localReadiness", scope="Exact v11 launcher preflight only")],
                 omega=dict(trials=len(trials), variants=variants, archivedAndDiagnosticPass=archived_pass, directPeerMeasurements=0),
                 stream34=dict(subjectSha256=readiness["subjectSha256"], archiveSha256=readiness["archiveSha256"],
                               archiveMembersVerified=readiness["archiveMembersVerified"], localCheckpointSha256=sha(local),
                               checks={key: row["status"] for key, row in readiness["checks"].items()},
                               approvalsVerified=False, admissionRequested=False,
                               remaining=[entry["from"] for entry in request["deliveriesRequired"]] + ["COORDINATOR_ADMISSION"]),
                 scientificClosuresAdded=0)
    preserve(base / "rendiconto-v92.json", encoded(delta))
    members = {name: (base / name).read_bytes() for name in ("README.md", "consolida-v92.py", "rendiconto-v92.json", "prerequisiti-locali.json")}
    archive = base / "BKL046-rendiconto-v92.zip"
    if not archive.exists():
        with ZipFile(archive, "x", ZIP_DEFLATED) as target:
            for name, value in members.items():
                target.writestr(name, value)
    storage = Path(r"U:\coordinatore-r4-bkl046\DSG-Shared-BKL046-rendiconto-v92")
    storage.mkdir(exist_ok=True)
    archive_raw = archive.read_bytes()
    preserve(storage / archive.name, archive_raw)
    for path in (archive, storage / archive.name):
        with ZipFile(path) as target:
            assert target.namelist() == list(members)
            assert all(target.read(name) == value for name, value in members.items())
    receipt = encoded(dict(archive=archive.name, sha256=sha(archive_raw), copies=2,
                           members={name: sha(value) for name, value in members.items()}))
    for path in (base, storage):
        preserve(path / "custodia.json", receipt)
    print(sha(archive_raw))

if __name__ == "__main__":
    main()
