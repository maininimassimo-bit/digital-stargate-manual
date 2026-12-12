"""Replay the preserved fixed-mask test with one additional, frozen external veto."""
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import sys
import tempfile


volume, runtime, detailed, output = map(Path, sys.argv[1:])
root = volume / "BKL046-IC1805-MDW-maschera-fissa-v1"
paths = {
    root / "misura.py": "8b11eee6117a40f202462a03ba621887dea8babe63b05d0b2049cf47b21d8c14",
    root / "riepilogo.json": "92fc158edd52e97443d3ac36a6ed9c540e47d3a919b30c7a7ffb79dd7d37221a",
    root / "protocollo.json": "7f25046113b43c67995e2900ebb14b84dd815eab6557d25488056bb192360ab0",
    volume / "BKL046-IC1805-maschera-IGAPS-v1" / "riepilogo.json":
        "de5a74882f3bb59fc4edc06305e54b8dc495b51d99180c980fd680aee7e2b099",
}


def checked(path):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != paths[path]:
        raise ValueError(f"Pin differs: {path.name}")
    return raw


def exact_once(text, old, new):
    if text.count(old) != 1:
        raise ValueError(f"Frozen edit anchor differs: {old}")
    return text.replace(old, new)


igaps = json.loads(checked(list(paths)[-1]))
cells = {16 * row["y"] + row["x"] for exposure in igaps["exposures"].values()
         for row in exposure["modes"]["halpha"]["samplesByCell"] if any(row["flags"])}
assert len(cells) == 16
source = checked(root / "misura.py").decode("utf-8-sig")
checked(root / "protocollo.json")
source = exact_once(
    source,
    '    design=ctx["design"][:,:3]',
    f"    veto=tracer.copy()\n    veto[{sorted(cells)!r}]=False\n"
    '    assert int(veto.sum())==128\n    design=ctx["design"][:,:3]',
)
source = exact_once(
    source, '    injection=ctx["p"]["injectionPeakADU"]',
    '    assert helper["support"](np,veto,partitions,design,opts)\n'
    '    injection=ctx["p"]["injectionPeakADU"]',
)
source = exact_once(
    source, 'masks={"coverageOnly":coverage,"mdwFixed":tracer,"oracleDiagnostic":oracle}',
    'masks={"coverageOnly":coverage,"mdwFixed":tracer,"mdwIgapsVeto":veto,"oracleDiagnostic":oracle}',
)
source = exact_once(
    source, '("mdwFixed",tracer),("oracleDiagnostic",oracle))}',
    '("mdwFixed",tracer),("mdwIgapsVeto",veto),("oracleDiagnostic",oracle))}',
)
source = exact_once(
    source, 'retainedContaminated=int((tracer&contaminated).sum()))',
    'retainedContaminated=int((tracer&contaminated).sum()),'
    'vetoContaminated=int((veto&contaminated).sum()))',
)
source = exact_once(
    source, 'retainedContaminatedByMDW=data["retainedContaminated"],modes=stats)',
    'retainedContaminatedByMDW=data["retainedContaminated"],'
    'retainedContaminatedAfterVeto=data["vetoContaminated"],modes=stats)',
)

with tempfile.TemporaryDirectory(prefix="ic1805-mdw-veto-") as directory:
    temporary = Path(directory) / "original-shaped.json"
    previous_args = sys.argv
    try:
        sys.argv = [str(root/"misura.py"),str(root),str(volume),str(runtime),str(temporary)]
        exec(compile(source,str(root/"misura.py"),"exec"),{"__name__":"__main__"})
    finally:
        sys.argv = previous_args
    after = json.loads(temporary.read_bytes())
before = json.loads(checked(root / "riepilogo.json"))
assert len(before["trials"]) == len(after["trials"]) == 504
summaries = {}
for old, new in zip(before["trials"],after["trials"],strict=True):
    assert (old["science"],old["profile"]) == (new["science"],new["profile"])
    baseline = {k:v for k,v in new["measures"].items() if k != "mdwIgapsVeto"}
    assert baseline == old["measures"], "Historical rows changed"
for profile, row in after["summary"].items():
    selected = [trial["measures"] for trial in after["trials"] if trial["profile"] == profile]
    assert len(selected) == 72
    modes = {}
    for method in ("offset","plane"):
        paired = [(trial["mdwFixed"]["models"][method],trial["mdwIgapsVeto"]["models"][method])
                  for trial in selected]
        errors = [(abs(a["relativeFluxError"]),abs(b["relativeFluxError"])) for a,b in paired]
        modes[method] = {"baselineJointPass":sum(a["passed"] for a,_ in paired),
                         "combinedJointPass":sum(b["passed"] for _,b in paired),
                         "pairsWithLowerAbsoluteFluxError":sum(b<a for a,b in errors),
                         "medianAbsoluteFluxErrorBefore":median(a for a,_ in errors),
                         "medianAbsoluteFluxErrorAfter":median(b for _,b in errors)}
    summaries[profile] = {
        "retainedContaminatedByMDW": row["retainedContaminatedByMDW"],
        "retainedContaminatedAfterVeto": row["retainedContaminatedAfterVeto"],
        "models": modes,
    }


def publish(path, report):
    with path.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(report, stream, sort_keys=True, indent=2, allow_nan=False)
        stream.write("\n")


after["schema"] = "BKL046_IC1805_MDW_IGAPS_VETO_DETAIL_V1"
publish(detailed, after)
publish(output, dict(schema="BKL046_IC1805_MDW_IGAPS_VETO_SIGNAL_RESPONSE_V1",
    detailedSha256=sha256(detailed.read_bytes()).hexdigest(),
    exactHistoricalMeasurementsReplayed=504, combinedMaskCells=128,
    combinedMaskPassedSpatialSupport=True, rows=summaries, nativeExecutions=0, scientificClosures=0))

