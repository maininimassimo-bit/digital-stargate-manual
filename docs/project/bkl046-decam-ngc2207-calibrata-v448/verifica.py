from hashlib import sha256
import json
from math import isclose, log10
from pathlib import Path
import sys


HERE = Path(__file__).parent
PLAN = "5af42a5831a5e0d3cc3080acc54642dfe81555c3ea5691784834e404dccc0905"
BANDS = ("g", "r")


def checked(path, expected):
    value = path.read_bytes()
    if sha256(value).hexdigest() != expected:
        raise ValueError(f"Pin differs: {path.name}")
    return value


def loaded(path, pin):
    return json.loads(checked(path, pin))


def library(path, pin):
    ns = {"__file__": str(path), "__name__": "pinned_dependency"}
    exec(compile(checked(path, pin), str(path), "exec"), ns)
    return ns


def zero_points(archive, scale, night, ccds, fits):
    assert scale["allCellsPassed"] and not scale["zeroPointsApplied"]
    assert len(scale["exposures"]) == 4
    derived = {}
    for band in BANDS:
        row, = [e for e in archive["exposures"] if e["night"] == night and e["band"] == band]
        pick, = [e for e in row["scienceReductions"] if e["processingStage"] == "skysub"]
        observed = scale["exposures"][f"{night}-{band}"]
        ticket = fits["filesByNight"][night]
        assert observed["derived"]["archiveMd5"] == pick["archiveMd5"]
        assert observed["originalSha256"] == ticket[band+"-sci"]["sha256"]
        assert observed["dqSha256"] == ticket[band+"-dq"]["sha256"]
        assert set(observed["perDetector"]) == set(ccds)
        assert all(cell["passes"] and cell["paired"] == cell["expectedStars"]
                   for cell in observed["perDetector"].values())
        primary = pick["header"]
        assert pick["usablePrimaryZeroPoint"] is True and primary["PHOTREF"] == "PS1"
        assert abs(primary["MAGZERO"]-primary["MAGZPT"]-2.5*log10(pick["identity"]["EXPTIME"])) < .002
        assert pick["identity"]["EXPNUM"] == ticket[band+"-sci"]["identity"]["EXPNUM"]
        derived[band] = {"magzero": primary["MAGZERO"], "magzpt": primary["MAGZPT"],
                         "reference": primary["PHOTREF"], "exposure": pick["identity"]["EXPNUM"],
                         "productMd5": pick["archiveMd5"], "primaryHeaderSha256": pick["fitsPrimarySha256"],
                         "origin": "same-exposure-sky-subtracted"}
    return derived


def check_old(new, old):
    for key in ("heldDetector", "testStars", "trainingStarsByCcd", "status"):
        assert new[key] == old[key]
    for metric, value in new["rawRms"].items():
        assert isclose(value, old["rawRms"][metric], rel_tol=0, abs_tol=1e-10)
    for model, row in new["models"].items():
        assert row["passes"] == old["models"][model]["passes"]
        for metric, value in row["adjustedRms"].items():
            assert isclose(value, old["models"][model]["adjustedRms"][metric], rel_tol=0, abs_tol=1e-10)


def run(destination):
    base = HERE.parent
    plan = loaded(HERE / "protocollo.json", PLAN)
    night = plan["targetNight"]
    archive = loaded(base / "BKL046-DECam-NGC2207-zeropoint-v446/riscontro.json", plan["archiveZeroPoints"])
    scale = loaded(base / "BKL046-DECam-NGC2207-scala-v447/riscontro.json", plan["fluxScale"])
    previous = base / "BKL046-DECam-NGC2207-fotometria-v443"
    old = loaded(previous / "riscontro.json", plan["v443Result"])
    previous_plan = loaded(previous / "protocollo.json", plan["v443Plan"])
    old_photo = loaded(base / "BKL046-DECam-NGC7793-SkyMapper-v438/protocollo.json", previous_plan["v438Plan"])
    v443 = library(previous / "verifica.py", plan["v443Code"])
    assert v443["PLAN"] == old["protocolSha256"] == plan["v443Plan"]
    fitter = library(base / "BKL046-DECam-SkyMapper-CCD-escluso-v410/verifica.py", old_photo["heldCcd"])
    source = base / "BKL046-DECam-NGC2207-differenziale-v444/verifica.py"
    loader = checked(source, plan["source444Code"]).decode()
    stop = loader.index("    centres = {ccd:")
    context = {"__file__": str(source), "__name__": "pinned_v444_loader"}
    exec(compile(loader[:stop]+"    return observed, cohorts, fits_source\n", str(source), "exec"), context)
    assert context["PLAN"] == plan["source444Plan"]
    instrumental, cohorts, fits = context["run"](None)
    assert night not in old["calibratedNights"] and sorted(set(instrumental)-set(old["calibratedNights"])) == [night]
    ccds = previous_plan["ccds"]
    zero = zero_points(archive, scale, night, ccds, fits)
    target_residuals = {
        ccd: {sid: {band: values[band]+zero[band]["magzero"]-cohorts[ccd][sid][band] for band in BANDS}
              for sid, values in by_star.items()}
        for ccd, by_star in instrumental[night].items()
    }
    observed = {**old["commonStarMeasurements"], night: target_residuals}
    days = sorted(observed)
    common = {ccd: sorted(stars, key=int) for ccd, stars in cohorts.items()}
    assert len(days) == 6 and sum(map(len, common.values())) == 590
    nightly, offsets = {}, {}
    for day in days:
        groups = {}
        for ccd in ccds:
            assert observed[day][ccd].keys() == cohorts[ccd].keys()
            groups[ccd] = {sid: {**v, "pairedColor": v["g"]-v["r"]} for sid, v in observed[day][ccd].items()}
        nightly[day] = {ccd: fitter["evaluate_fold"](groups, ccd) for ccd in ccds}
        for ccd, row in nightly[day].items():
            assert row["status"] == "DESCRIPTIVE"
            if day != night:
                check_old(row, old["nightly"][day][ccd])
        offsets[day] = {ccd: row["trainedOffsets"]["g"] for ccd, row in nightly[day].items()}
    programmes = sorted(set(fits["nights"].values()))
    groups = {"sixNights": days, **{p: [day for day in days if fits["nights"][day] == p] for p in programmes}}
    temporal = {name: {ccd: v443["temporal"](subset, ccd, observed, common, offsets) for ccd in ccds}
                for name, subset in groups.items()}
    report = {"schema": "BKL046_DECAM_NGC2207_CALIBRATED_SIX_NIGHTS_RESULT_V1", "protocolSha256": PLAN,
              "nights": fits["nights"], "commonStars": 590, "existingNightsReproduced": 5,
              "recoveredNight": night, "zeroPointProvenance": zero, "nightly": nightly, "temporal": temporal,
              "passedGOnly": sum(row["models"]["gOnly"]["passes"] for result in nightly.values()
                                 for row in result.values()),
              "passedBothBands": sum(row["models"]["bothBands"]["passes"] for result in nightly.values()
                                     for row in result.values()),
              "fitsModified": False, "absoluteCalibrationQualified": False,
              "nativeStarted": False, "scientificClosures": 0}
    with Path(destination).open("x", encoding="utf-8", newline="\n") as out:
        json.dump(report, out, sort_keys=True, indent=2, allow_nan=False)
        out.write("\n")


if __name__ == "__main__":
    run(sys.argv[1])

