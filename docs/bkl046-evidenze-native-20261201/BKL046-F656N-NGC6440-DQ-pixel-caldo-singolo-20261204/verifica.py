"""Measure geometric DQ support for a single omitted UVIS hot pixel."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import sys


HERE = Path(__file__).resolve().parent
BASE = HERE.parent
PREVIOUS = BASE / "BKL046-F656N-NGC6440-DQ-selezione-20261204"
PINS = {
    "seleziona.py": "869507c34581557505b879c4c3cd052c7402a18d9ec0916876e89f1e49b06e4e",
    "riscontro.json": "0ae7aba44ba65acf5f56e2934e5f76b579f9dfbbf9c2adc7756baeb4bd29d0a7",
}
POLICIES = {
    "clean3": (3.0, False),
    "singleHot3": (3.0, True),
    "clean5p6": (5.6, False),
    "singleHot5p6": (5.6, True),
}
HOT = 16


def require(value, message):
    if not value:
        raise ValueError(message)


def pinned(leaf):
    data = (PREVIOUS / leaf).read_bytes()
    require(sha256(data).hexdigest() == PINS[leaf], f"Pin mismatch: {leaf}")
    return data


def main():
    old = json.loads(pinned("riscontro.json"))
    source = pinned("seleziona.py").decode()
    source, marker, _ = source.partition("with ThreadPoolExecutor(max_workers=4) as pool:")
    require(marker, "Frozen selector not recognized")
    scope = dict(__name__="frozen_dq", __file__=str(PREVIOUS/"seleziona.py"))
    exec(compile(source, scope["__file__"], "exec"), scope)
    np = scope["np"]
    xx, yy = scope["xx"], scope["yy"]

    def read_archive(row, key, start, length, mode):
        end = start+length-1
        require(0 <= start <= end < row["size"], "Range outside product")
        data = (PREVIOUS/f"{key}-{start}-{end}.{mode}").read_bytes()
        require(len(data) == length, "Truncated archived range")
        return data

    scope["remote"] = read_archive

    def mask_support(dq, xy, inside):
        support = {k: np.zeros(len(xy), bool) for k in POLICIES}
        for index in np.flatnonzero(inside):
            x, y = xy[index]
            cx, cy = round(x), round(y)
            patch = dq[cy-7:cy+8, cx-7:cx+8]
            require(patch.shape == (15, 15), "Unexpected DQ window")
            r2 = (xx+cx-x)**2 + (yy+cy-y)**2
            for key, (radius, allow_hot) in POLICIES.items():
                samples = patch[r2 <= radius**2]
                flags = samples[samples != 0]
                support[key][index] = len(flags) == 0 or (
                    allow_hot and len(flags) == 1 and int(flags[0]) == HOT
                )
        return support

    scope["mask_support"] = mask_support
    with ThreadPoolExecutor(max_workers=3) as pool:
        observed = dict(pool.map(scope["one"], sorted(old["inputRanges"])))
    require({k: r[3] for k, r in observed.items()} == old["inputRanges"],
            "Archived DQ provenance changed")

    def summarize(prior):
        a,b = prior["exposures"]
        sa, _, ia, _ = observed[a]
        sb, xy, ib, _ = observed[b]
        common = ia & ib
        groups = {}
        for key in POLICIES:
            counts = Counter(scope["split"](xy[i]) for i in np.flatnonzero(common & sa[key] & sb[key]))
            groups[key] = [counts[i] for i in range(3)]
        for new,base in (("singleHot3","clean3"),("singleHot5p6","clean5p6")):
            require(all(x>=y for x,y in zip(groups[new],groups[base],strict=True)), "Hot mask reduced support")
        require(int(common.sum()) == prior["projectedCommon"] and
                groups["clean3"] == prior["groups"]["3.0"] and
                groups["clean5p6"] == prior["groups"]["5.6"], "Frozen baseline changed")
        return dict(pair=[a,b], groups=groups)

    pairs = [summarize(p) for p in old["pairs"]]
    require(len(pairs) == 84, "Cross-visit cohort changed")
    summary = {}
    for key in POLICIES:
        ranked = sorted(pairs, key=lambda row: (-min(row["groups"][key]), -sum(row["groups"][key]), row["pair"]))
        summary[key] = dict(passing=sum(min(row["groups"][key])>=20 for row in pairs),
                            bestPair=ranked[0]["pair"], bestCounts=ranked[0]["groups"][key])
    result = dict(schema="BKL046_NGC6440_REAL_SINGLE_HOT_PIXEL_DQ_SUPPORT_V1",
                  pins=PINS, perExposureHotPixelLimit=1, combinationBitsAccepted=False,
                  originalGroupThreshold=20, archivedDqProvenanceReplayed=True,
                  previousControls=[summarize(p) for p in old["previousControlPairs"]],
                  summary=summary, pairs=pairs, scienceFluxMeasured=False,
                  nativeExecutions=0, scientificClosures=0)
    with Path(sys.argv[1]).open("xb") as file:
        file.write((json.dumps(result, sort_keys=True, indent=2, allow_nan=False)+"\n").encode())
    print(json.dumps(summary, sort_keys=True))


if __name__ == "__main__":
    main()