"""Summarize SMP34 held-out target and exposure coverage for each recovery domain."""
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys

SUMMARY_HELPER = "8410339f881271ddc5effd4ec67909b945cba6baa23687843da2b16e7467204a"


def main(src, prior, dst):
    raw = src.read_bytes()
    doc = json.loads(raw)
    if sha256(prior.read_bytes()).hexdigest() != SUMMARY_HELPER:
        raise ValueError("Frozen summary functions differ")
    stats = runpy.run_path(str(prior))["describe"]
    groups = []
    for domain in ["native", "commonPSF"]:
        for radius in (1.5, 2.5, 3.5):
            pairs = [(case, r) for case in doc["cases"] if case["domain"] == domain
                     for r in case["measurements"] if r["radiusArcsec"] == radius]
            chosen = [(case, r) for case, r in pairs if "models" in r and
                      all("fractionalError" in r["models"][k] for k in ("base", "shiftedWide"))]
            entries = []
            for name in sorted({c["long"] for c,_ in pairs}):
                use = [r for c,r in chosen if c["long"] == name]
                entries.append({"exposure":name, "compared":len(use),
                                **{key:stats([r["models"][key]["fractionalError"] for r in use])
                                   for key in ("base","shiftedWide")}})
            groups.append({"domain":domain, "radiusArcsec":radius, "compared":len(chosen),
                           "tested":len(pairs), "distinctLongWithMeasurements":len({c["long"] for c,_ in chosen}),
                           "visibleOnly":stats([r["visibleOnlyFractionalError"] for _,r in chosen]),
                           **{key:stats([r["models"][key]["fractionalError"] for _,r in chosen])
                              for key in ("base","shiftedWide")},
                           "longExposures":entries})
    result = {"sourceSha256":sha256(raw).hexdigest(),
              "commonFwhmArcsec":doc["commonFwhmArcsec"], "candidatePairs":15,
              "qualifiedPairs":len(doc["stellarCalibrations"]),
              "omittedExposures":doc["omittedExposures"], "omittedPairs":doc["omittedPairs"],
              "scientificClosure":False, "groups":groups}
    with dst.open("x", encoding="utf-8", newline="\n") as f:
        json.dump(result, f, indent=2, allow_nan=False)
        f.write("\n")


if __name__ == "__main__":
    main(*map(Path,sys.argv[1:]))