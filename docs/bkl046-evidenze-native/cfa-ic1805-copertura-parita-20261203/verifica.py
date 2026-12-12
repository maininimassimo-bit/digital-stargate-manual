"""Measure stellar and detector coverage of the frozen IC 1805 parity selection."""
from collections import Counter
from hashlib import sha256
import json
from math import hypot
from pathlib import Path
import sys

SOURCES = {
    "green": "5aa721557e500f9fcb3ee03cfcb4f8a12c84a90797e9cdd425169cd8481f2588",
    "gaia": "1670e598211ff0a4a87c217422a8f84905c62eab180f2c38cb7a7f40fcaf65aa",
    "stars": "eb36f255976fbef04ea8dd3acc20201153f20bec4dff1b3fe80c723e8d7768ae",
    "profiles": "fd707deb3adc3519275975ac796d8a304f7ead8650cfee035c95cb58112c2809",
    "matched": "b0a7b9c3ffdd72d8127c6d741243791275083ccc0d811885a1711c90b96c76e4",
}
CUT = 0.30


def check(ok, label):
    if not ok:
        raise ValueError(label)


def load(name, path):
    raw = path.read_bytes()
    check(sha256(raw).hexdigest() == SOURCES[name], "FROZEN_REPORT_CHANGED:"+name)
    return json.loads(raw)


def index(rows):
    by_key = {(r["member"],r["starOrdinal"]):r for r in rows}
    check(len(by_key) == len(rows), "DUPLICATE_ASSOCIATION")
    return by_key


def summary(keys, selected, tiles):
    count = Counter(star for _,star in keys)
    kept = Counter(star for _,star in selected)
    tile_before = Counter(tiles[star] for _,star in keys)
    tile_after = Counter(tiles[star] for _,star in selected)
    per_frame = {}
    for frame, star in keys:
        per_frame.setdefault(frame,[set(),set()])[0].add(tiles[star])
    for frame, star in selected:
        per_frame[frame][1].add(tiles[star])
    lost = [len(total-kept_cells) for total,kept_cells in per_frame.values()]
    return {
        "pairs":len(keys), "retainedPairs":len(selected),
        "stars":len(count), "retainedStars":len(kept),
        "frames":len(per_frame), "framesWithAnyTileLost":sum(value>0 for value in lost),
        "framesWithNoRetainedTile":sum(not retained for _,retained in per_frame.values()),
        "minTilesPerFrameBefore":min(len(total) for total,_ in per_frame.values()),
        "minTilesPerFrameAfter":min(len(kept_cells) for _,kept_cells in per_frame.values()),
        "totalTilesBefore":len(tile_before),"totalTilesAfter":len(tile_after),
        "tiles":[{"tile":list(tile),"pairs":tile_before[tile],"retainedPairs":tile_after[tile]}
                 for tile in sorted(tile_before)],
        "starsByRetention":[{"star":star,"eligiblePairs":count[star],"retainedPairs":kept[star]}
                            for star in sorted(count)],
    }


def main(paths, output):
    data = {name:load(name,path) for name,path in zip(SOURCES,paths,strict=True)}
    green, gaia = (index(data[name]["rows"]) for name in ("green","gaia"))
    check(len(green)==2003 and len(gaia)==1123 and set(gaia)<=set(green),"FROZEN_SCOPE_CHANGED")
    tiles = [tuple(tile) for tile in data["stars"]["referenceTiles"]]
    check(len(tiles)==205 and all(0<=star<len(tiles) for _,star in green),"REFERENCE_ORDINAL")
    profile_stars = {row["star"] for row in data["profiles"]["rows"]}
    train, test = (set(data["matched"][name]) for name in ("trainingStars","testStars"))
    check(profile_stars==test and len(test)==32 and len(train)==40 and not train&test,
          "PROFILE_COHORT_CHANGED")
    selected = {key for key,row in green.items() if hypot(*row["differenceXY"])<=CUT}
    profile_keys = {key for key in gaia if key[1] in profile_stars}
    check(len(selected&set(gaia))==630,"PRIOR_SELECTION_NOT_REPRODUCED")
    retained_profile = {star for _,star in profile_keys&selected}
    profile_gaia = {star for _,star in profile_keys}
    report = {
        "schema":"BKL046_IC1805_PARITY_DETECTOR_COVERAGE_V1", "sourceSha256":SOURCES, "cut":CUT,
        "allGreen":summary(green,selected,tiles), "gaia":summary(gaia,selected&set(gaia),tiles),
        "gaiaProfileTestStars":summary(profile_keys,profile_keys&selected,tiles),
        "matchedRadiusProfileTestStars":len(profile_stars),
        "matchedRadiusWithGaiaPair":len(profile_gaia),
        "matchedRadiusWithRetainedGaiaPair":len(retained_profile),
        "matchedRadiusProfileStarsWithoutGaia":sorted(profile_stars-profile_gaia),
        "profileRowsFromStarsWithRetainedGaiaPair":sum(r["star"] in retained_profile for r in data["profiles"]["rows"]),
        "existingProfilesReconstructedAfterCut":False,"photometricSelectionQualified":False,
        "nativeExecutions":0,"scientificClosures":0,
    }
    with output.open("x", encoding="utf-8", newline="\n") as out:
        json.dump(report,out,sort_keys=True,indent=2,allow_nan=False)
        out.write("\n")


if __name__ == "__main__":
    args = [Path(arg) for arg in sys.argv[1:]]
    main(args[:-1],args[-1])
