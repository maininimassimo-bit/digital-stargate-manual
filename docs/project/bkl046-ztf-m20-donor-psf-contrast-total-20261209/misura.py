"""Replay both fitted components of the ZTF donor-width model and compare with PS1."""
from collections import defaultdict
from hashlib import sha256
import json
from math import log10
from pathlib import Path
from statistics import median
import sys
import tempfile


def pinned(path, digest):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != digest:
        raise ValueError(f"Hash mismatch: {path.name}")
    return raw


def unique(rows, key):
    index = {key(row): row for row in rows}
    if len(index) != len(rows):
        raise ValueError("Duplicate input key")
    return index


def total(faint, bright):
    return -2.5 * log10(10**(-.4*faint) + 10**(-.4*bright))


def model_metrics(rows, label, endpoint):
    grouped = defaultdict(list)
    for row in rows:
        grouped[row["faint"]].append(row)
    report = []
    for faint, samples in sorted(grouped.items()):
        before = median(abs(row["metrics"]["nominal"][endpoint]) for row in samples)
        after = median(abs(row["metrics"][label][endpoint]) for row in samples)
        report.append(dict(faint=faint, visits=len(samples), nominal=before, candidate=after, change=after - before))
    changes = [r["change"] for r in report]
    return dict(pairs=len(changes), improved=sum(v < -1e-10 for v in changes),
                worsened=sum(v > 1e-10 for v in changes), tied=sum(abs(v) <= 1e-10 for v in changes),
                medianDeltaMag=median(changes), pairsDetail=report)


def main(donor, prior, catalog, isolated, observed, orion, *tail):
    *inputs, output = tail
    root = Path(__file__).parent
    authority = "674308295980622ddd474f8e61451994ae607266b3f7562608e7726698554610"
    plan = json.loads(pinned(root / "protocollo.json", authority))
    engine = donor / "misura.py"
    source = pinned(engine, plan["donorEngine"]).decode()
    expected = json.loads(pinned(donor / "riscontro.json", plan["donorReceipt"]))
    faint_trial = json.loads(pinned(prior / "riscontro.json", plan["priorFaintReceipt"]))
    reference = json.loads(pinned(catalog / "riscontro.json", plan["contrastReceipt"]))
    original = json.loads(pinned(observed / "riscontro.json", plan["observedReceipt"]))
    marker = 'return dict(status="OK",width=factor,rms=float(np.sqrt(np.mean((pixels-design @ coef)**2))),'
    if source.count(marker) != 1:
        raise ValueError("Fit replay boundary differs")
    changed = source.replace(marker, marker + '\n                brightMagnitude=float(zp-2.5*np.log10(float(coef[1]))) if coef[1]>0 else None,')
    functions = {"__file__": str(engine), "__name__": "both_components"}
    exec(compile(changed, str(engine), "exec"), functions)
    temp_root = Path(tempfile.gettempdir()).resolve(strict=True)
    with tempfile.TemporaryDirectory(prefix="bkl046-psf-companion-", dir=temp_root) as tmp:
        scratch = Path(tmp).resolve(strict=True)
        if scratch.parent != temp_root or not scratch.name.startswith("bkl046-psf-companion-"):
            raise ValueError("Unexpected temporary directory")
        observed_report = scratch / "fit.json"
        functions["transfer"](observed_report, donor, isolated, observed, orion, *inputs)
        replay = json.loads(observed_report.read_bytes())
    projected = dict(replay, stamps=[dict(row, models={
        label: {k: v for k, v in model.items() if k != "brightMagnitude"}
        for label, model in row["models"].items()}) for row in replay["stamps"]])
    if projected != expected:
        raise ValueError("Existing frozen donor receipt did not reproduce")
    catalog_rows = unique(reference["observations"], lambda row: (row["faint"], row["visit"]))
    faint_rows = unique(faint_trial["observations"], lambda row: (row["faint"], row["visit"]))
    candidates = unique(original["candidates"], lambda row: row["faint"])
    prior_bright = {(pair["faint"], visit): row["brightJointMag"] for visit, fits in original["fits"].items()
                    for pair, row in zip(original["candidates"], fits, strict=True) if row["status"] == "OK"}
    cases = []
    exclusions = []
    for row in replay["stamps"]:
        key = (row["faint"], row["visit"])
        cat = catalog_rows[key]
        faint_before = faint_rows[key]
        ref_faint, ref_bright = candidates[row["faint"]]["magnitudes"]
        ref_contrast = ref_faint - ref_bright
        ref_total = total(ref_faint, ref_bright)
        scalar = reference["zeroPoints"][row["visit"]]["offset"]
        if cat["status"] != "COMPARED":
            raise ValueError("Unexpected PS1 comparison state")
        metrics = {}
        for label, fit in row["models"].items():
            faint, bright = fit["faintMagnitude"], fit["brightMagnitude"]
            if None in (faint, bright):
                continue
            metrics[label] = dict(contrast=(faint - bright) - ref_contrast,
                                  total=total(faint, bright) + scalar - ref_total,
                                  faint=faint + scalar - ref_faint, brightMagnitude=bright, faintMagnitude=faint)
        if metrics["nominal"]["brightMagnitude"] != prior_bright[key]:
            raise ValueError("Nominal bright magnitude did not reproduce")
        for a, b in ((metrics["nominal"]["contrast"], cat["jointContrast"]),
                     (metrics["nominal"]["total"], cat["adjustedJointTotal"]),
                     (metrics["nominal"]["faint"], cat["adjustedFaintJoint"])):
            if abs(a - b) > 1e-12:
                raise ValueError("Nominal reference residual did not reproduce")
        for label in ("global", "local"):
            if label in metrics and metrics[label]["faint"] != faint_before["models"][label]["residual"]:
                raise ValueError("Previous faint residual did not reproduce")
        result = dict(faint=row["faint"], visit=row["visit"], separationArcsec=row["separation"], metrics=metrics)
        (cases if len(metrics) == 3 else exclusions).append(result)
    if len(cases) + len(exclusions) != 287:
        raise ValueError("Fit support differs")
    strata = []
    for i, (low, high) in enumerate(plan["strataArcsec"]):
        selected = [row for row in cases if low <= row["separationArcsec"] < high
                    or (i == len(plan["strataArcsec"]) - 1 and row["separationArcsec"] == high)]
        arms = {label: {metric: model_metrics(selected, label, metric) for metric in ("contrast", "total")}
                for label in ("global", "local")}
        strata.append(dict(separationArcsec=[low, high], stamps=len(selected),
                           pairs=len({row["faint"] for row in selected}), arms=arms))
    report = dict(schema=plan["schema"], protocolSha256=authority, commonStamps=len(cases), nonpositiveModels=exclusions,
                  priorPixelFitsReproduced=True, priorCatalogEstimatesReproduced=True, calibratedAbsoluteFlux=False,
                  strata=strata, observations=cases, nativeExecutions=0, scientificClosures=0)
    with output.open("x", encoding="utf-8", newline="\n") as writer:
        json.dump(report, writer, sort_keys=True, indent=2, allow_nan=False)
        writer.write("\n")


if __name__ == "__main__":
    main(*(Path(x) for x in sys.argv[1:]))
