import csv
import hashlib
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile

trace, matrix_report, public_index, earlier_report = map(Path, sys.argv[1:5])

def checked(path, expected):
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != expected:
        raise ValueError(f"Unexpected digest: {path.name}")
    return data

with tempfile.TemporaryDirectory() as work:
    generated = Path(work) / "index.tsv"
    subprocess.run([sys.executable, "-I", "-S", "-B", str(Path(__file__).with_name("export_trace.py")),
                    str(trace), str(generated)], check=True, capture_output=True)
    public = checked(public_index, "fd0f6ab787d776b7bfa9863ae613e6dae9a274c3f1da2ccd70a1fadb6d39fc12")
    if generated.read_bytes() != public:
        raise ValueError("Archived export does not reproduce the GitHub bytes")

report = checked(matrix_report, "8af93351b8a02303e5bf5fe5978d0952aea6a5d9868f023abb38fdaeb2671f87")
rows = list(csv.DictReader(io.StringIO(report.decode("utf-8-sig"), newline="")))
archive = {row["Requisito"]: row for row in rows}
published = {row["requirement_id"]: row for row in csv.DictReader(
    io.StringIO(public.decode("ascii")), delimiter="\t")}
if len(rows) != len(archive) or archive.keys() != published.keys() or len(archive) != 4920:
    raise ValueError("Requirement identities differ")
if any(row["SHA256 riga matrice"] != published[key]["matrix_row_sha256"] for key, row in archive.items()):
    raise ValueError("Published digest differs from the baseline column")

earlier = json.loads(checked(earlier_report, "b4acbe00341717f12c77c2df7caccb784aef129f32537bb563c557cae2806f54"))
disputed = []
for item in earlier["differences"]:
    requirement = item["requirement"]
    row = archive[requirement]
    if item["publishedSha256"] != row["SHA256 riga matrice"] or item["ledgerSha256"] == item["publishedSha256"]:
        raise ValueError("Earlier mismatch does not reconcile")
    disputed.append({
        "requirement": requirement,
        "v22Sha256": item["ledgerSha256"],
        "v45BaselineSha256": item["publishedSha256"],
        "v600Sha256": row["SHA256 riga matrice v600"],
        "v600DocumentaryAttestation": row["Delta v600"] == "ATTESTAZIONE_DOCUMENTALE",
    })

print(json.dumps({
    "schema": "BKL046_REQUIREMENT_FINGERPRINT_PROVENANCE_V1",
    "githubIndexReproducedByteForByte": True,
    "baselineMatches": len(archive),
    "criteriaDeclared": sum(int(row["criteria_count"]) for row in published.values()),
    "v600DocumentaryDifferences": sum(row["SHA256 riga matrice"] != row["SHA256 riga matrice v600"] for row in rows),
    "earlierMismatchesReconciled": len(disputed),
    "earlierMismatchesWithV600DocumentaryAttestation": sum(row["v600DocumentaryAttestation"] for row in disputed),
    "matrixRowContentRehashed": False,
    "scientificAdjudicationPerformed": False,
    "earlierMismatches": disputed,
}, indent=2))
