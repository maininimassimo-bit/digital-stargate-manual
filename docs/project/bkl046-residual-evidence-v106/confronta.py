"""Compare masked and unmasked calibration on identical held-out tiles."""
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import sys

BASELINE = "3113ef5864bf4e1aea867a4b5aba12423101681ab875bef2c68a0ed2efe1aafe"
PROTOCOL = "1da0919ff7a593bfcb43b3c48f7913db8426401c83d7f5479cb767d3e79e5e60"
MODELS = ("transferred", "scaleAtOne", "localPerAperture", "localAll")


def read(path, expected=None):
    raw = path.read_bytes()
    if expected is not None and sha256(raw).hexdigest() != expected:
        raise ValueError("Unexpected bytes")
    return json.loads(raw)


def detail(item):
    rows = {tuple(row["tile"]):row for row in item["details"]}
    if len(rows) != len(item["details"]):
        raise ValueError("Duplicate tile")
    return rows


def run(root, baseline):
    earlier = read(baseline, BASELINE)
    masked = read(root / "riscontro.json")
    headline = read(root/"riepilogo.json")
    assert headline["protocolSha256"] == PROTOCOL and headline["scientificClosure"] is False
    audit = read(root / "maschera.json")
    pairs = {(r["field"],r["aperture"],r["budget"]):r for r in earlier["scores"]}
    comparisons=[]
    for row in masked["scores"]:
        field,aperture,budget = row["field"],row["aperture"],row["budget"]
        a = detail(pairs[(field,aperture,budget)])
        b = detail(row)
        excluded = {tuple(k) for k in audit["fields"][field]["maskedTileKeys"]}
        if not b.keys() <= a.keys() - excluded or any(a[k]["truth"] != b[k]["truth"] for k in b):
            raise ValueError("Masked score differs in target truth or scope")
        scores={}
        for mode in MODELS:
            if b:
                scores[mode] = dict(unmasked=median(a[k]["error"][mode] for k in b),
                                    masked=median(r["error"][mode] for r in b.values()))
        comparisons.append(dict(field=field,aperture=aperture,budget=budget,sameTiles=len(b),
                                originalScored=len(a),scores=scores))
    saved = dict(schema="BKL046_IGAPS_GAIA_MATCHED_TILE_COMPARISON_V1",
                 scope="Same held-out tiles; source and target calibration are recalculated with masking.",
                 protocolSha256=PROTOCOL,baselineDetailsSha256=BASELINE,
                 sourceTrainingTiles={k:audit["fields"]["0834"][k] for k in ("eligible","retained","masked")},
                 rows=comparisons,scientificClosure=False)
    raw=(json.dumps(saved,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
    with (root/"confronto.json").open("xb") as stream:
        stream.write(raw)
    assert (root/"confronto.json").read_bytes()==raw


if __name__=="__main__":
    run(*map(Path,sys.argv[1:]))
