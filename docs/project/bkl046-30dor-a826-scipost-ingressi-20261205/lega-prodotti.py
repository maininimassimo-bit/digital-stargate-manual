"""Bind archived MUSE IFU and sky products to the four frozen scipost stages."""
import argparse
from hashlib import file_digest,sha256
import json
import re
from pathlib import Path
import sys


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


BRANCH_SHA="6a6bcb4e6172b19ed0c140c88a839d7571ae31eedeb0c6aa93241fa9a09bd804"
REFERENCE_SHA="08cd6d3321572c5085236dec593debe52d8f7da8d47ba68530ccbf833b6851e3"


def read_poses(branch_file):
    branch_file=branch_file.resolve(strict=True)
    branches=json.loads(branch_file.read_bytes())
    if digest(branch_file)!=BRANCH_SHA:
        raise ValueError("Frozen science branches differ")
    root=branch_file.parent.parent
    reference=root/"BKL046-30Dor-A826-finestra-combinazione-20261205/riscontro-pesatura.json"
    if digest(reference)!=REFERENCE_SHA:
        raise ValueError("Frozen raw header evidence differs")
    poses=json.loads(reference.read_bytes())["rawInputOrder"]
    expected={}
    for pose in poses:
        raw=pose["raw"]+".fits"
        entry=branches["assets"][raw]["source"]
        source=(root/entry["path"]).resolve(strict=True)
        if not source.is_relative_to(root) or source.stat().st_size!=entry["bytes"]:
            raise ValueError(f"{raw}: archived raw path or size differs")
        header=fits.getheader(source)
        if (header["ARCFILE"] not in (raw,raw+".fz")
                or sha256(header.tostring().encode("ascii")).hexdigest()!=pose["rawHeaderSha256"]
                or entry["sha256"]!=pose["rawManifestSha256"]):
            raise ValueError(f"{raw}: archived raw header differs")
        expected[pose["raw"]]=header["DATE-OBS"]
    return branches,expected


def pixel(path, exposure, ifu, expected_digest, date_obs):
    with path.open("rb") as stream:
        observed = file_digest(stream, "sha256").hexdigest()
        if observed != expected_digest:
            raise ValueError(f"{path.name}: pixel table checksum differs")
        stream.seek(0)
        header = fits.getheader(stream)
    if header["ARCFILE"] != exposure + ".fits" or header["DATE-OBS"] != date_obs:
        raise ValueError(f"{path.name}: pixel table observation differs")
    if header["EXTNAME"] != f"CHAN{ifu}" or any(
        header[f"ESO DRS MUSE PIXTABLE LIMITS IFU {bound}"] != int(ifu)
        for bound in ("LOW", "HIGH")
    ):
        raise ValueError(f"{path.name}: pixel table IFU differs")
    return {"arcfile": header["ARCFILE"], "channel": header["EXTNAME"], "dateObs": header["DATE-OBS"],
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


def read_prior_pose(path, sha, inventory_sha, pose):
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=sha:
        raise ValueError("Prior pose report digest differs")
    previous=json.loads(raw)
    if (previous["inventorySha256"]!=inventory_sha or previous["verifiedPoseSelection"]!=[pose]
        or previous["scipostExecuted"] is not False or len(previous["stages"])!=4):
        raise ValueError("Prior pose report does not bind selected pose and inventory")
    stage=previous["stages"][pose-1]
    if not stage["inputScanPerformed"] or stage["missingIfus"]:
        raise ValueError("Prior pose report does not verify all 24 IFUs")
    return stage


def prior_products(stage, names, exposure, date_obs, path):
    if stage["stage"]!=exposure+"_pst" or set(stage["products"])!=set(names):
        raise ValueError("Prior pose report does not match canonical IFU order")
    for ifu,name in enumerate(names,1):
        leaf=path/f"IFU-{ifu:02}"/name
        record=stage["products"][name]
        receipt=json.loads((leaf.parent/"riscontro.json").read_bytes())
        if (record["arcfile"]!=exposure+".fits" or record["dateObs"]!=date_obs
            or record["channel"]!=f"CHAN{ifu:02}" or leaf.stat().st_size!=record["bytes"]
            or re.fullmatch("[0-9a-f]{64}",record["sha256"]) is None
            or receipt["products"][name]!=record["sha256"]):
            raise ValueError(f"{name}: prior receipt and archived table differ")
    return stage["products"]


def bind_pixels(inventory, branches, dates, archive, selected_pose, prior_stage=None):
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
        if selected_pose is not None and index != selected_pose:
            result.append({"stage": stage["id"], "products": {}, "missingIfus": [],
                           "inputScanPerformed": False})
            continue
        if prior_stage is not None:
            verified=prior_products(prior_stage,products,exposure,dates[exposure],archive/f"posa-{index:02}")
            result.append({"stage":stage["id"],"products":verified,"missingIfus":[],
                           "inputScanPerformed":True,"hashesReusedFromVerifiedReport":True})
            continue
        verified, missing = {}, []
        for number, name in enumerate(products, 1):
            ifu = f"{number:02}"
            directory = archive / f"posa-{index:02}" / f"IFU-{ifu}"
            receipt = directory / "riscontro.json"
            if not receipt.is_file() and not directory.exists():
                missing.append(ifu)
                continue
            record = json.loads(receipt.read_bytes())
            verified[name] = pixel(directory / name, exposure, ifu, record["products"][name], dates[exposure])
        result.append({"stage": stage["id"], "products": verified, "missingIfus": missing,
                       "inputScanPerformed": True})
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
sample.add_argument("--branches", type=Path)
full = sub.add_parser("lot")
full.add_argument("inventory", type=Path)
full.add_argument("branches", type=Path)
full.add_argument("archive", type=Path)
full.add_argument("--pose", type=int, choices=range(1,5))
full.add_argument("--prior-pose-report", nargs=2, metavar=("PATH","SHA256"))
full.add_argument("--sky", type=Path)
full.add_argument("--sky-manifest", type=Path)
args = parser.parse_args()
sys.path.insert(0, str(args.runtime))
from astropy.io import fits

if args.mode == "sample":
    if args.branches:
        _, dates = read_poses(args.branches)
        date_obs = dates[args.exposure]
    else:
        date_obs = args.exposure.removeprefix("MUSE.")
    result = {"sample": pixel(args.table, args.exposure, args.ifu, args.sha256, date_obs),
              "readyForControlledScipost": False}
else:
    if (args.sky is None) != (args.sky_manifest is None):
        parser.error("--sky and --sky-manifest must be supplied together")
    inventory_bytes=args.inventory.read_bytes()
    inventory=json.loads(inventory_bytes)
    inventory_sha=sha256(inventory_bytes).hexdigest()
    prior=None
    if args.prior_pose_report:
        if args.pose is None:
            parser.error("--prior-pose-report requires --pose")
        prior_path,prior_sha=args.prior_pose_report
        prior=read_prior_pose(Path(prior_path),prior_sha,inventory_sha,args.pose)
    sky = bind_sky(args.sky, args.sky_manifest, inventory) if args.sky else None
    branches, dates = read_poses(args.branches)
    stages = bind_pixels(inventory, branches, dates, args.archive, args.pose, prior)
    for stage in stages:
        stage["readyForControlledScipost"] = (
            sky is not None and stage["inputScanPerformed"] and not stage["missingIfus"]
        )
    result = {
        "inventorySha256": inventory_sha,
        "priorPoseReportSha256": (prior_sha if prior else None),
        "stages": stages,
        "sky": sky,
        "readyForControlledScipost": all(stage["readyForControlledScipost"] for stage in stages),
        "verifiedPoseSelection": ([args.pose] if args.pose is not None else list(range(1,5))),
        "scipostExecuted": False,
        "scientificEquivalenceVerified": False,
    }
with args.output.open("x", encoding="utf-8", newline="\n") as out:
    json.dump(result, out, sort_keys=True, indent=2)
    out.write("\n")