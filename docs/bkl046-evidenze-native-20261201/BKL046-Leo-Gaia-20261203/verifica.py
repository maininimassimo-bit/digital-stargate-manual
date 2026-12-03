import argparse
import ast
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile


PINS = {
    "plateEngine": "fc7ecc8d228b148f87d17da6e51b321b09918cb3eb00f78db3acd0a2c8ba07b7",
    "plan": "d51373769f2e49b41262ee7701d621d7dc21482eb9beb6530d169af9866d2db7",
    "rawReport": "c97f48419b24cd29ee3486bd7490b65765445e37b6fa1989367d86302f64c875",
    "query": "56ece7b7d46bd806dd05972e8cfb373584c6989e67b126e8112222b2d34557f9",
    "wheel": "fb91f8fb21b56037ecc3c062ce2de4d97fdc7d4ecb1d2738280461d74c593562",
}


def pinned(path, digest):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != digest:
        raise ValueError(f"Frozen source differs: {path.name}")
    return raw


def adapt_engine(raw, catalog_rows):
    text, marker, _ = raw.decode("utf-8-sig").partition('originals=args.capture/"originali"')
    if not marker:
        raise ValueError("Frozen engine boundary differs")
    tree = ast.parse(text)
    pin_count = count_check = 0
    for node in tree.body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
            if node.targets[0].id == "PIN":
                node.value = ast.copy_location(ast.Constant(PINS["plan"]), node.value)
                pin_count += 1
        if isinstance(node, ast.Expr) and isinstance(node.value, ast.Call) and node.value.args:
            call = node.value
            if isinstance(call.func, ast.Name) and call.func.id == "require" and len(call.args) == 2:
                reason = call.args[1]
                if isinstance(reason, ast.Constant) and reason.value == "Unexpected Gaia cohort":
                    constraint = call.args[0]
                    if not isinstance(constraint, ast.Compare) or constraint.comparators[-1].value != 579:
                        raise ValueError("Frozen catalog count check differs")
                    constraint.comparators[-1].value = catalog_rows
                    count_check += 1
    if (pin_count, count_check) != (1, 1):
        raise ValueError("Unexpected engine adaptation count")
    return compile(ast.fix_missing_locations(tree), "frozen_m51_engine_for_leo", "exec")


def main():
    parser = argparse.ArgumentParser()
    for key in ("sources", "packages", "vc", "output"):
        parser.add_argument("--" + key, type=Path, required=True)
    args = parser.parse_args()
    study = Path(__file__).parent.resolve()
    plan = json.loads(pinned(study / "protocollo.json", PINS["plan"]))
    pinned(study / "leo.adql", PINS["query"])
    capture = args.sources / "BKL046-Leo-RAW-indipendente-20261203"
    provenance = json.loads(pinned(capture / "riscontro.json", PINS["rawReport"]))
    originals = capture / "originali"
    receipt = json.loads(pinned(originals / "acquisizione.json", plan["acquisitionSha256"]))
    if provenance["acquisitionSha256"] != plan["acquisitionSha256"]:
        raise ValueError("RAW provenance and astrometry inputs differ")
    matcher = args.sources / "BKL046-M51-associazioni-stellari-v1"
    engine = pinned(args.sources / "BKL046-M51-Gaia-riferimento-v1/misura.py", PINS["plateEngine"])
    adapted = adapt_engine(engine, plan["catalogRows"])
    wheel = pinned(args.sources / "BKL046-M51-fotometria-RAW-20261203/rawpy-0.25.1-cp312-cp312-win_amd64.whl", PINS["wheel"])
    with TemporaryDirectory(prefix="bkl046-leo-plate-", ignore_cleanup_errors=True) as directory:
        with ZipFile(BytesIO(wheel)) as archive:
            archive.extractall(directory)
        local = {"__name__": "frozen_plate_engine"}
        saved = sys.argv
        try:
            sys.argv = ["misura.py", *map(str, (study, capture, matcher, directory, args.packages, args.vc, args.output))]
            exec(adapted, local)
        finally:
            sys.argv = saved
        np = local["np"]
        rows, contexts = [], []
        for sample in receipt["samples"]:
            raw = pinned(originals / sample["file"], sample["sha256"])
            with local["rawpy"].imread(BytesIO(raw)) as frame:
                positions = local["stars"](frame.raw_image_visible, frame.white_level)
            plate, matches = local["fit_plate"](positions)
            if plate["status"] != "MATCHED_GAIA_IDENTITIES":
                raise ValueError(f"Leo field not independently matched: {plate}")
            coords = {role: {str(key): ((coord+local["center"])*2+.5).tolist()
                             for key, coord in sorted(positions.items())}
                      for role, positions in matches.items()}
            rows.append({"sha256": sample["sha256"], "plate": plate, "gaiaCentroidsNativeXY": coords})
            contexts.append(matches)
        for handle in local["dlls"]:
            handle.close()
    common = set.intersection(*(set(data["test"]) for data in contexts))
    result = {
        "schema": plan["schema"],
        "inputPins": PINS,
        "frames": rows,
        "relativeToFirst": [local["compare"](contexts[0], other) for other in contexts[1:]],
        "heldOutIdsCommonToThreeFrames": [str(key) for key in sorted(common)],
        "plateTrainingAndHoldoutTilesSeparate": True,
        "nativeExecutions": 0,
        "scientificClosures": 0,
    }
    with args.output.open("x", encoding="utf-8", newline="\n") as out:
        json.dump(result, out, indent=2, allow_nan=False)
        out.write("\n")


if __name__ == "__main__":
    main()
