from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack
from hashlib import file_digest, sha256
import json
from math import isfinite, sqrt
from pathlib import Path
from statistics import mean
import sys


HERE = Path(__file__).parent
PLAN = "97e83727972fff76332fe31de3e2f95ec52c3ef5c3b32f8e92090ccbaa58ef7c"
FITS = Path(r"U:\coordinatore-r4-bkl046\BKL046-DECam-NGC2207-FITS-v442")
BANDS = ("g", "r")
METRICS = ("g", "r", "pairedColor")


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


def previous_ids(base, photo_plan, photo):
    ids = set(photo["stars"])
    for row in photo_plan["priorCohorts"].values():
        ids.update(loaded(base / row["folder"] / "riscontro.json", row["resultSha256"])["stars"])
    donor = loaded(base / "BKL046-DECam-SkyMapper-coorte-estesa-v400/riscontro.json",
                   photo_plan["earlierDonorCohorts"])
    ids.update(sid for field in donor["fields"] for sid in field["qualified"])
    assert len(ids) == photo["priorIdsCompared"] + photo["accepted"]
    return ids


def candidates(mode, source, ccds, photo, prior):
    np = photo["np"]
    boxes = {}
    for ccd in ccds:
        bounds = [day["box"] for day in source["geometry"][ccd].values()]
        low = np.max([box[0] for box in bounds], axis=0)
        high = np.min([box[1] for box in bounds], axis=0)
        assert np.all(low < high)
        boxes[ccd] = [low.tolist(), high.tolist()]
    with ThreadPoolExecutor(max_workers=2) as pool:
        readback = list(pool.map(lambda ccd: photo["catalogue"](ccd, *boxes[ccd], mode == "capture"), ccds))
    flat = [row for _, rows in readback for row in rows]
    sid_count = Counter(row["id"] for row in flat)
    oid_count = Counter(row["objectId"] for row in flat)
    kept, catalogue = {}, {}
    for ccd, (reply, rows) in zip(ccds, readback, strict=True):
        kept[ccd] = [row for row in rows if sid_count[row["id"]] == oid_count[row["objectId"]] == 1
                     and row["id"] not in prior]
        catalogue[ccd] = {**reply, "box": boxes[ccd], "qualified": len(kept[ccd])}
    return kept, catalogue, len(sid_count.keys() & prior)


def measure(pair, stars, photo, band_eval, evaluate, settings):
    counts, records = {}, {}
    with ExitStack() as stack:
        frames = {}
        for role, item in pair.items():
            path = FITS / item["file"]
            with path.open("rb") as stream:
                assert file_digest(stream, "sha256").hexdigest() == item["sha256"]
            frames[role] = stack.enter_context(photo["fits"].open(path, lazy_load_hdus=False, memmap=False))
        missing = []
        for ccd in stars:
            for band in BANDS:
                sci = frames[band+"-sci"]
                value = sci[ccd].header.get("MAGZERO", sci[0].header.get("MAGZERO"))
                if not isinstance(value, (int, float)) or not isfinite(value):
                    missing.append(f"{ccd}-{band}")
                    # Only the acceptance of the aperture is used on this night.
                    # The HDUs are opened read-only and the temporary header never leaves memory.
                    sci[ccd].header["MAGZERO"] = 0.0
        for ccd, catalogue in stars.items():
            results = {band: band_eval(frames, band, ccd, catalogue, photo["geometry"],
                                      evaluate, settings, photo["np"]) for band in BANDS}
            values = {sid: {band: results[band][0][sid] for band in BANDS}
                      for sid in sorted(results["g"][0].keys() & results["r"][0].keys(), key=int)}
            records[ccd] = {sid: None for sid in values} if missing else values
            counts[ccd] = {"paired": len(values), "perBand": {b: results[b][1] for b in BANDS}}
            if missing:
                for band in BANDS:
                    if f"{ccd}-{band}" in missing:
                        counts[ccd]["perBand"][band]["headers"]["MAGZERO"] = None
    return records, counts, missing


def temporal(names, ccd, all_rows, common, offsets):
    ids = common[ccd]
    if len(ids) < 3 or any(offsets[night][ccd] is None for night in names):
        return {"stars": len(ids), "nights": len(names), "status": "INSUFFICIENT_SUPPORT"}
    raw = {band: [] for band in METRICS}
    fitted = {band: [] for band in METRICS}
    for sid in ids:
        g = [all_rows[night][ccd][sid]["g"] for night in names]
        r = [all_rows[night][ccd][sid]["r"] for night in names]
        corrected = [value-offsets[night][ccd] for night, value in zip(names, g, strict=True)]
        for total, g_values in ((raw, g), (fitted, corrected)):
            color = [gv-rv for gv, rv in zip(g_values, r, strict=True)]
            for band, seq in (("g", g_values), ("r", r), ("pairedColor", color)):
                centre = mean(seq)
                total[band].extend((value-centre)**2 for value in seq)
    a, b = [{key: sqrt(mean(values)) for key, values in row.items()} for row in (raw, fitted)]
    assert a["r"] == b["r"]
    return {"stars": len(ids), "nights": len(names), "status": "DESCRIPTIVE",
            "rawCenteredRms": a, "adjustedCenteredRms": b,
            "bothImproved": b["g"] < a["g"] and b["pairedColor"] < a["pairedColor"]}


def run(mode, path):
    assert mode in ("capture", "replay")
    base = HERE.parent
    plan = loaded(HERE / "protocollo.json", PLAN)
    amendment_pin = "0521ee14c65ef3d02f371c6a4881bd86f06d592003ce394f3caa4f5427776ca8"
    amendment = loaded(HERE / "protocollo-assenza-zeropoint.json", amendment_pin)
    assert amendment["priorPlan"] == PLAN
    source = loaded(base / "BKL046-DECam-NGC2207-FITS-v442/riscontro.json", plan["fitsResult"])
    assert len(source["nights"]) == 6 and all(source["geometryPassedByNight"].values())
    previous = base / "BKL046-DECam-NGC7793-SkyMapper-v438"
    photo_plan = loaded(previous / "protocollo.json", plan["v438Plan"])
    old = loaded(previous / "riscontro.json", plan["v438Result"])
    ccds = plan["ccds"]
    helper = base / "BKL046-DECam-NGC1365-SkyMapper-v405/verifica.py"
    photo = library(helper, photo_plan["catalogueAndWcs"], HERE / helper.name)
    band_eval = library(previous / "verifica.py", plan["bandEvaluator"])["evaluate_band"]
    aperture = base / "BKL046-DECam-cromatico-g-r-v325"
    settings = loaded(aperture / "protocollo.json", photo_plan["aperturePlan"])
    evaluate = library(aperture / "misura.py", photo_plan["aperture"])["evaluate"]
    fitter = library(base / "BKL046-DECam-SkyMapper-CCD-escluso-v410/verifica.py", photo_plan["heldCcd"])
    prior = previous_ids(base, photo_plan, old)
    stars, catalogue, excluded = candidates(mode, source, ccds, photo, prior)
    all_rows, stages, missing = {}, {}, {}
    nights = sorted(source["nights"])
    for night in nights:
        all_rows[night], stages[night], missing[night] = measure(source["filesByNight"][night], stars, photo,
                                               band_eval, evaluate, settings)
    common = {ccd: sorted(set.intersection(*(set(all_rows[day][ccd]) for day in nights)), key=int) for ccd in ccds}
    assert not set().union(*common.values()) & prior
    assert sum(map(len, common.values())) == len(set().union(*common.values()))
    assert [day for day in nights if missing[day]] == [amendment["observedMissingNight"]]
    calibrated = [day for day in nights if not missing[day]]
    nightly, offsets = {}, {}
    for day in calibrated:
        groups = {ccd: {sid: {**all_rows[day][ccd][sid],
                              "pairedColor": all_rows[day][ccd][sid]["g"]-all_rows[day][ccd][sid]["r"]}
                        for sid in common[ccd]} for ccd in ccds}
        nightly[day] = {ccd: fitter["evaluate_fold"](groups, ccd) for ccd in ccds}
        offsets[day] = {ccd: nightly[day][ccd].get("trainedOffsets", {}).get("g") for ccd in ccds}
    programs = sorted(set(source["nights"].values()))
    sets = {"calibratedSubset": calibrated, **{p: [day for day in calibrated if source["nights"][day] == p] for p in programs}}
    stability = {scope: {ccd: temporal(names, ccd, all_rows, common, offsets) for ccd in ccds}
                 for scope, names in sets.items()}
    result = {"schema": "BKL046_DECAM_NGC2207_COMMON_STARS_RESULT_V1", "protocolSha256": PLAN,
              "nights": source["nights"], "amendmentSha256": amendment_pin, "missingZeroPoints": missing,
              "calibratedNights": calibrated, "allSixPhotometricCriterionMet": False, "commonByDetector": {ccd: len(ids) for ccd, ids in common.items()},
              "priorIdsCompared": len(prior), "catalogueIdsInPriorExcluded": excluded, "catalogue": catalogue,
              "stages": stages, "nightly": nightly, "temporal": stability,
              "nightlyPassedGOnly": sum(row.get("models", {}).get("gOnly", {}).get("passes", False)
                                        for by_ccd in nightly.values() for row in by_ccd.values()),
              "commonStarMeasurements": {day: {ccd: {sid: all_rows[day][ccd][sid] for sid in common[ccd]}
                                               for ccd in ccds} for day in calibrated},
              "nativeStarted": False, "scientificClosures": 0}
    with Path(path).open("x", encoding="utf-8", newline="\n") as out:
        json.dump(result, out, sort_keys=True, indent=2, allow_nan=False)
        out.write("\n")


if __name__ == "__main__":
    run(*sys.argv[1:])

