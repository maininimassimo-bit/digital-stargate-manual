"""Transfer the v470 footprints to A8 using independent astrometric controls."""

from hashlib import file_digest, sha256
import json
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parent
PLAN = "42c70d0733e7fc126fddebaFA23cc497880820a5394677b7ebc0254e977e8ca4".lower()
POSITIONS = "71dcc13d20d71b5549c7a3a57b925e48865b03cb107c4f7faf7d11c67f7e7054"
A8 = "3fab4b2901177e6072c656d534f8f5c68677e5b102c3823a84739dc80118399f"
CONTROLS = "874637bb82c91657f9f8e46c79da85bc8ec68a1c8485c149a6dd1b5491bb8160"
MANIFEST = "e8103c9c4ab3853cafda50e0d336be7c58e60b9cc0ab27c325caf0a208f0dc31"
VISITS = {"visit01": ("j6mf01b0q", "first", "sourceExtension"),
          "visit95": ("j6mf95l3q", "second", "targetExtension")}


def checked(path, expected):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != expected:
        raise ValueError(f"Bad pin for {path.name}")
    return raw


def image(path, pin, seconds, exposure):
    with path.open("rb") as file:
        if file_digest(file, "sha256").hexdigest() != pin:
            raise ValueError("Input FITS changed")
    with fits.open(path, memmap=False) as hdus:
        head = hdus[0].header
        if (head["EXPTIME"], head["ROOTNAME"], head["FILTER1"], head["FILTER2"]) != (
                seconds, exposure, "F606W", "CLEAR2L"):
            raise ValueError("Input FITS identity changed")
        out = {}
        for ext in (1, 2):
            science = hdus["SCI", ext]
            out[ext] = (science.data, hdus["DQ", ext].data, hdus["ERR", ext].data,
                        WCS(science.header, hdus), science.header["CCDCHIP"])
        return out


def centroid(frame, point):
    data, flags, err, _, _ = frame
    x, y = np.rint(point).astype(int)
    if not (8 <= x < data.shape[1]-8 and 8 <= y < data.shape[0]-8):
        return None
    patch = data[y-6:y+7, x-6:x+7].astype(float)
    center = patch[1:-1, 1:-1]
    sky = np.median(patch)
    if not np.isfinite(patch).all():
        return None
    local_maxima = np.ones(center.shape, dtype=bool)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            if dx or dy:
                local_maxima &= center > patch[1+dy:12+dy, 1+dx:12+dx]
    dx, dy = np.meshgrid(np.arange(-5, 6), np.arange(-5, 6))
    errors = err[y-5:y+6, x-5:x+6]
    maxima = local_maxima & (dx**2+dy**2 <= 25) & (errors > 0) & (center-sky > 8*errors)
    coords = np.argwhere(maxima)
    if len(coords) != 1:
        return None
    iy, ix = coords[0]
    px, py = x+ix-5, y+iy-5
    if np.any(flags[py-2:py+3, px-2:px+3]):
        return None
    weights = np.maximum(data[py-2:py+3, px-2:px+3] - sky, 0)
    oy, ox = np.mgrid[-2:3, -2:3]
    return np.array([px+np.sum(ox*weights)/weights.sum(), py+np.sum(oy*weights)/weights.sum()])


def register(region, catalog, short, a8, field, chip_field):
    world = np.array(region["positionsDegrees"])
    covered = []
    for ext, frame in a8.items():
        pixels = frame[3].all_world2pix(world, 0, quiet=True)
        height, width = frame[0].shape
        if np.all((pixels[:,0] >= 8) & (pixels[:,0] < width-8) &
                  (pixels[:,1] >= 8) & (pixels[:,1] < height-8)):
            covered.append((ext, frame, pixels))
    if len(covered) != 1:
        raise ValueError("A8 footprint coverage changed")
    ext, frame, projected = covered[0]
    center = projected.mean(axis=0)
    controls = []
    for source_ext, src in short.items():
        pairs = [(idx, row[field]) for idx, row in enumerate(catalog) if row[chip_field] == source_ext and
                 not (row["firstCoreFlags"] | row["secondCoreFlags"])]
        if not pairs:
            continue
        points = np.array([xy for _, xy in pairs])
        guesses = frame[3].all_world2pix(src[3].all_pix2world(points, 0), 0, quiet=True)
        radii = np.linalg.norm(guesses-center, axis=1)
        for i in np.flatnonzero((radii >= 20) & (radii <= 500)):
            measured_src = centroid(src, points[i])
            if measured_src is None:
                continue
            guess = frame[3].all_world2pix(src[3].all_pix2world(measured_src[None,:], 0), 0, quiet=True)[0]
            if not np.isfinite(guess).all():
                continue
            measured = centroid(frame, guess)
            if measured is not None:
                controls.append((pairs[i][0], measured, measured-guess))
    unique = []
    for idx, measured, delta in sorted(controls, key=lambda anchor: anchor[0]):
        if all(np.linalg.norm(measured-anchor[1]) >= 5 for anchor in unique):
            unique.append((idx, measured, delta))
    train = np.array([delta for idx, _, delta in unique if idx % 3])
    test = np.array([delta for idx, _, delta in unique if idx % 3 == 0])
    result = {"visit": region["visit"], "ordinal": region["ordinal"], "a8Extension": ext,
              "ccdChip": frame[4], "training": len(train), "heldOut": len(test),
              "controls": [{"catalogIndex": idx, "targetXY": measured.tolist(), "offsetXY": delta.tolist()}
                           for idx, measured, delta in unique], "qualified": False}
    if len(train) < 20 or len(test) < 10:
        return result
    offset = np.median(train, axis=0)
    accepted = train[np.linalg.norm(train-offset, axis=1) < 1]
    result["trainingInliers"] = len(accepted)
    if len(accepted) < 20:
        return result
    offset = np.median(accepted, axis=0)
    p90 = float(np.quantile(np.linalg.norm(test-offset, axis=1), .90))
    result.update(heldOutP90Px=p90, translationXY=offset.tolist())
    if p90 > .75:
        return result
    registered = projected+offset
    x, y = np.rint(registered).astype(int).T
    flags = frame[1]
    if np.any((x < 3) | (x >= flags.shape[1]-3) | (y < 3) | (y >= flags.shape[0]-3)):
        raise ValueError("Registered region crossed chip boundary")
    result.update(qualified=True, registeredCenterXY=registered.mean(axis=0).tolist(),
                  registeredFlags=flags[y,x].tolist(),
                  nearbySaturationCounts=[int(np.count_nonzero(flags[py-3:py+4,px-3:px+4] & 256))
                                          for px, py in zip(x,y)])
    return result


if __name__ == "__main__":
    archive, raw_a8, runtime, output = map(Path, sys.argv[1:])
    sys.path.insert(0, str(runtime))
    import numpy as np
    from astropy.io import fits
    from astropy.wcs import WCS

    checked(ROOT / "PROTOCOLLO.md", PLAN)
    positions = ROOT.parent / "BKL046-GO9433-Scie-MAST-20261210/coordinate-0.json"
    regions = json.loads(checked(positions, POSITIONS))
    catalog = json.loads(checked(archive / "bkl046-ngc104-go9433-short-matches-v757/short-matches.json",
                                 CONTROLS))["sources"]
    base = archive / "bkl046-ngc104-go9433-fits-v756"
    manifest = {row["root"]: row for row in json.loads(checked(base / "fits-manifest.json", MANIFEST))}
    a8 = image(raw_a8, A8, 1.0, "j6mfa8v8q")
    rows = []
    for visit, (exposure, field, chip_field) in VISITS.items():
        known = manifest[exposure]
        short = image(base / known["file"], known["sha256"], 10.0, exposure)
        rows.extend(register(region, catalog, short, a8, field, chip_field)
                    for region in regions if region["visit"] == visit)
    good = {row["ordinal"]: row for row in rows if row["qualified"]}
    distance = None
    if {1079, 1152} <= good.keys() and good[1079]["ccdChip"] == good[1152]["ccdChip"]:
        distance = float(np.linalg.norm(np.array(good[1079]["registeredCenterXY"]) - good[1152]["registeredCenterXY"]))
    report = {"schema": "BKL046_GO9433_A8_ASTROMETRIC_REGISTRATION_V1", "protocolSha256": PLAN,
              "a8Sha256": A8, "catalogSha256": CONTROLS, "positionsSha256": POSITIONS,
              "distance1079To1152Pixels": distance, "rows": rows, "scientificClosures": 0}
    with output.open("x", encoding="utf-8", newline="\n") as file:
        json.dump(report, file, sort_keys=True, indent=2, allow_nan=False)
        file.write("\n")
    for row in rows:
        print(row["ordinal"], row["qualified"], row["training"], row["heldOut"], row.get("heldOutP90Px"))
    print("distance", distance)
