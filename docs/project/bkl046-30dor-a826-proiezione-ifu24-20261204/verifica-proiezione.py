"""Project archived raw MUSE flags onto the frozen A826 grid."""
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
import warnings

root, work, runtime, output = map(Path, sys.argv[1:])
sys.path.insert(0, str(runtime))
import numpy as np
from astropy.io import fits
from astropy.wcs import FITSFixedWarning, WCS

warnings.filterwarnings("ignore", category=FITSFixedWarning)

def checked(path, expected):
    value = path.read_bytes()
    if sha256(value).hexdigest() != expected:
        raise ValueError(f"Different content: {path.name}")
    return value

prior = root / "BKL046-30Dor-A826-mappa-spettrale-IFU24-20261204"
prior_code = "c0bf34f46cb96fd27f1eef5a0d230eab4183b0582bdec50e2b1bd658e13d3e37"
prior_report = "e1304cff3540c1f61a95b0f59cf4d7e878e3b34d5efa5c686a7899b5de2401f1"
acquisition_pin = "8e0b180a690bb6c23cffc615c025a68b041ef84d0b18bb4050a072de77e04290"
previous = json.loads(checked(prior / "riscontro.json", prior_report))
source = checked(prior / "verifica.py", prior_code).decode("utf-8").replace("\r\n", "\n")
source = source.split("\nrows=[]", 1)[0].replace(
    "out, root, runtime=map(Path,sys.argv[1:])", "out, root, runtime=paths")
hook = "    return dict(raw=label,rawHigh="
if source.count(hook) != 1:
    raise ValueError("Detector output hook changed")
source = source.replace(hook, "    captured[label]=(x,y,values,lambdas,slice_no)\n" + hook)
detector = dict(paths=(output, root, runtime), captured={})
exec(compile(source, str(prior / "verifica.py"), "exec"), detector)
cal_dir = detector["cal_dir"]
additional_pins = {}
for name in ("muse_wcs.c", "muse_dar.c", "muse_phys.c", "muse_astro.c", "muse_resampling.c"):
    versions = [(cal_dir / "recipe-reference" / v / name).read_bytes() for v in ("1.6", "1.6.2")]
    if versions[0] != versions[1]:
        raise ValueError(f"Reference implementations disagree: {name}")
    additional_pins[name] = sha256(versions[0]).hexdigest()
for name in ("GEOMETRY_TABLE", "ASTROMETRY_WCS"):
    additional_pins[name] = detector["cal"][name]["sha256"]
    checked(cal_dir / f"{name}-calselector.fits", additional_pins[name])

geom = fits.getdata(cal_dir / "GEOMETRY_TABLE-calselector.fits")
subset = geom[geom["SubField"] == 24]
subset = subset[np.argsort(subset["SliceCCD"])]
if not np.array_equal(subset["SliceCCD"], np.arange(1, 49)) or len(geom) != 1152:
    raise ValueError("Ambiguous slice assignment")

def coordinates(table, displacement):
    angle = np.deg2rad(table["angle"])
    return np.column_stack((table["x"] + displacement * np.cos(angle),
                            table["y"] + displacement * np.sin(angle)))

edges = np.concatenate([coordinates(geom, direction * geom["width"] / 2)
                        for direction in (-1, 1)])
center = (edges.min(axis=0) + edges.max(axis=0)) / 2
cal_header = fits.getheader(cal_dir / "ASTROMETRY_WCS-calselector.fits")
cd0 = np.array([[cal_header[f"CD{i}_{j}"] for j in (1, 2)] for i in (1, 2)])
scale = np.diag(np.linalg.norm(cd0, axis=1))
cd = scale @ np.linalg.inv(np.linalg.solve(scale, cd0))
reference = root / "BKL046-30Dor-MUSE-cubo-ESO-20261203" / "ADP.2016-07-14T14-17-17.826.fits"
reference_header = fits.getheader(reference, "DATA")
psf = root / "BKL046-30Dor-MUSE-contrasto-PSF-locale-20261204" / "riscontro.json"
psf_bytes = psf.read_bytes()
reference_pin = json.loads(psf_bytes)["referenceDataHeaderSha256"]
if sha256(reference_header.tostring().encode("ascii")).hexdigest() != reference_pin:
    raise ValueError("Frozen A826 grid changed")
reference_wcs = WCS(reference_header).celestial
gx, gy = np.meshgrid(np.arange(222, 227), np.arange(286, 291))
target_x, target_y = gx.ravel(), gy.ravel()

def refraction(wave, temperature, vapor, pressure):
    inverse = (wave * 1e-4) ** -2
    index = 64.328 + 29498.1 / (146 - inverse) + 255.4 / (41 - inverse)
    factor = 1 + .003661 * temperature
    index *= pressure / 720.883 * (1 + (1.049 - .0157 * temperature) * 1e-6 * pressure) / factor
    index -= (.0624 - .000680 * inverse) * vapor / factor
    return 1 + 1e-6 * index

def compare(projected):
    delta = projected[:, None, :] - np.column_stack((target_x, target_y))[None, :, :]
    radial = np.hypot(delta[..., 0], delta[..., 1]) * .2
    linf = np.max(np.abs(delta), axis=-1)
    return dict(nearestArcsec=float(radial.min()),
                withinArcsec={str(r): int(np.count_nonzero(np.any(radial <= r, axis=1)))
                              for r in (.16, .2, .4, .6, 1.)},
                withinSquareHalfWidthPixels={str(r): int(np.count_nonzero(np.any(linf <= r, axis=1)))
                                            for r in (.8, 1.3, 1.8)})

log_pin = "c2caec4efa2dd221b70891f1b3b0bd3e234b4c96b74d2f5f64e62d29a75a1b39"
log = checked(detector["log_dir"] / "pipeline-A826.log", log_pin).decode("utf-8")
downloads = json.loads(checked(work / "acquisizione.json", acquisition_pin))
if len(downloads) != 4 or {r["raw"] for r in downloads} != {r["id"] for r in detector["raw"]["detectorFiles"]}:
    raise ValueError("Exposure set differs")
rows = []
for item, archived in zip(detector["raw"]["detectorFiles"], previous["records"], strict=True):
    label = item["id"]
    raw_path = detector["raw_dir"] / item["name"]
    with raw_path.open("rb") as stream:
        if detector["file_digest"](stream, "sha256").hexdigest() != item["sha256"]:
            raise ValueError("Pinned detector input differs")
    if detector["measure_one"](label, raw_path) != archived:
        raise ValueError("Detector wavelength replay differs")
    rawhead = fits.getheader(raw_path, 0)
    if rawhead["ESO INS DROT MODE"] != "SKY" or abs(rawhead["ESO INS DROT POSANG"]) > 1e-9:
        raise ValueError("Unexpected rotator orientation")
    start, end = [rawhead[f"ESO TEL PARANG {which}"] for which in ("START", "END")]
    if abs(start - end) >= 180:
        raise ValueError("Parallactic angle wraps")
    angle = np.deg2rad((start + end) / 2)
    dar_dir = np.array([-np.sin(angle), np.cos(angle)])
    by_exp = [line for line in log.splitlines() if f"[{label}_pst.rblog]" in line]
    summary, = [line for line in by_exp if "Filippenko" in line and "airmass=" in line]
    atmos = re.search(r"T=([0-9.]+).*?fp=([0-9.]+).*?P=([0-9.]+).*?airmass=([0-9.]+)", summary)
    if atmos is None:
        raise ValueError(f"Unexpected DAR log: {summary}")
    temperature, vapor, pressure, airmass = map(float, atmos.groups())
    if not any("barycentric radial velocity of -0.74 km/s" in line for line in by_exp):
        raise ValueError("Unexpected barycentric correction")
    entry, = [entry for entry in downloads if entry["raw"] == label]
    thin = work / entry["name"]
    checked(thin, entry["sha256"])
    h = fits.getheader(thin, "DATA")
    if h["CTYPE3"] != "AWAV" or h["CUNIT3"] != "Angstrom":
        raise ValueError("Unexpected spectral coordinates")
    w = WCS(naxis=2)
    w.wcs.ctype = ["RA---TAN", "DEC--TAN"]
    w.wcs.crval = [h["CRVAL1"], h["CRVAL2"]]
    w.wcs.crpix = center + [cal_header["CRPIX1"], cal_header["CRPIX2"]]
    w.wcs.cd = cd
    x, y, value, wave, slice_no = detector["captured"][label]
    focal, measured = [], []
    for i, record in enumerate(subset, 1):
        keep = (slice_no == i) & (abs(wave - 6568.74) < 6.1)
        if not keep.any():
            continue
        row = detector["trace"][i]
        left, right = [np.polynomial.polynomial.polyval(y[keep], [row[f"tc{side}_{j:02}"] for j in range(6)])
                       for side in (1, 2)]
        displacement = ((left + right) / 2 - x[keep]) * record["width"] / (right - left)
        focal.extend(coordinates(record, displacement))
        measured.extend(zip(wave[keep], value[keep]))
    focal = np.asarray(focal, dtype=np.float32).astype(float)
    wave, value = np.asarray(measured).T
    dr = np.rad2deg(np.tan(np.arccos(1 / airmass)) * (
        refraction(7000., temperature, vapor, pressure) -
        refraction(wave, temperature, vapor, pressure))) * 3600.
    corrected = (focal + dr[:, None] * dar_dir / .2).astype(np.float32).astype(float)
    sky = w.pixel_to_world(*(corrected - 1).T)
    projected = np.column_stack(reference_wcs.world_to_pixel(sky))
    if not np.all(np.isfinite(projected)):
        raise ValueError("Nonfinite projection")
    band = {}
    bary_wave = wave * (1 - .74 / 299792.458)
    for half in (.625, 1.25, 2.5, 6.):
        chosen = abs(bary_wave - 6568.74) <= half
        band[str(half)] = {}
        for tag, mask in (("all", chosen), ("high", chosen & (value > detector["threshold"])),
                          ("zero", chosen & (value == 0))):
            if not mask.any():
                raise ValueError("Empty comparison set")
            band[str(half)][tag] = dict(count=int(mask.sum()), **compare(projected[mask]))
    with fits.open(thin, memmap=True) as f:
        image = f["DATA"].data
        grid = h["CRVAL3"] + (np.arange(len(image)) + 1 - h["CRPIX3"]) * h["CD3_3"]
        nearest = np.argmin(abs(grid - 6568.74))
        output_wcs = WCS(h).celestial
        loc = np.column_stack(output_wcs.world_to_pixel(reference_wcs.pixel_to_world(target_x, target_y)))
        loc = np.rint(loc).astype(int)
        in_data = ((loc >= 0) & (loc < list(image.shape[:0:-1]))).all(axis=1)
        ix, iy = loc[in_data].T
        visible = int(np.isfinite(image[nearest, iy, ix]).sum())
    rows.append(dict(raw=label, singleCube=entry["id"], crval=list(w.wcs.crval),
                     logDar=summary.split("DAR for ", 1)[1],
                     selectedAirWavelength=float(grid[nearest]), targetFiniteNearest=visible,
                     darArcsecRange=[float(dr.min()), float(dr.max())], bands=band))

result = dict(schema="BKL046_30DOR_IFU24_NOMINAL_SKY_PROJECTION_V1",
              detectorCodeSha256=prior_code, detectorReportSha256=prior_report, logSha256=log_pin,
              singleExposureAcquisitionSha256=acquisition_pin, referenceDataHeaderSha256=reference_pin,
              frozenPatchReportSha256=sha256(psf_bytes).hexdigest(), calibrationAndRecipeSha256=additional_pins,
              referenceCentersZeroBased=list(zip(map(int,target_x),map(int,target_y))),
              projectedFocalCenterNominal=center.tolist(), airWavelengthBandCenter=6568.74,
              approximatePlacement=True, detectorSampleWeightsAvailable=False,
              relativeFrameOffsetCalibratedFromPixelTables=False,
              detectorCauseEstablished=False, nativePixInsightExecutions=0, scientificClosures=0, rows=rows)
with output.open("x", encoding="utf-8", newline="\n") as file:
    print(json.dumps(result, indent=2, sort_keys=True, allow_nan=False), file=file)
