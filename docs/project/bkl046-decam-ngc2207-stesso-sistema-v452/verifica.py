from hashlib import sha256
import json
from math import isclose, sqrt
from pathlib import Path
from statistics import mean, median
import sys


HERE = Path(__file__).parent
BANDS = ("g", "r")
METRICS = (*BANDS, "pairedColor")


def checked(path, expected):
    value = path.read_bytes()
    if sha256(value).hexdigest() != expected:
        raise ValueError(f"Pin differs: {path.name}")
    return value


def library(path, source):
    context = {"__file__": str(path), "__name__": "pinned_dependency"}
    exec(compile(source, str(path), "exec"), context)
    return context


def references(plan):
    parent = HERE.parent / "BKL046-DECam-NGC2207-DR4-v451"
    path = parent / "verifica.py"
    source = checked(path, plan["v451Code"]).decode()
    old = '        return output\n'
    assert source.count(old) == 1
    source = source.replace(old, '        captured.update(samples=samples, spectra=made)\n' + old)
    scope = library(path, source)
    scope["captured"] = {}
    holder = HERE / ".replay-v451.json"
    if holder.exists():
        raise FileExistsError(holder)
    try:
        scope["main"](holder)
        assert holder.read_bytes() == checked(parent / "riscontro.json", plan["v451Result"])
    finally:
        if holder.is_file():
            holder.unlink()
    return scope["captured"]["samples"], scope["captured"]["spectra"]


def matched(groups, spectra, variant, model):
    sky = {}
    for ccd, stars in groups.items():
        sky[ccd] = {}
        for sid, obs in stars.items():
            item = spectra[sid]
            science, figure = item[model]["ab"], item[variant]["ab"]
            sky[ccd][sid] = {"observed": obs, "XP": science,
                            "transported": {band: obs[band]+science[band]-figure[band] for band in BANDS}}
    return sky


def residuals(observed, cohorts, refs):
    out = {}
    for ccd, stars in refs.items():
        out[ccd] = {sid: {band: observed[ccd][sid][band]+cohorts[ccd][sid][band] for band in BANDS}
                    for sid in stars}
        for sid, row in stars.items():
            assert row["observed"] == {band: cohorts[ccd][sid][band] for band in BANDS}
    return out


def offsets(res, refs, excluded, endpoint):
    values = [tuple(row[b]-refs[ccd][sid][endpoint][b] for b in BANDS)
              for ccd, group in res.items() if ccd != excluded for sid, row in group.items()]
    return dict(zip(BANDS, (median(column) for column in zip(*values)), strict=True))


def rms(samples, refs, endpoint, shift):
    values = []
    for sid, obs in samples.items():
        g, r = (obs[band]-refs[sid][endpoint][band]-shift.get(band, 0) for band in BANDS)
        values.append((g, r, g-r))
    return dict(zip(METRICS, (sqrt(mean(value**2 for value in column)) for column in zip(*values)), strict=True))


def paired_change(left, right):
    return {key: right[key] < left[key] for key in METRICS}


def evaluate(observed, cohorts, fits, refs, previous, model, check_history):
    nights = {}
    for day, groups in observed.items():
        magnitude = residuals(groups, cohorts, refs)
        nights[day] = {}
        for ccd, values in magnitude.items():
            training = {key: len(rows) for key, rows in magnitude.items() if key != ccd}
            assert len(values) >= 3 and len(training) == 3 and min(training.values()) >= 3
            matched_observed = offsets(magnitude, refs, ccd, "observed")
            matched_transported = offsets(magnitude, refs, ccd, "transported")
            transfers = {"raw": {}, "historicalG": {"g": fits[day][ccd]},
                         "observedG": {"g": matched_observed["g"]}, "observedBoth": matched_observed,
                         "transportedG": {"g": matched_transported["g"]}, "transportedBoth": matched_transported}
            endpoints = {}
            for endpoint in ("observed", "transported", "XP"):
                metrics = {key: rms(values, refs[ccd], endpoint, shift) for key, shift in transfers.items()}
                endpoints[endpoint] = metrics
            if check_history:
                old = previous["nights"][day][ccd][model]
                assert old["matched"] == len(values)
                for k, label in (("raw", "rawRms"), ("historicalG", "adjustedRms")):
                    assert all(isclose(endpoints["XP"][k][b], old[label][b], abs_tol=1e-12, rel_tol=0)
                               for b in METRICS)
            nights[day][ccd] = {"matched": len(values), "training": training, "shifts": transfers, "rms": endpoints}
    folds = [value for entries in nights.values() for value in entries.values()]
    summary = {}
    for endpoint in ("observed", "transported", "XP"):
        summary[endpoint] = {}
        for meth in ("historicalG", "observedG", "observedBoth", "transportedG", "transportedBoth"):
            deltas = [paired_change(cell["rms"][endpoint]["raw"], cell["rms"][endpoint][meth]) for cell in folds]
            def passed(row, cell):
                preserve_r = cell["rms"][endpoint][meth]["r"] == cell["rms"][endpoint]["raw"]["r"]
                return row["g"] and row["pairedColor"] and (row["r"] if meth.endswith("Both") else preserve_r)
            summary[endpoint][meth] = {"allRequiredImproved": sum(passed(row, cell) for row, cell in zip(deltas, folds)),
                                       "improvedByMetric": {band: sum(row[band] for row in deltas) for band in METRICS}}
    return nights, summary


def main(destination):
    protocol = (HERE / "protocollo.json").read_bytes()
    plan = json.loads(protocol)
    p448 = HERE.parent / "BKL046-DECam-NGC2207-calibrata-v448"
    source = checked(p448 / "verifica.py", plan["v448Code"]).decode()
    prefix, _, _ = source.partition("    programmes = sorted(")
    assert prefix != source
    loader = library(p448 / "verifica.py", prefix+"    return observed, cohorts, offsets, zero\n")
    observed, cohorts, historic, zero = loader["run"](None)
    record = json.loads(checked(p448 / "riscontro.json", plan["v448Result"]))
    assert len(observed) == plan["nights"] and zero == record["zeroPointProvenance"]
    xp_root = HERE.parent / "BKL046-DECam-NGC2207-XP-v449"
    previous = json.loads(checked(xp_root / "riscontro.json", plan["v449Result"]))
    samples, spectra = references(plan)
    pooled = samples.pop("pooled")
    assert set(pooled) == set(spectra) and len(pooled) == previous["qualified"] == plan["matchedStars"]
    variants = [key for key in next(iter(spectra.values())) if key.startswith("DR4-figure")]
    sensitivity = {}
    details = {}
    for model in ("reference", "instrumentOnly"):
        sensitivity[model] = {}
        for variant in variants:
            refs = matched(samples, spectra, variant, model)
            cases, summary = evaluate(observed, cohorts, historic, refs, previous, model, variant == "DR4-figure")
            assert sum(map(len, cases.values())) == plan["folds"]
            sensitivity[model][variant] = summary
            if variant == "DR4-figure":
                details[model] = cases
    result = {"schema": "BKL046_DECAM_NGC2207_MATCHED_SYSTEM_RESULT_V1",
              "protocolSha256": sha256(protocol).hexdigest(), "matchedStars": len(spectra),
              "folds": plan["folds"], "nights": len(observed), "centralDetails": details,
              "variants": sensitivity, "legacyXpReproduced": True, "sharedGaiaXP": True,
              "scientificClosures": 0, "nativeStarted": False}
    with Path(destination).open("x", encoding="utf-8", newline="\n") as out:
        json.dump(result, out, sort_keys=True, indent=2, allow_nan=False)
        out.write("\n")


if __name__ == "__main__":
    main(sys.argv[1])

