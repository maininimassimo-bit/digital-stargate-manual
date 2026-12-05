"""Bind archived MUSE IFU and sky products to the four frozen scipost stages."""
import argparse
from hashlib import file_digest
import json
from pathlib import Path
import sys


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def pixel(path, exposure, ifu, expected_digest):
    with path.open("rb") as stream:
        observed = file_digest(stream, "sha256").hexdigest()
        if observed != expected_digest:
            raise ValueError(f"{path.name}: pixel table checksum differs")
        stream.seek(0)
        header = fits.getheader(stream)
    if header["ARCFILE"] != exposure + ".fits" or header["DATE-OBS"] != exposure.removeprefix("MUSE."):
        raise ValueError(f"{path.name}: pixel table observation differs")
    if header["EXTNAME"] != f"CHAN{ifu}" or any(
        header[f"ESO DRS MUSE PIXTABLE LIMITS IFU {bound}"] != int(ifu)
        for bound in ("LOW", "HIGH")
    ):
        raise ValueError(f"{path.name}: pixel table IFU differs")
    return {"arcfile": header["ARCFILE"], "channel": header["EXTNAME"],
            "sha256": observed, "bytes": path.stat().st_size}


def bind_sky(directory, manifest, inventory):
    report_path = directory / "verifica-cielo.json"
    report = json.loads(report_path.read_bytes())
    if not (
        report["readyForControlledDownstreamComparison"]
        and report["fitState"] == "CONVERGED_IN_RECIPE_LOG"
        and report["usedIfus"] == list(range(1, 25))
    ):
        raise ValueError("Sky archive lacks an unambiguous fit over all 24 IFUs")
    verified = json.loads(manifest.read_bytes())
    if not (
        report["fullManifestSha256"] == digest(manifest)
        and verified["graphSha256"] == inventory["graphSha256"]
        and verified["allInputsVerified"]
        and verified["allScibasicStagesCompleted"]
        and verified["verifiedIfus"] == 24
        and not verified["missingIfus"]
    ):
        raise ValueError("Sky archive and complete input manifest do not match")
    sky = {}
    for product in ("SKY_LINES.fits", "SKY_CONTINUUM.fits"):
        record = report["metrics"][product]
        path = directory / product
        if path.stat().st_size != record["bytes"] or digest(path) != record["sha256"]:
            raise ValueError(f"{product}: archived sky payload differs")
        sky[product] = {"sha256": record["sha256"], "bytes": record["bytes"]}
    return sky


def bind_pixels(inventory, branches, archive):
    if inventory["graphSha256"] != branches["graphSha256"]:
        raise ValueError("Science branches use a different reduction graph")
    poses = branches["orderedBranches"]
    stages = inventory["stages"]
    if len(poses) != 4 or len(stages) != 4:
        raise ValueError("Expected the four A826 poses")
    result = []
    for index, (branch, stage) in enumerate(zip(poses, stages, strict=True), 1):
        exposure = branch["identifier"]
        if branch["index"] != index or stage["id"] != exposure + "_pst":
            raise ValueError("Postprocessing stage identity differs")
        entries = [item for item in stage["inputs"] if item["role"] == "PIXTABLE_OBJECT"]
        products = [f"PIXTABLE_OBJECT_0001-{ifu:02}.fits" for ifu in range(1, 25)]
        if [item["product"] for item in entries] != products or any(
            item["producer"] != exposure for item in entries
        ):
            raise ValueError(f"{exposure}: expected all 24 products of this pose")
        verified, missing = {}, []
        for number, name in enumerate(products, 1):
            ifu = f"{number:02}"
            directory = archive / f"posa-{index:02}" / f"IFU-{ifu}"
            receipt = directory / "riscontro.json"
            if not receipt.is_file() and not directory.exists():
                missing.append(ifu)
                continue
            record = json.loads(receipt.read_bytes())
            verified[name] = pixel(directory / name, exposure, ifu, record["products"][name])
        result.append({"stage": stage["id"], "products": verified, "missingIfus": missing})
    return result


parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("runtime", type=Path)
parser.add_argument("output", type=Path)
sub = parser.add_subparsers(dest="mode", required=True)
sample = sub.add_parser("sample")
sample.add_argument("table", type=Path)
sample.add_argument("exposure")
sample.add_argument("ifu")
sample.add_argument("sha256")
full = sub.add_parser("lot")
full.add_argument("inventory", type=Path)
full.add_argument("branches", type=Path)
full.add_argument("archive", type=Path)
full.add_argument("--sky", type=Path)
full.add_argument("--sky-manifest", type=Path)
args = parser.parse_args()
sys.path.insert(0, str(args.runtime))
from astropy.io import fits

if args.mode == "sample":
    result = {"sample": pixel(args.table, args.exposure, args.ifu, args.sha256),
              "readyForControlledScipost": False}
else:
    if (args.sky is None) != (args.sky_manifest is None):
        parser.error("--sky and --sky-manifest must be supplied together")
    inventory = json.loads(args.inventory.read_bytes())
    sky = bind_sky(args.sky, args.sky_manifest, inventory) if args.sky else None
    stages = bind_pixels(inventory, json.loads(args.branches.read_bytes()), args.archive)
    for stage in stages:
        stage["readyForControlledScipost"] = sky is not None and not stage["missingIfus"]
    result = {
        "inventorySha256": digest(args.inventory),
        "stages": stages,
        "sky": sky,
        "readyForControlledScipost": sky is not None and not any(
            stage["missingIfus"] for stage in stages
        ),
        "scipostExecuted": False,
        "scientificEquivalenceVerified": False,
    }
with args.output.open("x", encoding="utf-8", newline="\n") as out:
    json.dump(result, out, sort_keys=True, indent=2)
    out.write("\n")