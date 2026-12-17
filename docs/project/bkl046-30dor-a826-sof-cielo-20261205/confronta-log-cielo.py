"""Compare the executed A826 sky-recipe log with the pinned ESO reference."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re

ESO_LOG = "c2caec4efa2dd221b70891f1b3b0bd3e234b4c96b74d2f5f64e62d29a75a1b39"
PREFIX = "[MUSE.2014-08-19T08:39:12.569_sky.rblog]"
DEFINITIONS = {
    "cubeXYZ": (r"Output cube size (\d+) x (\d+) x (\d+) \(fit to data\)", int),
    "cosmicRejection": (r"Using (\w+) statistics \(([\d.]+) sigma level\) for cosmic-ray rejection", str),
    "drizzlePixfracAndLoopDistance": (
        r'Starting resampling, using method "drizzle" \(pixfrac f=([\d.]+),([\d.]+),([\d.]+), loop distance ld=(\d+)\)', float
    ),
    "skyMaskBounds": (r"Creating sky mask for pixels between minimum \(([-+\deE.]+)\) and threshold \(([-+\deE.]+)\)", float),
    "skyRefractionOffsetAngstrom": (r"refraction index=.*offset=([-+\d.eE]+) Angstrom", float),
    "skySubtractedSlices": (r"Starting sky subtraction of (\d+) slices", int),
    "recipeSeconds": (r"Recipe operation\(s\) took\s+([\d.eE+-]+) seconds to complete\.", float),
}


def observations(path, historical):
    raw = path.read_bytes()
    digest = sha256(raw).hexdigest()
    if historical and digest != ESO_LOG:
        raise ValueError("Historical log checksum differs")
    text = [(line_no, line) for line_no, line in enumerate(raw.decode().splitlines(), 1)
            if not historical or line.startswith(PREFIX)]
    values = {}
    for key, (pattern, cast) in DEFINITIONS.items():
        matches = [(number, match) for number, line in text if (match := re.search(pattern, line))]
        if len(matches) > 1:
            raise ValueError(f"{key}: ambiguous log value")
        if matches:
            number, match = matches[0]
            values[key] = {"line": number, "value": [cast(value) for value in match.groups()]}
        else:
            values[key] = None

    starts = [n for n, line in text if line.endswith("Starting master sky fit")]
    ends = [n for n, line in text if line.endswith("Master sky fit finished successfully.")]
    errors = [{"line": n, "code": int(m[1])} for n, line in text
              if (m := re.search(r"Master sky fit failed with error code (\d+):", line))]
    if errors:
        fit = "NOT_CONVERGED"
    elif len(starts) == len(ends) == 1 and starts[0] < ends[0]:
        fit = "CONVERGED_IN_RECIPE_LOG"
    else:
        fit = "NO_UNAMBIGUOUS_RESULT"
    lsf = [{"line": n, "leaf": m[1].rsplit("/", 1)[-1]} for n, line in text
           if (m := re.search(r'Loaded \(merged\) slice LSF params from "([^"]+)"', line))]
    return {"logSha256": digest, "metrics": values, "fitState": fit,
            "fitStartLines": starts, "fitEndLines": ends, "fitErrors": errors, "legacyLsfFiles": lsf}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("historical", type=Path)
    parser.add_argument("archive", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--pilot", action="store_true")
    args = parser.parse_args()
    before = observations(args.historical, historical=True)
    after = observations(args.archive / "execution.log", historical=False)
    products = json.loads((args.archive / "verifica-cielo.json").read_bytes())
    channels = [23,24] if args.pilot else list(range(1,25))
    if (before["fitState"] != "CONVERGED_IN_RECIPE_LOG" or any(
        before["metrics"][x] is None for x in DEFINITIONS
    )):
        raise ValueError("Historical reference is incomplete")
    if (products["fitState"] != after["fitState"] or products["usedIfus"] != channels or
        (not args.pilot and not products["fullManifestSha256"])):
        raise ValueError("Execution log and verified FITS inventory disagree")
    matches = {}
    for key in ("cubeXYZ","cosmicRejection","drizzlePixfracAndLoopDistance","skySubtractedSlices"):
        old, new = before["metrics"][key], after["metrics"][key]
        matches[key] = None if old is None or new is None else old["value"] == new["value"]
    result = {
        "scope": "two IFUs in restricted band" if args.pilot else "24 IFUs over full calibrated band",
        "historical": before,
        "execution": after,
        "executedIfus": len(channels),
        "logMetricMatches": matches,
        "originalSkyProductsCompared": False,
        "scientificEquivalenceVerified": False,
    }
    with args.output.open("x", encoding="utf-8", newline="\n") as out:
        json.dump(result, out, sort_keys=True, indent=2)
        out.write("\n")


if __name__ == "__main__":
    main()