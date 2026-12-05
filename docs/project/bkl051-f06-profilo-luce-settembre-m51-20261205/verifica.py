"""Measure masked-free spatial changes in the eight frozen September flat pairs."""
from decimal import Decimal
from hashlib import sha256
import json
from pathlib import Path, PureWindowsPath
import sys

work, output = map(Path, sys.argv[1:])

def checked(path, expected):
    b = path.read_bytes()
    if sha256(b).hexdigest() != expected:
        raise ValueError(f"{path.name}: digest mismatch")
    return b


def module(path, expected):
    scope = {"__name__": "frozen_helper", "__file__": str(path)}
    exec(compile(checked(path, expected), path.name, "exec"), scope)
    return scope


dark_folder = work / "BKL051-F06-dark-abbinati-settembre-M51-20261204"
flats_pin = "e15b4d1172ab3b539df3cfbbf0ea9acfefe8b61fa1f0f3d49f2986e009b56fa8"
dark_pin = "7797116fa5195d6543194c58433363f62028dbb15d299f15f6b3c5bc52d63ab5"
profile_pin = "f68262e2c60f0e4a3375c0d27a93d0a9e845221d81d8464430fffab60152d1ac"
dark = module(dark_folder / "verifica.py", "00307d090fbab4e3e1c5a78fcf3df1281b5a1ee93aaffbfb8da04d775a234206")
reader = module(dark["READER"], dark["PINS"]["reader"])
profile = module(work / "BKL051-F06-profilo-luce-appaiato-20261205" / "profilo.py", profile_pin)["profile"]
flat_evidence = json.loads(checked(dark["FLATS"], flats_pin))
dark_evidence = json.loads(checked(dark_folder / "riscontro.json", dark_pin))
source_prefix = PureWindowsPath("K:/DigitalStarGate/BKL051/work")
material = json.loads(reader["pinned"](reader["MATERIAL"] / "material.json", reader["MATERIAL_SHA"]))
contract = reader["bound_json"](material["calibrationContract"])
refs = {row["inputRef"]: row for row in contract["snapshot"]["rows"]}
inventory = [json.loads(row) for row in dark["pinned"](dark["INVENTORY"], "inventory").splitlines() if row.strip()]
pool = [row for row in inventory if all(row["keywords"].get(k) == [v] for k, v in dark["CAMERA"].items())]
if len(pool) != 20:
    raise ValueError("Dark pool differs")

sys.path.insert(0, str(reader["RUNTIME"]))
import numpy as np


def summarize(flat_a, flat_b, dark_a, dark_b):
    a = int(flat_a.sum(dtype=np.uint64)) - int(dark_a.sum(dtype=np.uint64))
    b = int(flat_b.sum(dtype=np.uint64)) - int(dark_b.sum(dtype=np.uint64))
    whole = a / b
    content = profile(flat_a, flat_b, dark_a, dark_b, q_bounds=(whole, whole), np=np)
    if content["globalRatio"] != whole:
        raise ValueError("Full-frame net ratio differs")
    return whole, [row["relativeToGlobal"] for row in content["tiles"]]


dark_groups = {row["filter"]: row for row in dark_evidence["byFilter"]}
seen_flats = {}
seen_darks = set()
results = []
for group in flat_evidence["byFilter"]:
    label = group["filter"]
    historic = dark_groups[label]
    exposure = Decimal(str(group["septemberExposureSeconds"]))
    selected = sorted((r for r in pool if Decimal(r["keywords"]["EXPTIME"][0]) == exposure),
                      key=lambda r: r["keywords"]["DATE-OBS"][0])
    if len(selected) != 5 or len(group["septemberPairs"]) != 2 or historic["pairRefs"] != [["D1","D2"],["D3","D4"]]:
        raise ValueError("Different predeclared pairs")
    for j, flat_pair in enumerate(group["septemberPairs"]):
        flat_refs = flat_pair["pair"]
        images = []
        for ref in flat_refs:
            row = refs[ref]
            if ref in seen_flats or row["sha256"] != flat_evidence["lateFiles"][ref]:
                raise ValueError("Flat identity differs")
            path = work.joinpath(*PureWindowsPath(row["path"]).relative_to(source_prefix).parts)
            images.append(reader["pixels"](np, row, {**row, "path": path}))
            seen_flats[ref] = row["sha256"]
        refs_dark = historic["sourceFrames"][j*2:j*2+2]
        controls = []
        for row, receipt in zip(selected[j*2:j*2+2], refs_dark, strict=True):
            image, digest = dark["decode"](row, np)
            if digest != receipt["sha256"] or digest in seen_darks:
                raise ValueError("Bad dark readback")
            seen_darks.add(digest)
            controls.append(image)
        primary, nominal = summarize(*images, *controls)
        swapped_ratio, swapped = summarize(*images, *reversed(controls))
        results.append({
            "filter": label, "flatPair": flat_refs, "darkSha256": [r["sha256"] for r in refs_dark],
            "wholeFrameRatio": primary, "wholeFrameRatioSwappedDark": swapped_ratio,
            "tilePpm": [x*1e6 for x in nominal], "tilePpmSwappedDark": [x*1e6 for x in swapped],
            "maxAbsoluteTilePpm": max(map(abs, nominal))*1e6,
            "maxDarkSwapDeltaPpm": max(abs(a-b) for a,b in zip(nominal,swapped,strict=True))*1e6,
        })
if len(results) != 8 or len(seen_flats) != 16 or len(seen_darks) != 16:
    raise ValueError("Coverage differs")
report = {
    "schema": "BKL051_F06_M51_SPATIAL_FLAT_PAIRS_V1",
    "evidenceSha256": {"priorFlats": flats_pin, "priorDarks": dark_pin, "profile": profile_pin},
    "tileGridRowsColumns": [4,4], "flatPairs": results, "flatSha256": seen_flats,
    "monitorUsed": False, "cameraSerialVerified": False, "transferQualified": False,
    "scope": "Historical same-day dark-subtracted tile to whole-frame net ratio; dark-order sensitivity only.",
}
with output.open("x", encoding="utf-8", newline="\n") as f:
    json.dump(report, f, sort_keys=True, indent=2)
    f.write("\n")
