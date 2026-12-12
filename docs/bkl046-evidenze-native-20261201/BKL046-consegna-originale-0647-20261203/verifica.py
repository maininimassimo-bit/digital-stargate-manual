import argparse
from hashlib import sha1, sha256
import json
import math
from pathlib import Path
from zipfile import ZipFile


INVENTORY = "d92763dd5da346d67c0bda1f4a4bba0a855d7632b0ec92eab400998cdb3f8bb5"
ORDINAL = 647
ORIGINAL = "460cd86e66ac48573cd7b49624f48fb212638615f2370d284843e2ab5cb1b58b"
PROTOCOL = "b2ac24cbf72d76a24410a3ec2b6b9dac68db1e6cc2f5050d1c75cdb387433e0f"


def finite_number(value):
    return type(value) in (float, int) and math.isfinite(value)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--capsule", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    with ZipFile(args.capsule) as package:
        manifest = package.read("inventory.json")
        if sha256(manifest).hexdigest() != INVENTORY:
            raise ValueError("Frozen inventory differs")
        indexed = json.loads(manifest)["reports"]
        row, = [item for item in indexed if item["ordinal"] == ORDINAL]
        original = package.read(f"objects/{row['sha256']}.json")
    git_blob = sha1(f"blob {len(original)}\0".encode()+original).hexdigest()
    if sha256(original).hexdigest() != ORIGINAL or row["sha256"] != ORIGINAL or row["gitBlob"] != git_blob:
        raise ValueError("Archived original hash differs")
    if len(original) != row["bytes"] or row["exactPaths"]:
        raise ValueError("Archived delivery state differs")
    data = json.loads(original)
    if data["protocolSha256"] != PROTOCOL or data["scientificAdmission"] or data["completeStudy"]:
        raise ValueError("Original protocol or scientific status differs")
    rows = data["rows"]
    if data["sourceRows"] != len(rows) or len(rows) != 673:
        raise ValueError("Unexpected number of integration results")
    indices = set()
    for result in rows:
        if set(result) != {"sourceRowIndex", "integratedPhotonSamplesNm", "catalogBG", "trapezoid"}:
            raise ValueError("Unexpected historical result field")
        if type(result["sourceRowIndex"]) is not int or result["sourceRowIndex"] in indices:
            raise ValueError("Unexpected internal row ordinal")
        indices.add(result["sourceRowIndex"])
        if len(result["integratedPhotonSamplesNm"]) != 3 or not all(
            finite_number(v) for v in [result["catalogBG"], *result["integratedPhotonSamplesNm"]]
        ):
            raise ValueError("Unexpected integrated flux result")
        if len(result["trapezoid"]) != 3:
            raise ValueError("Unexpected quadrature band count")
        for band in result["trapezoid"]:
            if set(band) != {"10", "20", "40", "80"}:
                raise ValueError("Unexpected quadrature resolution")
            for entry in band.values():
                if set(entry) != {"value", "absoluteError", "relativeError"} or not all(map(finite_number, entry.values())):
                    raise ValueError("Unexpected nonnumeric quadrature result")

    report = {
        "schema": "BKL046_HISTORICAL_ORIGINAL_0647_V1",
        "inventorySha256": INVENTORY,
        "ordinal": ORDINAL,
        "name": row["name"],
        "bytes": len(original),
        "sha256": ORIGINAL,
        "gitBlob": git_blob,
        "protocolSha256": PROTOCOL,
        "numericalRows": len(rows),
        "rowSchemaNumericInternalOrdinalsOnly": True,
        "requiresRemoteReadback": True,
        "scientificClosures": 0,
    }
    with (args.output / row["name"]).open("xb") as out:
        out.write(original)
    with (args.output / "riscontro.json").open("x", encoding="utf-8", newline="\n") as out:
        json.dump(report, out, indent=2, allow_nan=False)
        out.write("\n")


if __name__ == "__main__":
    main()
