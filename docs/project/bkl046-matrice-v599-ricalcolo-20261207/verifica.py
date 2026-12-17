"""Rehash the complete archived rows behind the BKL-046 GitHub index."""
import csv
import hashlib
import io
import json
from pathlib import Path
import sys

PINS = {
    562: "abddc1e4c1138c3e90c461110e98f390d99f4aac520170777aa0b813b2287be3",
    598: "3b262b4102360de3dae406992698b72061a3b651761a749fb52ea1e14291f011",
    599: "8de48c420407538900cbb4d38cacde84ea55cc2bb5d5437037780c259fb1936c",
    600: "8edad5a01e6df245af5631fb7b33f1274cf295abba92cd62c468220ad8437035",
}

def checked(path, expected):
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != expected:
        raise ValueError(f"Digest mismatch: {path.name}")
    return data

def row_digest(row):
    canonical = json.dumps(row, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()

def differences(left, right):
    return [{"requirement": key, "beforeSha256": left[key], "afterSha256": right[key]}
            for key in sorted(left) if left[key] != right[key]]

def main(matrix_root, index, csv_report):
    tsv = checked(index, "fd0f6ab787d776b7bfa9863ae613e6dae9a274c3f1da2ccd70a1fadb6d39fc12")
    entries = list(csv.DictReader(io.StringIO(tsv.decode("ascii")), delimiter="\t"))
    published = {entry["requirement_id"]: entry["matrix_row_sha256"] for entry in entries}
    report = checked(csv_report, "8af93351b8a02303e5bf5fe5978d0952aea6a5d9868f023abb38fdaeb2671f87")
    records = list(csv.DictReader(io.StringIO(report.decode("utf-8-sig"), newline="")))
    final = {record["Requisito"]: record for record in records}
    if not (len(entries) == len(published) == len(records) == len(final) == 4920
            and final.keys() == published.keys()):
        raise ValueError("Inconsistent requirement universe")
    matrices = {}
    for version, pin in PINS.items():
        rows = json.loads(checked(matrix_root / f"Matrice-lacune-ripresa-v{version}.json", pin))["rows"]
        digests = {f"{row['kind']}:{row['id']}": row_digest(row) for row in rows}
        if len(rows) != len(digests) or digests.keys() != published.keys():
            raise ValueError(f"Requirement identities differ in v{version}")
        matrices[version] = digests

    if matrices[599] != published:
        raise ValueError("The complete v599 rows do not reproduce the published index")
    if matrices[600] != {key: row["SHA256 riga matrice v600"] for key, row in final.items()}:
        raise ValueError("The complete v600 rows do not reproduce the archived projection")
    changed = differences(matrices[599], matrices[600])
    if {item["requirement"] for item in changed} != {
        key for key, row in final.items() if row["Delta v600"] == "ATTESTAZIONE_DOCUMENTALE"
    }:
        raise ValueError("Projected documentary changes do not reconcile")

    return {
        "schema": "BKL046_MATRIX_FULL_ROW_REHASH_V1",
        "matrixPins": PINS,
        "rowHashCanonicalization": "compact UTF-8 JSON with sorted object keys and no trailing LF",
        "matchedPublishedV599Rows": len(published),
        "matchedArchivedV600Rows": len(final),
        "historicalV562ToV599Changes": differences(matrices[562], matrices[599]),
        "v598ToV599Changes": differences(matrices[598], matrices[599]),
        "v599ToV600DocumentaryChanges": changed,
        "scientificAdjudicationPerformed": False,
    }

if __name__ == "__main__":
    print(json.dumps(main(*(Path(arg) for arg in sys.argv[1:])), indent=2))
