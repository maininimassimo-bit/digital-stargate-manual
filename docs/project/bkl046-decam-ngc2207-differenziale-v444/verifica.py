from contextlib import ExitStack
from hashlib import file_digest, sha256
import json
from math import sqrt
from pathlib import Path
from statistics import mean, median
import sys


HERE = Path(__file__).parent
PLAN = "363bf8742aa7a92e0107320d9ebcdcb340eb1325eba0607ecdc868f761843569"
FITS = Path(r"U:\coordinatore-r4-bkl046\BKL046-DECam-NGC2207-FITS-v442")
BANDS = ("g", "r")


def checked(path, expected):
    value = path.read_bytes()
    if sha256(value).hexdigest() != expected:
        raise ValueError(f"Pin differs: {path.name}")
    return value


def loaded(path, pin):
    return json.loads(checked(path, pin))


def library(path, pin, virtual=None):
    ns = {"__file__": str(virtual or path), "__name__": "pinned_dependency"}
    exec(compile(checked(path, pin), str(path), "exec"), ns)
    return ns


def measure(night, files, cohorts, photo, evaluate, settings, prior):
    observed = {}
    with ExitStack() as stack:
        frames = {}
        for role, record in files.items():
            path = FITS / record["file"]
            with path.open("rb") as stream:
                assert file_digest(stream, "sha256").hexdigest() == record["sha256"]
            frames[role] = stack.enter_context(photo["fits"].open(path, lazy_load_hdus=False, memmap=False))
        for ccd, stars in cohorts.items():
            observed[ccd] = {sid: {} for sid in stars}
            for band in BANDS:
                image = frames[band+"-sci"]
                hdu = image[ccd]
                wcs, (height, width), *bounds = photo["geometry"](hdu.header)
                sat = min(hdu.header[key] for key in ("SATURATA", "SATURATB"))
                frame = (hdu.data, frames[band+"-dq"][ccd].data, sat, {})
                zero = hdu.header.get("MAGZERO", image[0].header.get("MAGZERO"))
                if night in prior:
                    assert isinstance(zero, (float, int))
                else:
                    assert zero is None
                coords = [[star["ra"], star["dec"]] for star in stars.values()]
                points = wcs.all_world2pix(coords, 0)
                for (sid, star), pos in zip(stars.items(), points, strict=True):
                    x, y = pos
                    assert 24 <= x < width-24 and 24 <= y < height-24
                    estimates, _ = evaluate(frame, pos, settings)
                    mag = estimates["fixed-0"]["instrumentalMag5"]
                    observed[ccd][sid][band] = mag
                    if night in prior:
                        expected = prior[night][ccd][sid][band]
                        assert abs(mag+zero-star[band]-expected) < 1e-10
    return observed


def offsets(days, centered, held):
    results = {model: {} for model in ("raw", "gOnly", "gray", "twoBands")}
    for day in days:
        train = [row for ccd, stars in centered[day].items() if ccd != held for row in stars.values()]
        assert len(train) >= 9
        g, r = (median(row[band] for row in train) for band in BANDS)
        gray = median((row["g"]+row["r"])/2 for row in train)
        results["raw"][day] = (0, 0)
        results["gOnly"][day] = (g, 0)
        results["gray"][day] = (gray, gray)
        results["twoBands"][day] = (g, r)
    return results


def score(days, observed, held, cohort, correction):
    sums = {"g": [], "r": [], "pairedColor": []}
    for sid in cohort:
        g, r = ([observed[day][held][sid][band]-correction[day][index] for day in days]
                for index, band in enumerate(BANDS))
        for key, values in (("g", g), ("r", r), ("pairedColor", [x-y for x, y in zip(g, r, strict=True)])):
            avg = mean(values)
            sums[key].extend((value-avg)**2 for value in values)
    return {key: sqrt(mean(values)) for key, values in sums.items()}


def run(destination):
    base = HERE.parent
    plan = loaded(HERE / "protocollo.json", PLAN)
    previous = base / "BKL046-DECam-NGC2207-fotometria-v443"
    old = loaded(previous / "riscontro.json", plan["v443Result"])
    previous_plan = loaded(previous / "protocollo.json", plan["v443Plan"])
    assert old["protocolSha256"] == plan["v443Plan"]
    fits_source = loaded(base / "BKL046-DECam-NGC2207-FITS-v442/riscontro.json", previous_plan["fitsResult"])
    prior = old["commonStarMeasurements"]
    days = sorted(fits_source["nights"])
    assert len(days) == 6 and len(prior) == 5
    assert {row["identity"]["EXPTIME"] for pair in fits_source["filesByNight"].values()
            for row in pair.values()} == {50.0}
    assert [day for day in days if day not in prior] == ["2022-01-22"]
    photo_plan = loaded(base / "BKL046-DECam-NGC7793-SkyMapper-v438/protocollo.json", previous_plan["v438Plan"])
    helper = base / "BKL046-DECam-NGC1365-SkyMapper-v405/verifica.py"
    photo = library(helper, photo_plan["catalogueAndWcs"], previous / helper.name)
    aperture = base / "BKL046-DECam-cromatico-g-r-v325"
    evaluate = library(aperture / "misura.py", photo_plan["aperture"])["evaluate"]
    settings = loaded(aperture / "protocollo.json", photo_plan["aperturePlan"])
    cohorts = {}
    for ccd in previous_plan["ccds"]:
        entry = old["catalogue"][ccd]
        checked(previous / f"{ccd}.adql", entry["querySha256"])
        checked(previous / f"{ccd}.vot", entry["replySha256"])
        _, available = photo["catalogue"](ccd, *entry["box"], False)
        ids = set(next(iter(prior.values()))[ccd])
        assert all(set(day[ccd]) == ids for day in prior.values())
        cohorts[ccd] = {row["id"]: row for row in available if row["id"] in ids}
        assert cohorts[ccd].keys() == ids and len(ids) == old["commonByDetector"][ccd]
    observed = {day: measure(day, fits_source["filesByNight"][day], cohorts, photo, evaluate, settings, prior)
                for day in days}
    centres = {ccd: {sid: {band: median(observed[day][ccd][sid][band] for day in days) for band in BANDS}
                     for sid in stars} for ccd, stars in cohorts.items()}
    centered = {day: {ccd: {sid: {band: value[band]-centres[ccd][sid][band] for band in BANDS}
                            for sid, value in stars.items()} for ccd, stars in detectors.items()}
                for day, detectors in observed.items()}
    programmes = sorted(set(fits_source["nights"].values()))
    groups = {"sixNights": days, **{p: [day for day in days if fits_source["nights"][day] == p] for p in programmes}}
    results = {}
    for ccd, cohort in cohorts.items():
        corrections = offsets(days, centered, ccd)
        rows = {}
        for key, nights in groups.items():
            metrics = {model: score(nights, observed, ccd, cohort, by_night)
                       for model, by_night in corrections.items()}
            assert abs(metrics["gray"]["pairedColor"]-metrics["raw"]["pairedColor"]) < 1e-12
            assert metrics["gOnly"]["r"] == metrics["raw"]["r"]
            rows[key] = metrics
        results[ccd] = {"stars": len(cohort), "offsets": corrections, "groups": rows}
    with Path(destination).open("x", encoding="utf-8", newline="\n") as file:
        json.dump({"schema": "BKL046_DECAM_NGC2207_RELATIVE_SIX_NIGHTS_RESULT_V1", "protocolSha256": PLAN,
                   "nights": fits_source["nights"], "commonStars": sum(map(len, cohorts.values())),
                   "calibratedBaselineReproducedNights": len(prior), "absoluteCalibration": False,
                   "missingHeaderNightIncludedRelatively": "2022-01-22", "detectors": results,
                   "nativeStarted": False, "scientificClosures": 0}, file, indent=2, sort_keys=True, allow_nan=False)
        file.write("\n")


if __name__ == "__main__":
    run(sys.argv[1])

