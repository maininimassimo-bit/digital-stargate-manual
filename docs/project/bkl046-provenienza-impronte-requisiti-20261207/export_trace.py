"""Build the distributable, fingerprint-only requirement matrix."""

from collections import Counter
from hashlib import sha256
import argparse
import json
from pathlib import Path
import re

TRACE = "b10d93b8bf6a0ad3f060fe6236c9cea6726fb23c22aa9ec0539858727935a857"
IDENTIFIER = re.compile(r"(?:process|pjsr_member|pjsr_object|script_file):[A-Za-z0-9_./#():-]+\Z")
PIN = re.compile(r"[a-f0-9]{64}\Z")
CODES = {
    "COMPLETION_NOT_PROVEN_BY_THIS_AUDIT": "U",
    "PARTIAL_DOCUMENTARY_AND_NATIVE_EVIDENCE_FULL_COMPLETION_UNPROVEN": "P",
    "REVIEW_COMPLETE_BY_JUSTIFIED_INTERNAL_API_EXCLUSION_PENDING_PROJECTED_MATRIX_ATTESTATION": "E",
    "REVIEW_COMPLETE_SCOPED_METADATA_CONTRACT_PENDING_ACTUAL_MATRIX_ATTESTATION": "M",
}


def require(condition, name):
    if not condition:
        raise ValueError(name)


def render(path):
    raw = path.read_bytes()
    require(sha256(raw).hexdigest() == TRACE, "source trace pin")
    ledger = json.loads(raw)
    rows = ledger["requirements"]
    require(len(rows) == len({r["id"] for r in rows}) == 4920, "unique requirement IDs")
    require(sum(r["criteriaCount"] for r in rows) == 14521, "literal criteria total")
    counts = Counter(r["disposition"] for r in rows)
    require(counts == ledger["ledgerDispositionCounts"], "dispositions reconcile")
    lines = ["requirement_id\tcriteria_count\tcriteria_sha256\tmatrix_row_sha256\tdisposition"]
    for row in rows:
        require(bool(IDENTIFIER.fullmatch(row["id"])) and not any(
            x in row["id"] for x in ("//", "Users/", "://")), "unpublishable identifier")
        pins = (row["criteriaSha256"], row["matrixRowSha256"])
        require(all(PIN.fullmatch(pin) for pin in pins) and row["criteriaCount"] >= 0, "row fields")
        lines.append("\t".join([row["id"], str(row["criteriaCount"]), *pins, CODES[row["disposition"]]]))
    return ("\n".join(lines) + "\n").encode("ascii"), counts


def main():
    cli = argparse.ArgumentParser()
    cli.add_argument("trace", type=Path)
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    data, counts = render(args.trace)
    with args.output.open("xb") as f:
        f.write(data)
    print(json.dumps({"rows":4920,"criteria":14521,"bytes":len(data),
        "sha256":sha256(data).hexdigest(),"dispositionCounts":counts}))


if __name__ == "__main__":
    main()

