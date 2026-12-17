"""Reconcile the published requirement fingerprints with the pinned v1.146 ledger."""
import csv
from collections import Counter
import hashlib
import io
import json
from pathlib import Path
import sys
import zipfile

capsule, index = map(Path, sys.argv[1:3])
with capsule.open("rb") as stream:
    if hashlib.file_digest(stream, "sha256").hexdigest() != "16276ed6372b09cec3f600cb0a0f77359b95c47c6367b42d98e0dd09d4d345fd":
        raise ValueError("Unexpected archived capsule")
tsv = index.read_bytes()
if hashlib.sha256(tsv).hexdigest() != "fd0f6ab787d776b7bfa9863ae613e6dae9a274c3f1da2ccd70a1fadb6d39fc12":
    raise ValueError("Unexpected published index")
public = list(csv.DictReader(io.StringIO(tsv.decode("utf-8")), delimiter="\t"))
with zipfile.ZipFile(capsule) as archive, archive.open("objects/Conoscenza-PixInsight-v1.146.json") as knowledge:
    knowledge.seek(1065059334)
    prefix, label, body = knowledge.read(84611581).partition(b'"closureRequirementsLedger":')
    if prefix != b"  " or not label:
        raise ValueError("Unexpected ledger location")
    wrapper, _ = json.JSONDecoder().raw_decode(body.decode("utf-8").lstrip())
if wrapper["sha256"] != "9372fc17ba09d48d37940bb188144510bc9f8148cecda4650d2403d39be236ca":
    raise ValueError("Unexpected embedded ledger identity")
rows = wrapper["content"]["requirements"]
ledger = {row["requirementId"]: row for row in rows}
public_ids = {row["requirement_id"] for row in public}
if len(rows) != len(ledger) or len(public) != len(public_ids) or public_ids != ledger.keys():
    raise ValueError("Requirement identity mismatch")

counts = Counter()
differences = []
for published in public:
    identity = published["requirement_id"]
    row = ledger[identity]
    criteria = row["closureCriteria"]
    criteria_bytes = (json.dumps(criteria, separators=(",", ":"), ensure_ascii=False) + "\n").encode("utf-8")
    fields = {
        "criteriaCount": len(criteria) == int(published["criteria_count"]),
        "criteriaSha256": hashlib.sha256(criteria_bytes).hexdigest() == published["criteria_sha256"],
        "recordedMatrixRowSha256": row["authoritativeMatrixRowSha256"] == published["matrix_row_sha256"],
    }
    for field, equal in fields.items():
        counts[field] += equal
        if not equal:
            difference = {"requirement": identity, "field": field}
            if field == "recordedMatrixRowSha256":
                digest = published["matrix_row_sha256"]
                difference.update(
                    ledgerSha256=row["authoritativeMatrixRowSha256"],
                    publishedSha256=digest,
                    publishedDisposition=published["disposition"],
                    foundInEmbeddedMatrixHistory=any(
                        snapshot.get("matrixRowSha256AsPreviouslyRecorded") == digest
                        for snapshot in row["matrixSnapshotHistory"]
                    ),
                )
            differences.append(difference)

print(json.dumps({
    "schema": "BKL046_REQUIREMENT_FINGERPRINT_REPLAY_V1",
    "requirements": len(ledger),
    "criteriaInLedger": sum(len(row["closureCriteria"]) for row in rows),
    "matchingRecords": dict(counts),
    "differences": differences,
    "criterionCanonicalization": "compact UTF-8 JSON array followed by LF",
    "matrixFingerprintScope": "Compared with digest recorded in pinned embedded ledger",
    "scientificAdjudicationPerformed": False,
}, indent=2))
