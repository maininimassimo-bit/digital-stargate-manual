"""Compare ZTF apertures on common support before and after nominal PSF matching."""
from collections import Counter
import json
from hashlib import sha256
from pathlib import Path
import math
import runpy
import sys
import warnings

from astropy.io import fits
from astropy.wcs import FITSFixedWarning
from astropy.wcs.utils import proj_plane_pixel_scales
import numpy as np
from scipy.ndimage import gaussian_filter, maximum_filter

SOURCES = {
    "epoche.json": "44cd87e5df2350965561e309387263a7981580e4eae438d24ace44ed216dca5e",
    "misura-ripetibilita.py": "e548a2d7d58295c5bf02068a7a38c5b3349bdaf19d2f116585d61aa088a71aaf",
    "ripetibilita.json": "ecf46fc604f097d31f9ba460a436e4af03e2543dc63173c417ce28089f5ca054",
    "stelle.json": "64d92648664782380b8f6808d0218b9790baedd604b8df81068a92f5d9633eef",
    "riferimenti.json": "be9bcac4eea9199b6eb472b084b65e7f3b48e24eba862e6eb6a6cd50160c3e51",
    "aperture.py": "e3ca695769f26ec0a0fc5571611a52537a2c5497e34052d1b418dee2be02ecc9",
}
HALF = 12
RADII = ("3", "7")
CLEAN = np.uint16(0xffff ^ 2050)


def verified(path, digest):
    assert sha256(path.read_bytes()).hexdigest() == digest, path
    return path


def convolve(raw, dq, coordinates, sigma, stamp):
    radius = math.ceil(4 * sigma)
    margin = HALF + radius
    x, y = map(int, coordinates)
    if not (margin <= x < raw.shape[1] - margin and margin <= y < raw.shape[0] - margin):
        return None
    data = stamp(raw, coordinates, margin)
    mask = stamp(dq, coordinates, margin)
    finite = np.isfinite(data)
    if radius == 0:
        return data, data, mask
    kernel = 2 * radius + 1
    invalid_aperture = maximum_filter(~finite | ((mask & CLEAN) != 0), size=kernel)
    invalid_sky = maximum_filter(~finite | (mask != 0), size=kernel)
    filtered = gaussian_filter(np.where(finite, data, 0), sigma, radius=radius)
    # 1 makes a pixel invalid for both uses. 2 admits stellar pixels only.
    reflag = np.where(invalid_aperture, 1, np.where(invalid_sky, 2, 0)).astype(np.uint16)
    core = np.s_[radius:-radius, radius:-radius]
    return data[core], filtered[core], reflag[core]


def discrete_sigma(sigma):
    if sigma == 0:
        return 0.0
    radius = math.ceil(4 * sigma)
    axis = np.arange(-radius, radius+1)
    weights = np.exp(-0.5*(axis/sigma)**2)
    return math.sqrt(float(np.sum(axis**2*weights)/np.sum(weights)))


def measures(reference, control, stars, accepted, engine, aperture):
    left, ldq, lwcs, lh = reference
    right, rdq, rwcs, rh = control
    scales = [float(np.sqrt(np.prod(proj_plane_pixel_scales(w)))) * 3600 for w in (lwcs, rwcs)]
    seeing_arcsec = [h["SEEING"]*scale for h,scale in zip((lh,rh),scales,strict=True)]
    target = max(seeing_arcsec)
    sigmas = [math.sqrt(max(0, target**2-seeing**2))/(2*math.sqrt(2*math.log(2))*scale)
              for seeing, scale in zip(seeing_arcsec,scales,strict=True)]
    assert min(scales) > 0 and max(sigmas) < 3
    results, excluded = [], Counter()
    originals = {row["id"]: row for row in accepted}
    for star in stars:
        key = star["gaiaSource"]
        if key not in originals:
            continue
        peak, center = engine["centroid"](left, ldq, star["peak"])
        predicted = np.asarray(rwcs.world_to_pixel(lwcs.pixel_to_world(*center)))
        other, _ = engine["centroid"](right, rdq, predicted)
        first = convolve(left, ldq, peak, sigmas[0], engine["image_stamp"])
        second = convolve(right, rdq, other, sigmas[1], engine["image_stamp"])
        if first is None or second is None:
            excluded["kernel_outside_footprint"] += 1
            continue
        try:
            values = [aperture["paired_apertures"](first[i], second[i], first[2], second[2]) for i in (0, 1)]
        except aperture["PairDomainError"] as exc:
            excluded[str(exc)] += 1
            continue
        assert values[0]["skySupport"] == values[1]["skySupport"]
        results.append({
            "id": key, "sector": star["sector"], "skySupport": values[0]["skySupport"],
            "ratios": [{k: row["flux"][k]["treatedDn"]/row["flux"][k]["referenceDn"] for k in RADII}
                       for row in values],
        })
    assert len(results) + sum(excluded.values()) == len(originals)
    folds = []
    for group in (0, 1):
        train = [r for r in results if sum(r["sector"]) % 2 == group]
        test = [r for r in results if sum(r["sector"]) % 2 != group]
        fold = {"trainingGroup": group, "trainStars": len(train), "testStars": len(test)}
        if min(len(train), len(test)) >= 5:
            for i, recipe in enumerate(("unconvolved", "matched")):
                fold[recipe] = {}
                for radius in RADII:
                    norm = np.median([r["ratios"][i][radius] for r in train])
                    err = [r["ratios"][i][radius]/norm - 1 for r in test]
                    fold[recipe][radius] = engine["summarize"](err)
        folds.append(fold)
    return {
        "epoch": rh["FILENAME"], "seeingDetectorPixels": [lh["SEEING"], rh["SEEING"]],
        "seeingArcsec": seeing_arcsec,
        "targetArcsec": target, "pixelScaleArcsec": scales, "kernelSigmaPixels": sigmas,
        "discreteKernelSigmaPixels": [discrete_sigma(sigma) for sigma in sigmas],
        "baselineStars": len(originals), "commonSupportStars": len(results),
        "excluded": dict(sorted(excluded.items())), "folds": folds, "stars": results,
    }


def read_epoch(photo, mask, engine):
    assert fits.getheader(photo).comments["SEEING"].casefold() == "seeing fwhm [pixels]"
    return engine["read_epoch"](photo, mask)


def main(root, output):
    warnings.filterwarnings("ignore", category=FITSFixedWarning)
    cutouts = root/"BKL046-MARS-ZTF-epoche-controllo-20261206"
    replay = root/"BKL046-MARS-ZTF-epoche-riproduzione-pubblica-20261206"
    code = verified(cutouts/"misura-ripetibilita.py", SOURCES["misura-ripetibilita.py"])
    epoch = json.loads(verified(cutouts/"epoche.json", SOURCES["epoche.json"]).read_bytes())
    baseline = json.loads(verified(cutouts/"ripetibilita.json", SOURCES["ripetibilita.json"]).read_bytes())
    roster = json.loads(verified(replay/"stelle.json", SOURCES["stelle.json"]).read_bytes())
    references = json.loads(verified(replay/"riferimenti.json", SOURCES["riferimenti.json"]).read_bytes())
    engine = runpy.run_path(str(code))
    aperture = runpy.run_path(str(verified(replay/"aperture.py", SOURCES["aperture.py"])))
    cache = replay/"scaricati-irsa"
    full = cache/"BKL046-MARS-ZTF-coppia-continua-v1-input"
    pins = {r["name"]: r["sha256"] for r in epoch["publicFits"]}
    fields = []
    for field in baseline["fields"]:
        name = field["field"]
        original = references["fields"][name]
        ref = read_epoch(
            verified(full/f"{name}-sci.fits", original["science"]["sha256"]),
            verified(full/f"{name}-dq.fits", original["mask"]["sha256"]), engine)
        incoming = cache/cutouts.name/("ritagli" if name == "Orion" else "ritagli-m20")
        controls = []
        for record, prior in zip(epoch["fields"][name]["products"], field["controls"], strict=True):
            pair = read_epoch(*(verified(incoming/record[k],pins[record[k]]) for k in ("image","mask")), engine)
            assert pair[-1] == prior["controlHeader"] and ref[-1] == prior["referenceHeader"]
            controls.append(measures(ref, pair, roster["fields"][name], prior["rows"], engine, aperture))
            del pair
        fields.append({"field": name, "controls": controls})
        del ref
    report = {
        "schema": "BKL046_ZTF_NOMINAL_GAUSSIAN_MATCHED_STELLAR_APERTURES_V1",
        "pins": SOURCES, "fields": fields, "inputsVerifiedFromIrsaReplayCache": True,
        "empiricalPsfModelFitted": False, "nativePixInsightExecution": False,
        "samplingUncertaintyEstimated": False, "scientificAcceptanceThresholdsEstablished": False,
    }
    with output.open("x", encoding="utf-8", newline="\n") as f:
        json.dump(report, f, separators=(",", ":"), allow_nan=False)
        f.write("\n")


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))
