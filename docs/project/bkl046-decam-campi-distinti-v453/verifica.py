from hashlib import sha256
import json
from math import isclose
from pathlib import Path
from statistics import median
import sys


HERE = Path(__file__).parent


def checked(path, expected):
    value = path.read_bytes()
    if sha256(value).hexdigest() != expected:
        raise ValueError(f"Pin differs: {path.name}")
    return value


def library(path, source):
    ns = {"__file__": str(path), "__name__": "pinned_dependency"}
    exec(compile(source, str(path), "exec"), ns)
    return ns


def replay(plan, prior, compare, plan452):
    p436 = HERE.parent / "BKL046-DECam-XP-controllo-v436"
    path = p436 / "verifica.py"
    source = checked(path, plan["v436Code"]).decode()
    checked(p436 / "protocollo.json", plan["v436Plan"])
    p451 = HERE.parent / "BKL046-DECam-NGC2207-DR4-v451"
    scope = library(p451 / "verifica.py", checked(p451 / "verifica.py", plan452["v451Code"]))
    settings = json.loads(checked(p451 / "protocollo.json", "a07e3342df2e28fe38917c94fdfcc02b1bee83c831a41448a06e9bf030c8740c"))
    trace, _ = scope["derive"](settings)

    def augmented(xp, runner):
        return scope["weights"](settings, trace, xp, runner)

    swaps = {
        '    solution, made, rejected, received = synthetic':
            '    weights.update(augmented(xp, runner))\n    solution, made, rejected, received = synthetic',
        'for model in weights}': 'for model in ("reference", "instrumentOnly")}',
        '            visits.append({"field": field, "exposures": exposure, "folds": folds})':
            '            visits.append({"field": field, "exposures": exposure, "folds": folds})\n'
            '            captured.append((field, exposure, groups, sky))',
        '    report(Path(destination), {': '    return made, {',
        '        "nativeStarted": False, "scientificClosures": 0,\n    })':
            '        "nativeStarted": False, "scientificClosures": 0,\n    }',
    }
    for old, new in swaps.items():
        assert source.count(old) == 1
        source = source.replace(old, new)
    ns = library(path, source)
    captured = []
    ns.update(augmented=augmented, captured=captured)
    spectra, reproduced = ns["run"]("replay", None)
    assert reproduced == prior
    _, distinct = compare["references"](plan452)
    assert not distinct.keys() & spectra.keys()
    return spectra, captured


def compute(plan, previous, spectra, visits, compare):
    variants = [key for key in next(iter(spectra.values())) if key.startswith("DR4-figure")]
    output = {model: {key: {} for key in variants} for model in ("reference", "instrumentOnly")}
    skipped = {}
    counts = {}
    paired = {}
    for idx, (field, exposures, observed, sky) in enumerate(visits):
        old = previous["visits"][idx]
        assert field == old["field"] and exposures == old["exposures"]
        groups = {ccd: {sid: value for sid, value in group.items()
                        if sid in observed[ccd] and sid in spectra} for ccd, group in sky.items()}
        matched_counts = {ccd: len(group) for ccd, group in groups.items()}
        assert matched_counts == {row["detector"]: row["models"]["reference"]["matched"] for row in old["folds"]}
        name = f"{field}-{idx+1:02}"
        counts[name] = matched_counts
        if min(matched_counts.values()) < plan["minXpPerCcd"]:
            skipped[name] = matched_counts
            continue
        historic = {row["detector"]: row["models"]["reference"]["shiftG"] for row in old["folds"]}
        for model, by_variant in output.items():
            for variant in variants:
                refs = compare["matched"](groups, spectra, variant, model)
                cases, summary = compare["evaluate"]({name: observed}, sky, {name: historic}, refs,
                                                     None, model, False)
                for ccd, cell in cases[name].items():
                    expected, = [row["models"][model] for row in old["folds"] if row["detector"] == ccd]
                    for current, key in (("raw", "rawRms"), ("historicalG", "adjustedRms")):
                        assert all(isclose(v, expected[key][b], rel_tol=0, abs_tol=1e-12)
                                   for b, v in cell["rms"]["XP"][current].items())
                by_variant[variant][name] = summary
                if model == "reference" and variant == "DR4-figure":
                    paired[name] = paired_metrics(cases[name])
    return output, skipped, counts, paired


def paired_metrics(cases):
    stats = {}
    for reference in ("transported", "XP"):
        stats[reference] = {}
        for band in ("g", "r", "pairedColor"):
            rows = [r["rms"][reference] for r in cases.values()]
            deltas = [r["transportedBoth"][band] - r["historicalG"][band] for r in rows]
            stats[reference][band] = {"medianDeltaMag": median(deltas),
                                      "rangeDeltaMag": [min(deltas), max(deltas)],
                                      "improvedRelativeToHistorical": sum(delta < 0 for delta in deltas)}
    return stats


def main(destination):
    protocol = (HERE / "protocollo.json").read_bytes()
    plan = json.loads(protocol)
    p452 = HERE.parent / "BKL046-DECam-NGC2207-stesso-sistema-v452"
    runner = p452 / "verifica.py"
    compare = library(runner, checked(runner, plan["v452Code"]))
    plan452 = json.loads(checked(p452 / "protocollo.json", plan["v452Plan"]))
    p436 = HERE.parent / "BKL046-DECam-XP-controllo-v436"
    prior = json.loads(checked(p436 / "riscontro.json", plan["v436Result"]))
    spectra, captured = replay(plan, prior, compare, plan452)
    assert {field for field, *_ in captured} == set(plan["fields"])
    output, skipped, counts, paired = compute(plan, prior, spectra, captured, compare)
    result = {"schema": "BKL046_DECAM_MATCHED_SYSTEM_DISTINCT_FIELDS_RESULT_V1",
              "protocolSha256": sha256(protocol).hexdigest(), "spectra": len(spectra),
              "visits": len(captured), "counts": counts, "insufficient": skipped,
              "variants": output, "pairedMethodDifferenceByVisit": paired, "historicalReplayIdentical": True,
              "overlapWithNGC2207": 0, "sharesGaiaXpReference": True,
              "nativeStarted": False, "scientificClosures": 0}
    with Path(destination).open("x", encoding="utf-8", newline="\n") as out:
        json.dump(result, out, sort_keys=True, indent=2, allow_nan=False)
        out.write("\n")


if __name__ == "__main__":
    main(sys.argv[1])

