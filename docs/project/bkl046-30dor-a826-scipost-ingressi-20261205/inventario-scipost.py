"""Freeze and verify the four A826 scipost input inventories."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path


PIXELS = "PIXTABLE_OBJECT"
SKY = {"SKY_LINES": "SKY_LINES.fits", "SKY_CONTINUUM": "SKY_CONTINUUM.fits"}
STATIC = {
    "EXTINCT_TABLE", "FILTER_LIST", "LSF_PROFILE", "STD_RESPONSE",
    "STD_TELLURIC", "ASTROMETRY_WCS",
}


def sha256(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def inventory(root, graph_path):
    graph = json.loads(graph_path.read_bytes())
    original = graph["orderedStages"]
    positions = {item["id"]: index for index, item in enumerate(original)}
    if len(positions) != len(original):
        raise ValueError("Producer identity is ambiguous")
    sky_id, = (item["id"] for item in original if item["recipe"] == "muse_create_sky")
    recipes = [item for item in original if item["recipe"] == "muse_scipost"]
    if len(recipes) != 4:
        raise ValueError("Expected the four A826 postprocessing stages")

    checked = {}
    stages = []
    for stage in recipes:
        producer = stage["id"].removesuffix("_pst")
        pixel_products = [f"PIXTABLE_OBJECT_0001-{ifu:02}.fits" for ifu in range(1, 25)]
        expected = Counter({PIXELS: 24, **dict.fromkeys(STATIC | SKY.keys(), 1)})
        if Counter(row["role"] for row in stage["sof"]) != expected:
            raise ValueError(f"{stage['id']}: missing, extra or duplicated SOF role")
        entries = []
        detected = []
        for row in stage["sof"]:
            role = row["role"]
            if role in STATIC:
                asset = row["asset"]
                record = graph["archiveInputs"][asset]
                if record["status"] != "ARCHIVED":
                    raise ValueError(f"{asset}: archive asset remains unverified")
                if asset not in checked:
                    path = (root / record["path"]).resolve(strict=True)
                    if not path.is_relative_to(root) or not path.is_file():
                        raise ValueError(f"{asset}: file outside project storage")
                    if path.stat().st_size != record["bytes"] or sha256(path) != record["sha256"]:
                        raise ValueError(f"{asset}: archived size or digest differs")
                    checked[asset] = {key: record[key] for key in ("path", "bytes", "sha256")}
                entries.append({"role": role, "asset": asset})
                continue
            upstream = producer if role == PIXELS else sky_id
            if row["producer"] != upstream or positions[upstream] >= positions[stage["id"]]:
                raise ValueError(f"{stage['id']}: unexpected producer for {role}")
            product = row["product"]
            if role == PIXELS:
                detected.append(product)
            elif product != SKY[role]:
                raise ValueError(f"{stage['id']}: unexpected sky product")
            entries.append({"role": role, "producer": upstream, "product": product})
        if detected != pixel_products:
            raise ValueError(f"{stage['id']}: expected all 24 IFU products in order")
        stages.append({"id": stage["id"], "arguments": stage["args"], "inputs": entries})
    return {
        "graphSha256": sha256(graph_path),
        "stages": stages,
        "staticAssets": checked,
        "staticAssetsVerified": len(checked),
        "generatedInputsVerified": False,
        "recipeExecuted": False,
    }


parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("storage", type=Path)
parser.add_argument("graph", type=Path)
parser.add_argument("output", type=Path)
args = parser.parse_args()
result = inventory(args.storage.resolve(strict=True), args.graph)
with args.output.open("x", encoding="utf-8", newline="\n") as out:
    json.dump(result, out, sort_keys=True, indent=2)
    out.write("\n")