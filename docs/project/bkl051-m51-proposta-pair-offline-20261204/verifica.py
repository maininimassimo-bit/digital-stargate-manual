import importlib
from hashlib import file_digest, sha256
import json
from pathlib import Path, PureWindowsPath
import sys
import types


MANIFEST_PIN = "c0c8bd07445d3b73088d6d50249a87ca14fd72a0827d1ae8440ca834941afac8"
CAMP_NAMESPACE = "K:/DigitalStarGate/BKL051/work/"
EXPECTED_PYTHON = "c42d93504af87179011bdf7cbd81a1fd1e834ce8df36e49e34f12148e32c368d"
OPERATION = sha256(b"BKL051_M51_LPRO_PAIR_DESCRIPTIVE_DRAFT_20261204").hexdigest()[:32]


def checked(path, expected):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != expected:
        raise ValueError(f"Pin differs: {path.name}")
    return raw


def digest(path):
    with path.open("rb") as file:
        return file_digest(file, "sha256").hexdigest()


def write(path, value):
    with path.open("x", encoding="utf-8", newline="\n") as out:
        json.dump(value, out, sort_keys=True, indent=2, allow_nan=False)
        out.write("\n")


def main(package, work, proposal_path, report):
    if digest(Path(sys.executable)) != EXPECTED_PYTHON:
        raise ValueError("Python runtime differs")
    manifest = json.loads(checked(package / "bootstrap-manifest.json", MANIFEST_PIN))
    for leaf, field in (("bootstrap.py", "bootstrapSha256"), ("loader.py", "loaderSha256"),
                        ("sources.json", "sourcesManifestSha256")):
        checked(package / leaf, manifest[field])
    loaded = types.ModuleType("pinned_m51_source_loader")
    raw = checked(package / "loader.py", manifest["loaderSha256"])
    exec(compile(raw, str(package / "loader.py"), "exec"), loaded.__dict__)
    index = checked(package / "sources.json", manifest["sourcesManifestSha256"])
    loader = loaded.VerifiedSources(index, manifest["sourcesManifestSha256"]).install()
    if len(loader.sources) != 125 or not loader.assert_intact():
        raise ValueError("Pinned package differs")
    contract_api = importlib.import_module("tools.scientific_transients.calibration_batch_contract")
    prep = importlib.import_module("tools.scientific_transients.calibration_batch_preparation")
    estimate = importlib.import_module("tools.scientific_transients.dark_batch_storage")
    envelope = checked(work / "calibration-descriptive-contract-author-20261027-r3/offline-evidence-r1/RESULT.json",
                       contract_api.ENVELOPE_SHA256)
    gate = checked(work / "independent-calibration-envelope-reviews-20261027-r3/GATE-OUTCOME.json",
                   contract_api.GATE_SHA256)
    contract = contract_api.build_contract(envelope, gate)
    group, = (g for g in contract["groups"] if g["frameKind"] == "FLAT" and
              g["acquisitionDate"] == "2026-03-22" and g["filter"] == "L-Pro" and
              g["exposureSeconds"] == "2.0" and g["count"] == 10)
    if group["groupRef"] == "CAL-SERIES-06":
        raise ValueError("Unexpected M27 group")
    proposal = prep.build_proposal(contract, envelope, gate, group["groupRef"],
                                   CAMP_NAMESPACE + "M51-PAIR-REVIEW-DRAFT", OPERATION)
    records = []
    for row in proposal["selectedRows"]:
        original = row["path"]
        if not original.startswith(CAMP_NAMESPACE):
            raise ValueError("Calibration source namespace differs")
        relative = PureWindowsPath(original[len(CAMP_NAMESPACE):])
        actual = work.joinpath(*relative.parts)
        if len(relative.parts) != 4 or relative.parts[:3] != (
                "camera-workbook-provenance-20261023-r1", "flat-candidate-readonly-copy-r1", "sources"):
            raise ValueError("Calibration source cohort differs")
        before = actual.stat()
        if before.st_size != row["byteLength"] or digest(actual) != row["sha256"]:
            raise ValueError(f"Calibration source pin differs: {row['inputRef']}")
        with actual.open("rb") as f:
            header = f.read(row["headerByteLength"])
        if sha256(header).hexdigest() != row["headerSha256"]:
            raise ValueError(f"Calibration source header differs: {row['inputRef']}")
        after = actual.stat()
        if (before.st_mtime_ns, before.st_size, before.st_ino) != (after.st_mtime_ns, after.st_size, after.st_ino):
            raise ValueError("Source changed during readback")
        records.append(dict(inputRef=row["inputRef"], byteLength=row["byteLength"],
                            sha256=row["sha256"], dateObs=row["dateObs"]))
    space = estimate.calibration_storage_estimate(proposal, contract, envelope, gate, allow_calibration_pairs=True)
    entry = (package / "tools/scientific_transients/_calibration_pair_operator_entry.py").read_text("ascii")
    if "CAL-SERIES-06" not in entry:
        raise ValueError("Expected fixed current subject scope differs")
    for flag in ("nativeAdapterImplemented", "nativeAdmission", "sourceLocksHeld",
                 "executionAuthorized", "scientificAcceptance"):
        if proposal[flag] is not False:
            raise ValueError(f"Unexpected authorization flag: {flag}")
    write(proposal_path, proposal)
    summary = dict(schema="BKL051_M51_LPRO_DESCRIPTIVE_PAIR_DRAFT_V1", group=group, verifiedSources=records,
                   pairs=[[records[i]["inputRef"], records[i+1]["inputRef"]] for i in range(0, len(records), 2)],
                   pixelsDecoded=False, sourceBytes=proposal["sourceBytes"],
                   estimatedNativeFloorBytes=space["requiredFreeBytes"],
                   retrospectiveFrameApplicabilityQualified=False,
                   existingF06SubjectCanBeReused=False, proposedSubjectFrozen=False,
                   draftProposalSha256=digest(proposal_path), admissionRequested=False, pixInsightStarted=False,
                   scientificClosures=0)
    write(report, summary)


if __name__ == "__main__":
    main(*(Path(x) for x in sys.argv[1:]))
