"""Fit the short-exposure aperture reference for the registered A8 regions."""

from hashlib import file_digest, sha256
import json
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parent
PLAN = "e8a3c454ae48799375ce7efa6c8e714a3b965494073d1f624b177347add78cf4"
REGISTRATION = "85267f3b793ac67c35330e8ff115cd30f94c4e4edd83692c985179ccd5560306"
A8 = "3fab4b2901177e6072c656d534f8f5c68677e5b102c3823a84739dc80118399f"
APERTURE = "823b4d65f2495b30b55ada5a48bc2f5e86de023abc869ac6be0f6a5d9e5e5783"


def checked(path, expected):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != expected:
        raise ValueError(f"Bad pin for {path.name}")
    return raw


def peaks(data, dq, err, center, sky):
    x, y = center
    result = []
    for py in range(round(y)-3, round(y)+4):
        for px in range(round(x)-3, round(x)+4):
            distance = float(np.hypot(px-x, py-y))
            if distance > 3:
                continue
            value = float(data[py,px])
            sigma = float(err[py,px])
            neighbours = np.delete(data[py-1:py+2,px-1:px+2].ravel(), 4)
            if not (np.isfinite(sigma) and sigma > 0 and value-sky > 8*sigma and np.all(value > neighbours)):
                continue
            core = np.s_[py-2:py+3,px-2:px+3]
            accepted = bool(not np.any(dq[core]) and np.isfinite(data[core]).all() and
                            np.isfinite(err[core]).all() and np.all(err[core] > 0))
            result.append({"xy": [px,py], "distancePixels": distance, "peakAboveSkyElectrons": value-sky,
                           "peakErrElectrons": sigma, "coreValid": accepted})
    return result


def measure(region, planes, pam, api):
    data, flags, err = planes
    center = region["registeredCenterXY"]
    a, d = [api["stamp"](plane, center) for plane in (data, flags)]
    row = {"ordinal": region["ordinal"], "ccdChip": region["ccdChip"], "centerXY": center}
    if a is None:
        return {**row, "status": "chip-edge"}
    sky = api["sky"](a, d)
    if sky is None:
        return {**row, "status": "invalid-search-background"}
    candidates = peaks(data, flags, err, center, sky)
    row["peaks"] = candidates
    if len(candidates) != 1 or not candidates[0]["coreValid"]:
        return {**row, "status": "unqualified-peak"}
    peak = candidates[0]["xy"]
    a, d, e, p = [api["stamp"](plane, peak) for plane in (data, flags, err, pam)]
    if a is None:
        return {**row, "status": "photometry-edge"}
    sky = api["sky"](a, d)
    if sky is None:
        return {**row, "status": "invalid-photometry-background"}
    result = {}
    for r in (5, 7, 9):
        mask = api["rsq"] <= r*r
        if np.any(d[mask]) or not np.isfinite(a[mask]).all():
            result[str(r)] = {"status": "invalid-aperture"}
            continue
        flux = float(np.sum((a[mask].astype(float)-sky) * p[mask]))
        if flux <= 0:
            result[str(r)] = {"status": "nonpositive-flux"}
            continue
        try:
            sigma, pixel, bg = api["conditional_sigma"](a, d, e, p, mask)
            competing = [star for star in api["local_neighbours"](a, d, e, mask, sky) if star["relativeCoreFlux"] >= .05]
        except ValueError as error:
            result[str(r)] = {"status": "uncertainty-or-core-refused", "reason": str(error)}
            continue
        result[str(r)] = {"status": "contaminated" if competing else "measured",
                          "electrons": flux, "conditionalSigmaElectrons": sigma, "pixelSigmaElectrons": pixel,
                          "backgroundSigmaElectrons": bg, "competingPeaks": competing}
    growth = None
    if all("electrons" in result[str(r)] for r in (5,9)):
        growth = result["9"]["electrons"]/result["5"]["electrons"]-1
    return {**row, "status": "apertures-evaluated", "peakXY": peak,
            "skyElectronsPerPixel": sky, "apertures": result, "fractionalGrowth5To9": growth}


if __name__ == "__main__":
    archive, raw_a8, runtime, output = map(Path, sys.argv[1:])
    checked(ROOT / "PROTOCOLLO.md", PLAN)
    previous = ROOT.parent / "BKL046-GO9433-A8-Registrazione-20261210/riscontro-0.json"
    regions = json.loads(checked(previous, REGISTRATION))["rows"]
    if len(regions) != 4 or not all(row["qualified"] for row in regions):
        raise ValueError("Registration not qualified")
    source = archive / "bkl046-ngc104-go9433-aperture-v762/flux-aperture.py"
    code = checked(source, APERTURE).decode().split("\none,reg1=visit(", 1)[0]
    sys.argv = [str(source), str(archive / "bkl046-ngc104-go9433-fits-v756"),
                str(archive / "bkl046-ngc104-go9433-short-matches-v757/short-matches.json"),
                str(output), str(runtime), str(archive / "bkl046-ngc104-go9433-pam-v759")]
    api = {"__name__": "pinned_aperture", "__file__": str(source)}
    exec(compile(code, str(source), "exec"), api)
    np, fits = api["np"], api["fits"]
    with raw_a8.open("rb") as file:
        if file_digest(file, "sha256").hexdigest() != A8:
            raise ValueError("A8 FITS changed")
    with fits.open(raw_a8, memmap=False) as image:
        rows = []
        for row in regions:
            ext, chip = row["a8Extension"], row["ccdChip"]
            sci = image["SCI", ext]
            if sci.header["CCDCHIP"] != chip or sci.header["BUNIT"].strip().upper() != "ELECTRONS":
                raise ValueError("Unexpected A8 chip or unit")
            planes = sci.data, image["DQ", ext].data, image["ERR", ext].data
            rows.append(measure(row, planes, api["pams"][chip], api))
    by_id = {row["ordinal"]: row for row in rows}
    first, second = by_id[1079], by_id[1152]
    same = ("peakXY" in first and "peakXY" in second and first["ccdChip"] == second["ccdChip"] and
            first["peakXY"] == second["peakXY"])
    report = {"schema": "BKL046_GO9433_A8_APERTURE_PHOTOMETRY_V1", "protocolSha256": PLAN,
              "registrationSha256": REGISTRATION, "a8Sha256": A8, "rows": rows,
              "sameA8Peak1079And1152": same, "fluxRecoveryValidated": False,
              "nativeExecutions": 0, "scientificClosures": 0}
    with output.open("x", encoding="utf-8", newline="\n") as file:
        json.dump(report, file, sort_keys=True, indent=2, allow_nan=False)
        file.write("\n")
    for row in rows:
        print(row["ordinal"], row["status"], row.get("peakXY"),
              [(r, x["status"], x.get("electrons"), x.get("conditionalSigmaElectrons"))
               for r, x in row.get("apertures", {}).items()])
    print("same A8 peak", same)
