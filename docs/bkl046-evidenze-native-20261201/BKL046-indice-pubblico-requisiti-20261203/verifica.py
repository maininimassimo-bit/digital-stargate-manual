from collections import Counter
import csv
from hashlib import sha256
import io
import json
from pathlib import Path
import re
import sys


SOURCE_SHA256 = "8af93351b8a02303e5bf5fe5978d0952aea6a5d9868f023abb38fdaeb2671f87"
STATUS = {
    "COMPLETION_NOT_PROVEN_BY_THIS_AUDIT": "OPEN",
    "PARTIAL_DOCUMENTARY_AND_NATIVE_EVIDENCE_FULL_COMPLETION_UNPROVEN": "PARTIAL",
    "REVIEW_COMPLETE_SCOPED_METADATA_CONTRACT_PENDING_ACTUAL_MATRIX_ATTESTATION": "METADATA_ATTESTATION_PENDING",
    "REVIEW_COMPLETE_BY_JUSTIFIED_INTERNAL_API_EXCLUSION_PENDING_PROJECTED_MATRIX_ATTESTATION":
        "EXCLUSION_ATTESTATION_PENDING",
}
TYPES = {"process": 125, "script_file": 368, "pjsr_object": 239, "pjsr_member": 4188}
HEADER = ("requirement", "type", "v600_disposition", "v600_matrix_row_sha256", "v600_change")


def public_id(kind, requirement):
    if not requirement.startswith(kind + ":"):
        return False
    value = requirement.removeprefix(kind + ":")
    if kind == "script_file":
        return bool(re.fullmatch(r"src/scripts/[A-Za-z0-9_./+ -]+\.(js|jsh|jsm|json|txt|svg|xpm|html|xml|md|css)", value)
                    and all(part not in ("", ".", "..") for part in value.split("/")))
    if kind == "pjsr_member" and value == "Console#__method_flush()__":
        return True
    return bool(re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9_#.-]*", value))


def projections(source):
    data = source.read_bytes()
    if sha256(data).hexdigest() != SOURCE_SHA256:
        raise ValueError("Frozen requirement matrix differs")
    inputs = csv.DictReader(io.StringIO(data.decode("utf-8-sig"), newline=""))
    rows = {kind: {} for kind in TYPES}
    for record in inputs:
        requirement, kind = record["Requisito"], record["Tipo"]
        digest = record["SHA256 riga matrice v600"]
        change = record["Delta v600"]
        if kind not in rows or not public_id(kind, requirement):
            raise ValueError("Requirement contains data outside the public identifier schema")
        if requirement in rows[kind] or not re.fullmatch(r"[a-f0-9]{64}", digest):
            raise ValueError("Duplicate key or invalid row pin")
        if change not in ("INVARIATA", "ATTESTAZIONE_DOCUMENTALE"):
            raise ValueError("Unknown historical change")
        rows[kind][requirement] = (requirement, kind, STATUS[record["Disposizione"]], digest,
                                   "DOCUMENTARY_ATTESTATION" if change == "ATTESTAZIONE_DOCUMENTALE" else "UNCHANGED")
    if {kind: len(values) for kind, values in rows.items()} != TYPES:
        raise ValueError("Requirement coverage differs")
    return rows


def encode(rows):
    stream = io.StringIO(newline="")
    writer = csv.writer(stream, lineterminator="\n")
    writer.writerow(HEADER)
    writer.writerows(rows[key] for key in sorted(rows))
    return stream.getvalue().encode("utf-8")


def main():
    mode, matrix_path, output_path = sys.argv[1:]
    if mode not in ("generate", "verify"):
        raise ValueError("Expected generate or verify")
    output = Path(output_path)
    rows = projections(Path(matrix_path))
    parts = {}
    totals = Counter()
    union = set()
    for kind, values in rows.items():
        name = f"{kind}.csv"
        target = output / name
        payload = encode(values)
        if mode == "generate":
            with target.open("xb") as file:
                file.write(payload)
        with target.open("r", encoding="utf-8", newline="") as file:
            reader = csv.reader(file)
            if tuple(next(reader)) != HEADER:
                raise ValueError("Public schema differs")
            retrieved = [tuple(row) for row in reader]
        if (len(retrieved) != len(values) or {row[0]:row for row in retrieved} != values
                or target.read_bytes() != payload):
            raise ValueError("Projection is not identical to the expected view of the source")
        if union.intersection(row[0] for row in retrieved):
            raise ValueError("Published key appears in more than one file")
        union.update(row[0] for row in retrieved)
        totals.update(row[2] for row in retrieved)
        parts[name] = dict(rows=len(retrieved), bytes=len(payload), sha256=sha256(payload).hexdigest())
    record = dict(schema="BKL046_PUBLIC_REQUIREMENTS_INDEX_V600_V1", sourceSha256=SOURCE_SHA256,
                  requirements=len(union), distinctIgnoringCase=len({key.casefold() for key in union}),
                  dispositionTotals=dict(sorted(totals.items())), files=parts,
                  currentScientificClosureClaims=0, publishesSourceText=False)
    descriptor = output / "indice.json"
    payload = (json.dumps(record, indent=2) + "\n").encode()
    if mode == "generate":
        with descriptor.open("xb") as file:
            file.write(payload)
    if descriptor.read_bytes() != payload:
        raise ValueError("Published descriptor differs")
    print(json.dumps(record))


if __name__ == "__main__":
    main()

