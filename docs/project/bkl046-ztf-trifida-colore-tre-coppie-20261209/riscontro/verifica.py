"""Apply the pinned zero-point and color comparison to all three Trifid pairs."""
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys
import warnings

from astropy.io.fits import getheader
from erfa import ErfaWarning


WORKSPACE = Path(__file__).resolve().parents[1]
ZEROS = WORKSPACE / "BKL046-ZTF-Trifida-ZeroPoint-20261209"
THIRD = WORKSPACE / "BKL046-ZTF-Trifida-Terza-Coppia-20261209"


def main(root):
    source = ZEROS / "verifica.py"
    if sha256(source.read_bytes()).hexdigest() != "cc4ef8e69e18f450ab5bc0250305346f4a7e12782a57c3843dc45f483b08390b":
        raise ValueError("Frozen comparison differs")
    api = runpy.run_path(str(source))
    old = json.loads(api["read"](ZEROS / "riscontro.json",
                    "eed789b34bcf8aa5c43d1ea7ab0450099509879876b4768bc070315d491e6b9e"))
    if api["main"](root) != old:
        raise ValueError("Two-pair colour result did not reproduce")
    first = json.loads(api["read"](api["OLD"] / "riscontro.json",
                      "b406d8bda37f35885b4a4b14f672d4d6e01678a54900d7592c1e7354098a5ee9"))["result"]
    second = json.loads(api["read"](api["REPEAT"] / "riscontro.json",
                       "a7cc466dcd951d6cb7d07d66be11367652d5ec371c73ba221a5878befbc435d3"))["result"]
    third = json.loads(api["read"](THIRD / "riscontro.json",
                      "41cbd81d6fe757b044bec8bdea54ddd3da650846519acf6e52c9d348de769ea7"))
    headers = dict(old["headerByExposure"])
    for row in third["receipt"]["accepted"]:
        if row["role"] != "sciimg":
            continue
        path = THIRD / row["directory"] / row["file"]
        api["read"](path, row["sha256"])
        hdr = getheader(path)
        stamp = row["stamp"]
        if "".join(hdr["PCOLOR"].lower().split()) != "g-r" or stamp not in hdr["FILENAME"] or stamp in headers:
            raise ValueError("Colour definition or independent exposure differs")
        headers[stamp] = {"zero": float(hdr["MAGZP"]), "coefficient": float(hdr["CLRCOEFF"]),
                          "uncertainty": float(hdr["MAGZPUNC"]), "sha256": row["sha256"]}
    pairs = (first, second, third["result"]["result"])
    nights = {stamp[:8] for pair in pairs for stamp in pair["referenceIds"]}
    if len(nights) != 6 or any(pair["state"] != "COMPLETE" for pair in pairs):
        raise ValueError("Expected three complete independent night pairs")
    ids = set.union(*(api["selected_ids"](pair) for pair in pairs))
    colours, rejected, full = api["match_ps1"](api["load_gaia"](root, ids))
    if any(colours.get(key) != row for key, row in old["colourMatches"].items()):
        raise ValueError("An existing Gaia/PS1 match changed")
    deltas = []
    for pair in pairs:
        left, right = (headers[stamp] for stamp in pair["referenceIds"])
        deltas.append((right["zero"] - left["zero"], right["coefficient"] - left["coefficient"]))
    groups = []
    for group, folds in enumerate(zip(*(pair["comparison"]["folds"] for pair in pairs), strict=True)):
        if any(fold["trainingGroup"] != group for fold in folds):
            raise ValueError("Frozen partition differs")
        common = set.intersection(*({row["id"] for row in fold["test"]} for fold in folds))
        separate, shared = [], []
        for fold, (z, c) in zip(folds, deltas, strict=True):
            separate.append(api["compare"](fold["test"], z, c, colours))
            shared.append(api["compare"]([row for row in fold["test"] if row["id"] in common], z, c, colours))
        groups.append({"group": group, "commonStars": len(common), "commonColourMatches": len(common & colours.keys()),
                       "separatePairs": separate, "commonPairs": shared})
    return {"schema": "BKL046_ZTF_TRIFID_THREE_PAIR_COLOUR_COMPARISON_V1", "baselineReproduced": True,
            "headerByExposure": headers, "nights": len(nights), "groups": groups,
            "ps1Rows": full, "uniqueColourMatches": len(colours), "colourRejections": len(rejected),
            "absoluteFluxValidation": False, "nativeExecutions": 0, "scientificClosure": False}


if __name__ == "__main__":
    warnings.filterwarnings("ignore", category=ErfaWarning)
    print(json.dumps(main(Path(sys.argv[1])), sort_keys=True, allow_nan=False))