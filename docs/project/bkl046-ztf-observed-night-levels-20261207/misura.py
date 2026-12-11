"""Use observed ZTF sky levels to assess two-template separability on common sky cells."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys
import warnings

ACQUISITION = "89d7b856c9d2c24017503382e4aa2102ae81da54da2e4b3d4f5131100e70254a"


def checked(path, pin, size=None):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != pin or (size is not None and len(raw) != size):
        raise ValueError(f"Exact input differs: {path.name}")
    return raw


def strengthen_scope(record, science_header, mask_header, rows, WCS, np):
    x = np.array([0, (rows[1]-1)/2, rows[1]-1])
    y = np.array([0, (rows[0]-1)/2, rows[0]-1])
    if not all(abs(float(header["OBSJD"]) - record["obsjd"]) < 1e-8 for header in (science_header, mask_header)):
        raise ValueError("Observation identity changed")
    left = WCS(science_header).celestial
    right = WCS(mask_header).celestial
    if not left.has_celestial or not right.has_celestial:
        raise ValueError("Missing world coordinates")
    shift = left.pixel_to_world(x, y).separation(right.pixel_to_world(x, y)).arcsec
    if not np.isfinite(shift).all() or np.max(shift) > 1e-6:
        raise ValueError("Science and DQ WCS differ")
    return left


def read_visits(root, field, roster, fits, WCS, np):
    images = []
    for ref, members in roster.items():
        data, headers = {}, {}
        if set(members) != {"science", "mask"}:
            raise ValueError("Night pair is incomplete")
        for role, row in members.items():
            raw = checked(root / "ritagli" / row["path"], row["sha256"], row["bytes"])
            data[role], headers[role] = fits.getdata(BytesIO(raw), header=True, memmap=False)
            if list(reversed(data[role].shape)) != row["header"]["shape"]:
                raise ValueError("Cutout geometry differs")
        if data["science"].shape != data["mask"].shape:
            raise ValueError("FITS and mask dimensions differ")
        wcs = strengthen_scope(members["science"]["header"], headers["science"], headers["mask"],
                               data["science"].shape, WCS, np)
        images.append((ref, wcs, data["science"], data["mask"]))
    if len(images) != 4 or len({image[0][:8] for image in images}) != 4:
        raise ValueError(f"{field} lacks four distinct nights")
    return images


def measure_field(images, protocol, np):
    size = protocol["cellPx"]
    half = size//2
    minimum = protocol["minDqZeroFiniteFraction"] * size**2
    _, anchor, data, _ = images[0]
    height, width = data.shape
    yy, xx = np.meshgrid(np.arange(half, height-half+1, size), np.arange(half, width-half+1, size), indexing="ij")
    yy, xx = yy.ravel(), xx.ravel()
    coords = anchor.pixel_to_world(xx, yy)
    all_levels, counts, roundtrip_max = [], [], []
    for _, wcs, science, dq in images:
        x, y = wcs.world_to_pixel(coords)
        finite = np.isfinite(x) & np.isfinite(y)
        back = wcs.pixel_to_world(x[finite], y[finite])
        roundtrip = coords[finite].separation(back).arcsec
        if not len(roundtrip) or not np.isfinite(roundtrip).all() or float(roundtrip.max()) > 0.01:
            raise ValueError("Pixel inverse WCS is inconsistent")
        roundtrip_max.append(float(roundtrip.max()))
        levels = np.full(len(xx), np.nan)
        for i in np.flatnonzero(finite):
            px, py = round(float(x[i])), round(float(y[i]))
            if not (half <= px <= science.shape[1]-half and half <= py <= science.shape[0]-half):
                continue
            patch = science[py-half:py+half, px-half:px+half]
            good = np.isfinite(patch) & (dq[py-half:py+half, px-half:px+half] == 0)
            if np.count_nonzero(good) >= minimum:
                levels[i] = np.median(patch[good])
        counts.append(int(np.count_nonzero(np.isfinite(levels))))
        all_levels.append(levels)
    levels = np.asarray(all_levels)
    common = np.isfinite(levels).all(axis=0)
    levels = levels[:, common]
    nominal = float(np.median(levels))
    if nominal <= 0 or np.any(levels <= 0):
        raise ValueError("Nonpositive recorded levels")
    response = levels / nominal
    scale = np.median(response, axis=1)
    frozen = np.median(response, axis=0)
    mode = protocol["spatialTemplate"]
    angle = np.deg2rad(mode["angleDeg"])
    phi = np.sin(np.deg2rad(mode["phaseDeg"]) + 2*np.pi*(xx[common]*np.cos(angle)+yy[common]*np.sin(angle))/mode["periodPx"])
    blocks = protocol["blocksPerAxis"]
    regions = yy[common]*blocks//height*blocks + xx[common]*blocks//width
    regional_counts = np.bincount(regions, minlength=blocks**2)
    qualified = np.flatnonzero(regional_counts >= 4)
    if len(qualified) < 2:
        raise ValueError("Fewer than two sectors have four common cells")

    def fit(levels_grid):
        return metrics(np.tile(phi, levels_grid.shape[0]), (levels_grid*phi).ravel(), np)

    conditions = {name: fit(grid) for name, grid in (
        ("repeatedCellMedian", np.broadcast_to(frozen, response.shape)),
        ("observedLevels", response),
        ("nightScalarOnly", (scale/np.median(scale))[:, None]*frozen),
    )}
    night_out = {image[0]: fit(np.delete(response, n, axis=0)) for n, image in enumerate(images)}
    spatial_out = [metrics(np.tile(phi[regions != nid], 4), (response[:, regions != nid]*phi[regions != nid]).ravel(), np)
                   for nid in qualified]
    return dict(initialCenters=len(xx), validByNight=counts, commonCells=int(common.sum()), nominalSkyDn=nominal,
                orderedNightIds=[image[0] for image in images], observedMedianLevelsRelative=scale.tolist(),
                wcsRoundtripMaxArcsec=roundtrip_max, designs=conditions, eachNightOmitted=night_out,
                commonCellsBySector=regional_counts.tolist(), qualifiedSectorCount=len(qualified),
                allSectorsQualified=bool(len(qualified)==blocks**2),
                spatialHoldoutConditionMinMedianMax=np.percentile([row["condition"] for row in spatial_out], [0,50,100]).tolist())


def metrics(additive, gain, np):
    matrix = np.column_stack((additive, gain))
    if np.linalg.matrix_rank(matrix) != 2:
        raise ValueError("Degenerate spatial design")
    orthogonal = gain - additive*np.dot(additive,gain)/np.dot(additive,additive)
    return dict(rows=len(additive), condition=float(np.linalg.cond(matrix)),
                gainOrthogonalFraction=float(np.linalg.norm(orthogonal)/np.linalg.norm(gain)))


def self_test(np):
    phi = np.array([1., 0.5, -0.5, -1.])
    grid = np.array([.95, 1.05])[:,None]
    result = metrics(np.tile(phi, 2), (grid*phi).ravel(), np)
    assert np.isclose(result["gainOrthogonalFraction"], .05/np.sqrt(1+.05**2))


def main(root, runtime, protocol_path, output):
    sys.path.insert(0,str(runtime))
    import astropy
    from astropy.io import fits
    from astropy.wcs import FITSFixedWarning, WCS
    import numpy as np
    if (np.__version__, astropy.__version__) != ("2.3.5", "7.2.0"):
        raise ValueError("Unexpected scientific runtime")
    warnings.filterwarnings("ignore", category=FITSFixedWarning)
    protocol = json.loads(protocol_path.read_bytes())
    acquisition = json.loads(checked(root/"acquisizione-v3.json", ACQUISITION))
    self_test(np)
    report = {}
    for field in protocol["fields"]:
        roster = {}
        for record in acquisition["inputs"]:
            if record["field"] == field:
                roles = roster.setdefault(record["referenceId"], {})
                if record["role"] in roles:
                    raise ValueError("Duplicate observation file")
                roles[record["role"]] = record
        report[field] = measure_field(read_visits(root, field, roster, fits, WCS, np), protocol, np)
    result = dict(schema="BKL046_ZTF_OBSERVED_SKY_LEVELS_ADDITIVE_GAIN_DESIGN_V1",
                  protocolSha256=sha256(protocol_path.read_bytes()).hexdigest(), acquisitionSha256=ACQUISITION,
                  nativeExecutions=0, measuredDetectorGain=False, independentIlluminationCalibration=False,
                  scientificClosures=0, fields=report)
    with output.open("x", encoding="utf-8", newline="\n") as writer:
        json.dump(result, writer, sort_keys=True, indent=2, allow_nan=False)
        writer.write("\n")


if __name__ == "__main__":
    main(*(Path(value) for value in sys.argv[1:]))
