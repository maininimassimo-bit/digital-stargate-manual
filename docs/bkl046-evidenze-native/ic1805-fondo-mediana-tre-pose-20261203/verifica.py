"""Compare a fixed median-of-three causal estimator against the two pinned policies."""
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import sys
import tempfile


source_path, baseline_path, historical_root, runtime, detailed, output = map(Path, sys.argv[1:])
pins = {
    source_path: "3a8d6d9ac2168cff88ea9cbafa317d454c7763b019db94e4ad827620b23720a0",
    baseline_path: "3067b28233c9aff766354af810814ca842cf9980f7a246b452b87b15ebf3c8c8",
}


def pinned(path):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != pins[path]:
        raise ValueError(f"Pin differs: {path.name}")
    return raw


raw = pinned(source_path).decode("utf-8-sig")
before = json.loads(pinned(baseline_path))
anchor = '    entry["methods"]={key:context["residual"](med,coef) for key,coef in coefficients.items()}'
extension = """    if len(before)>2:
        guides=before[-3:]
        coefficients["medianEarlierThree"]={
            label:np.median(np.stack([fits_by_pair[ref,i][label] for i in guides]),axis=0)
            for label in persist
        }
        entry["medianGuideFrames"]=guides
"""
assert raw.count(anchor) == 1
with tempfile.TemporaryDirectory(prefix="ic1805-causal-median-") as directory:
    temporary = Path(directory) / "replay.json"
    previous_args = sys.argv
    try:
        sys.argv = [str(source_path),str(historical_root),str(runtime),str(temporary)]
        exec(compile(raw.replace(anchor, extension + anchor),str(source_path),"exec"),
             {"__name__":"__main__"})
    finally:
        sys.argv = previous_args
    after = json.loads(temporary.read_bytes())


def improves(a,b):
    return b["median"]<=.9*a["median"] and b["p90"]<=a["p90"]


assert len(before["rows"]) == len(after["rows"]) == 72
kept = []
for old, new in zip(before["rows"],after["rows"],strict=True):
    original = dict(new)
    guides = original.pop("medianGuideFrames", None)
    if guides:
        assert len(set(guides)) == 3 and new["target"] not in guides and new["reference"] not in guides
        original["methods"] = {name:row for name,row in new["methods"].items()
                               if name!="medianEarlierThree"}
        original["fixedModelInjectionsPassed"] -= 14
        kept.append(new)
    assert original == old
assert kept
rows = {}
for model in ("plane","offset"):
    areas = [f for f in kept[0]["methods"]["lastEarlier"] if f != "all"]
    results = {}
    for baseline in ("lastEarlier","trendEarlier"):
        pairs = [(r["methods"][baseline],r["methods"]["medianEarlierThree"]) for r in kept]
        results[baseline] = {
            "wholeFieldImproved": sum(improves(a["all"][model],b["all"][model]) for a,b in pairs),
            "allRegionsImproved": sum(all(improves(a[f][model],b[f][model]) for f in areas) for a,b in pairs),
            "medianOfWholeFieldMedianAbsoluteResidualBeforeADU": median(a["all"][model]["median"] for a,_ in pairs),
            "medianOfWholeFieldMedianAbsoluteResidualAfterADU": median(b["all"][model]["median"] for _,b in pairs),
        }
    rows[model] = results


def write(path, report):
    with path.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(report, stream, sort_keys=True, indent=2, allow_nan=False)
        stream.write("\n")


write(detailed, {"schema":"BKL046_IC1805_CAUSAL_MEDIAN3_DETAIL_V1","rows":kept})
write(output, dict(schema="BKL046_IC1805_CAUSAL_MEDIAN3_BACKGROUND_V1",
                  baselineExactReplayRows=72, matchedCausalPairs=len(kept), comparisons=rows,
                  fixedModelInjectionChecks=len(kept)*14, useOfTargetPixelValuesInFit=False,
                  detailedSha256=sha256(detailed.read_bytes()).hexdigest(),
                  scientificClosures=0,nativeExecutions=0))

