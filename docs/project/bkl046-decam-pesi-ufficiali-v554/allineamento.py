from hashlib import sha256
import json
from pathlib import Path
import sys

sys.path.insert(0, "O:/BKL046-ACS-WFC-runtime-7.2.0")
import numpy as np
from astropy.io import fits

here = Path(__file__).parent
prior = here.parent / "BKL046-DECam-bordi-holdout-FITS-v519"
receipt = (here / "acquisizione.json").read_bytes()
if sha256(receipt).hexdigest() != sys.argv[1]:
    raise ValueError("Weight receipt pin differs")
source_receipt = (prior / "acquisizione.json").read_bytes()
acquisition = json.loads(receipt)
if sha256(source_receipt).hexdigest() != acquisition["upstreamReceiptSha256"]:
    raise ValueError("Science receipt pin differs")
sources = json.loads(source_receipt)["visits"]


def load(path, meta):
    if path.name != meta["file"] or sha256(path.read_bytes()).hexdigest() != meta["sha256"]:
        raise ValueError(f"FITS pin differs: {path.name}")
    with fits.open(path, memmap=False) as image:
        return image["S12"].data.copy()


def alignment(dq, weight):
    h, w = dq.shape
    # Compare every candidate on the same border-trimmed reference support.
    valid = np.isfinite(weight) & (weight > 0)
    mask = dq[2:-2, 2:-2] != 0
    options = []
    for dy in range(-2, 3):
        for dx in range(-2, 3):
            missing = ~valid[2+dy:h-2+dy, 2+dx:w-2+dx]
            options.append({"shiftYX": [dy, dx], "maskedIntersection": int(np.count_nonzero(mask & missing)),
                            "maskedUnion": int(np.count_nonzero(mask | missing))})
    ranked = sorted(options, key=lambda x: x["maskedIntersection"] / x["maskedUnion"], reverse=True)
    return {
        "validWeightFraction": float(valid.mean()),
        "invalidWeightAmongDQGood": int(np.count_nonzero(~valid & (dq == 0))),
        "positiveWeightAmongDQBad": int(np.count_nonzero(valid & (dq != 0))),
        "bestShift": ranked[0], "nextShift": ranked[1],
        "zeroShift": next(r for r in options if r["shiftYX"] == [0, 0]),
        "positiveWeightRange": [float(np.min(weight[valid])), float(np.max(weight[valid]))],
    }


result = {}
for visit, map_meta in sorted(acquisition["visits"].items()):
    dq_meta = sources[visit]["dq"]
    dq = load(prior / dq_meta["file"], dq_meta)
    weight = load(here / map_meta["file"], map_meta)
    if dq.shape != (4094, 2046) or dq.shape != weight.shape:
        raise ValueError("Unexpected aligned shapes")
    result[visit] = alignment(dq, weight)
print(json.dumps({"schema": "BKL046_DECAM_S12_ARCHIVE_WEIGHT_ALIGNMENT_V1",
                  "acquisitionSha256": sha256(receipt).hexdigest(), "visits": result,
                  "nativeStarted": False, "scientificClosure": False},
                 indent=2, sort_keys=True, allow_nan=False))
