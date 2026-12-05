import argparse
from hashlib import sha1, sha256
import json
import math
from pathlib import Path, PureWindowsPath
from zipfile import ZipFile


INVENTORY_PIN = "d92763dd5da346d67c0bda1f4a4bba0a855d7632b0ec92eab400998cdb3f8bb5"
ORIGINAL_PIN = "42efcf952dd12ea55aa4eed5f67e234e0306948b97bb1a7d9bcfdb027baa5cdf"
PUBLIC_PROTOCOL = "b2ac24cbf72d76a24410a3ec2b6b9dac68db1e6cc2f5050d1c75cdb387433e0f"
EXPECTED_PATHS = {
    "spcc-controlled-input-v1/pixels-rgb.npy",
    "spcc-controlled-input-v1/truth.json",
    "pi-spcc-text-export-20261014-v1/SPCC-data.csv",
    "Studio-SPCC-esportazione-residui-v1.json",
}


def numeric(value):
    return type(value) in (float, int) and math.isfinite(value)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--capsule", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    with ZipFile(args.capsule) as package:
        inventory = package.read("inventory.json")
        if sha256(inventory).hexdigest() != INVENTORY_PIN:
            raise ValueError("Frozen inventory differs")
        rows = json.loads(inventory)["reports"]
        row, = [item for item in rows if item["ordinal"] == 510]
        protocol, = [item for item in rows if item["sha256"] == PUBLIC_PROTOCOL]
        if not protocol["exactPaths"]:
            raise ValueError("Missing previously published root-path reference")
        reference = package.read(f"objects/{PUBLIC_PROTOCOL}.json")
        if sha256(reference).hexdigest() != PUBLIC_PROTOCOL:
            raise ValueError("Frozen public protocol differs")
        original = package.read(f"objects/{row['sha256']}.json")
    blob = sha1(f"blob {len(original)}\0".encode()+original).hexdigest()
    if len(original) != row["bytes"] or sha256(original).hexdigest() != ORIGINAL_PIN or blob != row["gitBlob"]:
        raise ValueError("Archived original differs")
    data = json.loads(original)
    root = PureWindowsPath(json.loads(reference)["input"]["path"]).parents[1]
    paths = {PureWindowsPath(item["file"]).relative_to(root).as_posix() for item in data["inputs"]}
    if paths != EXPECTED_PATHS or len(data["cases"]) != 151 or data["scientificAdmission"] or data["completeStudy"]:
        raise ValueError("Unexpected dependencies or scientific state")
    for case in data["cases"]:
        if set(case) != {"csvRowIndex", "generatorSourceRowIndex", "fixedApertureFlux", "ratios"}:
            raise ValueError("Unexpected replay column")
        for index in ("csvRowIndex", "generatorSourceRowIndex"):
            if type(case[index]) is not int:
                raise ValueError("Unexpected source ordinal")
        if len(case["fixedApertureFlux"]) != 3 or not all(map(numeric, case["fixedApertureFlux"])):
            raise ValueError("Unexpected aperture flux")
        if set(case["ratios"]) != {"01", "21"} or not all(
            numeric(value) for group in case["ratios"].values() for value in group.values()
        ):
            raise ValueError("Unexpected comparison value")
    result = {
        "schema": "BKL046_HISTORICAL_ORIGINAL_0510_V1",
        "inventorySha256": INVENTORY_PIN,
        "publicProtocolSha256": PUBLIC_PROTOCOL,
        "ordinal": 510,
        "name": row["name"],
        "sha256": ORIGINAL_PIN,
        "gitBlob": blob,
        "bytes": len(original),
        "cases": len(data["cases"]),
        "scope": "numeric post-hoc aperture versus native CSV on synthetic inputs",
        "requiresRemoteReadback": True,
        "scientificClosures": 0,
    }
    with (args.output / row["name"]).open("xb") as out:
        out.write(original)
    with (args.output / "riscontro.json").open("x", encoding="utf-8", newline="\n") as out:
        json.dump(result, out, indent=2, allow_nan=False)
        out.write("\n")


if __name__ == "__main__":
    main()
