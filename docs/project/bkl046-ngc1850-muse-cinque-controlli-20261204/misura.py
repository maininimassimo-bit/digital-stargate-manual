"""Replay the frozen extraction and compare the target with ten observed gaps."""
from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path
import sys

archive, work, runtime, support, out = map(Path, sys.argv[1:6])
manifest_pin = sys.argv[6]
prior = archive / "BKL046-NGC1850-MUSE-controlli-campo-esteso-20261204"
parent = archive / "BKL046-NGC1850-MUSE-spettri-controlli-20261204" / "misura.py"

def checked(path, expected):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != expected:
        raise ValueError(f"Pinned input differs: {path.name}")
    return raw

selection = json.loads(checked(prior / "riscontro.json",
    "d215905e9a7458b4651c4125645e9f511cce2b9d524bfa84d7fb4deeb81e73d0"))
strict = json.loads(checked(prior / "riscontro-spettri.json",
    "ec229acd56844bd61cad9c40eca6f8a1d119b8bdfefece2af5266c061f9a07bc"))
manifest = json.loads(checked(work / "acquisizione-spettri.json", manifest_pin))
controls = {row["sourceId"]:row for row in selection["rows"] if
            row["sourceId"] in selection["widerEligibleCommon"] and row["deltaG"] <= 1}
if len(controls) != 5 or {row["sourceId"] for row in manifest["cutouts"]} != set(controls):
    raise ValueError("Frozen continuum roster differs")
for cut in manifest["cutouts"]:
    row = controls[cut["sourceId"]]
    if (row["g"] != cut["g"] or
            row["visits"][cut["product"]]["spectralCutoutCenterWorld"] != cut["center"]):
        raise ValueError("Changed independently selected center or magnitude")

source = checked(parent, "22cbdeab85a6e3862f44efd534899bac596d32a997f8786195d754a43a489f5b").decode("utf-8-sig")
for old, new in [
    ('ded02ac1e4616fbe29f3c2d39f0140cb1d160e248d507e6e5189fd3cbb604b74', manifest_pin),
    ('work/"acquisizione.json"', 'work/"acquisizione-spettri.json"'),
    ('len(sample) != 3 or len(cutouts) != 12', 'len(sample) != 5 or len(cutouts) != 20'),
]:
    if source.count(old) != 1:
        raise ValueError("Frozen evaluator adaptation boundary differs")
    source = source.replace(old, new)

sys.argv = [str(parent), *map(str, (archive, work, runtime, support, out))]
scope = {"__file__":str(parent), "__name__":"muse_five_controls"}
exec(compile(source, str(parent), "exec"), scope)
scope["main"]()

result = json.loads(out.read_bytes())
prior_rows = {(row["product"], row["model"]):row for row in strict["rows"]}
for pid, models in strict["extracted"].items():
    for sid, spectra in models.items():
        if result["extracted"][pid][sid] != spectra:
            raise ValueError("The two strict control extractions did not replay exactly")
common = set.intersection(*(set(row["controlLogChanges"]) for row in result["rows"]))
rows = []
for current in result["rows"]:
    key = current["product"], current["model"]
    older = prior_rows[key]
    changes = current["controlLogChanges"]
    target = abs(current["targetPairLog"])
    if (len(changes) < 4 or current["targetPairLog"] != older["targetPairLog"]
            or any(changes[sid] != val for sid, val in older["controlLogChanges"].items())):
        raise ValueError("Target, coverage or strict control did not replay exactly")
    pairs = list(combinations(sorted(changes), 2))
    gaps = {a + "/" + b: abs(changes[a]-changes[b]) for a,b in pairs}
    ranks = {omitted:sum(target > abs(changes[a]-changes[b])
                        for a,b in pairs if omitted not in (a,b)) for omitted in changes}
    common_gaps = [abs(changes[a]-changes[b]) for a,b in pairs if {a,b} <= common]
    rows.append(dict(product=key[0], utc=current["utc"], model=key[1], absTargetLog=target,
                     absControlPairGapsLog=gaps, eligibleControls=sorted(changes),
                     ineligibleControls=current["ineligibleControls"], pairCount=len(pairs),
                     fixedCommonPairCount=len(common_gaps), fixedCommonPairGapsBelow=sum(target > v for v in common_gaps),
                     gapsBelowTarget=sum(target > v for v in gaps.values()),
                     gapsEqualTarget=sum(target == v for v in gaps.values()), gapsBelowByOmittedControl=ranks,
                     strictPairOutside=older["targetPairExceedsAllControlGaps"]))
summary = []
for pid in sorted({row["product"] for row in rows}):
    visit = [row for row in rows if row["product"]==pid]
    summary.append(dict(product=pid, utc=visit[0]["utc"],
                        allEligible=sum(r["gapsBelowTarget"]==r["pairCount"] for r in visit),
                        fixedCommon=sum(r["fixedCommonPairGapsBelow"]==r["fixedCommonPairCount"] for r in visit),
                        anyOmission=sum(max(r["gapsBelowByOmittedControl"].values())==len(list(combinations(r["eligibleControls"][:-1], 2))) for r in visit),
                        everyOmission=sum(min(r["gapsBelowByOmittedControl"].values())==len(list(combinations(r["eligibleControls"][:-1], 2))) for r in visit),
                        originalTwo=sum(r["strictPairOutside"] is True for r in visit),
                        pairRanks=[[r["gapsBelowTarget"],r["pairCount"]] for r in visit]))
audit = dict(schema="BKL046_NGC1850_FIVE_CONTROL_PAIR_RANKS_V1", controls=sorted(controls), commonEligibleControls=sorted(common),
             strictSpectraReplayedExactly=True, manifestSha256=manifest_pin,
             extractionSha256=sha256(out.read_bytes()).hexdigest(), summaries=summary, rows=rows,
             ranksDescriptiveOnly=True, independentSpectrum617=False, scientificClosures=0)
ranks_path = out.with_name(out.stem+"-ranghi.json")
with ranks_path.open("x", encoding="utf-8", newline="\n") as f:
    print(json.dumps(audit, indent=2, sort_keys=True), file=f)
print(json.dumps(summary))

