from hashlib import sha256
import json
from math import sqrt
from pathlib import Path
from statistics import mean, median
import sys


HERE = Path(__file__).parent
PLAN = "c5cf6b219453f340960100e54283305a1621cd7f5b8b53eebc622ee2277256d1"
BANDS = ("g", "r")


def checked(path, expected):
    value = path.read_bytes()
    if sha256(value).hexdigest() != expected:
        raise ValueError(f"Pin differs: {path.name}")
    return value


def reference_rms(nights, ccd, relative, corrections):
    g, r, color = [], [], []
    for day in nights:
        g0, r0 = corrections[day]
        for star in relative[day][ccd].values():
            dg, dr = star["g"]-g0, star["r"]-r0
            g.append(dg**2)
            r.append(dr**2)
            color.append((dg-dr)**2)
    return {name: sqrt(mean(values)) for name, values in (("g", g), ("r", r), ("pairedColor", color))}


def evaluate(source, target, observed, cohorts, lib):
    assert set(source).isdisjoint(target)
    centres = {ccd: {sid: {band: median(observed[day][ccd][sid][band] for day in source) for band in BANDS}
                     for sid in stars} for ccd, stars in cohorts.items()}
    relative = {
        day: {ccd: {sid: {band: value[band]-centres[ccd][sid][band] for band in BANDS}
                    for sid, value in stars.items()} for ccd, stars in observed[day].items()}
        for day in target
    }
    output = {}
    for ccd, stars in cohorts.items():
        corrections = lib["offsets"](target, relative, ccd)
        metrics = {}
        for name, offsets in corrections.items():
            metrics[name] = {
                "referenceRms": reference_rms(target, ccd, relative, offsets),
                "temporalRms": lib["score"](target, observed, ccd, stars, offsets),
                "byNight": {day: reference_rms([day], ccd, relative, offsets) for day in target},
                "offsets": offsets,
            }
        baseline = metrics["raw"]
        for key in ("referenceRms", "temporalRms"):
            assert abs(metrics["gray"][key]["pairedColor"]-baseline[key]["pairedColor"]) < 1e-12
            assert metrics["gOnly"][key]["r"] == baseline[key]["r"]
        for name, row in metrics.items():
            for kind in ("referenceRms", "temporalRms"):
                row[kind+"Improved"] = {band: row[kind][band]+1e-12 < baseline[kind][band]
                                       for band in ("g", "r", "pairedColor")}
            row["allBandsImprovedByNight"] = {day: all(row["byNight"][day][band]+1e-12 < baseline["byNight"][day][band]
                                                      for band in ("g", "r", "pairedColor"))
                                             for day in target}
        output[ccd] = {"stars": len(stars), "models": metrics}
    return output


def main(destination):
    protocol = json.loads(checked(HERE / "protocollo.json", PLAN))
    base = HERE.parent / "BKL046-DECam-NGC2207-differenziale-v444"
    prior = json.loads(checked(base / "riscontro.json", protocol["priorResult"]))
    checked(base / "protocollo.json", protocol["priorPlan"])
    old = base / "verifica.py"
    source = checked(old, protocol["priorCode"]).decode()
    stop = source.index("    centres = {ccd:")
    # Reuse the pinned v444 loader and FITS replay up to the point where it returns instrumental values.
    namespace = {"__file__": str(old), "__name__": "pinned_v444_loader"}
    exec(compile(source[:stop] + "    return observed, cohorts, fits_source\n", str(old), "exec"), namespace)
    assert namespace["PLAN"] == protocol["priorPlan"]
    observed, cohorts, fits_source = namespace["run"](None)
    assert sum(map(len, cohorts.values())) == prior["commonStars"] == 590
    nights = fits_source["nights"]
    programmes = sorted(set(nights.values()))
    assert len(programmes) == 2 and len(nights) == 6 and nights == prior["nights"]
    report = {}
    for target, source in (programmes, tuple(reversed(programmes))):
        source_days = sorted(day for day, programme in nights.items() if programme == source)
        target_days = sorted(day for day, programme in nights.items() if programme == target)
        assert len(source_days) == len(target_days) == 3
        report[target] = {"sourceProgramme": source, "sourceNights": source_days, "targetNights": target_days,
                          "detectors": evaluate(source_days, target_days, observed, cohorts, namespace)}
    with Path(destination).open("x", encoding="utf-8", newline="\n") as out:
        json.dump({"schema": "BKL046_DECAM_NGC2207_PROGRAMME_HOLDOUT_RESULT_V1", "protocolSha256": PLAN,
                   "stars": prior["commonStars"], "targetProgrammes": report, "absoluteCalibration": False,
                   "nativeStarted": False, "scientificClosures": 0}, out, indent=2, sort_keys=True, allow_nan=False)
        out.write("\n")


if __name__ == "__main__":
    main(sys.argv[1])

