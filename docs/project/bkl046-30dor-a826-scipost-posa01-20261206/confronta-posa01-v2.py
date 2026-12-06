"""Compare the five archived OH samples for a selected A826 exposure on a fixed grid."""
import argparse
from hashlib import file_digest, sha256
import json
from pathlib import Path
import sys

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("project", type=Path)
parser.add_argument("runtime", type=Path)
parser.add_argument("report", type=Path)
parser.add_argument("--archive", type=Path)
parser.add_argument("--pose", type=int, choices=range(1,5), default=1)
args = parser.parse_args()
sys.path.insert(0, str(args.runtime))
import numpy as np
from astropy import units as u
from astropy.io import fits
from astropy.wcs import WCS


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def wavelength(header, count):
    if header["CTYPE3"] != "AWAV":
        raise ValueError("Air wavelength axis required")
    w = WCS(header)
    spectral = w.spectral
    coordinates = spectral.pixel_to_world_values(np.arange(count))
    axis = (coordinates * u.Unit(spectral.world_axis_units[0])).to_value(u.AA)
    if not np.all(np.diff(axis) > 0):
        raise ValueError("Spectral samples must increase")
    return axis



def fits_unit(text):
    # The archived STAT header wraps the entire DATA expression in a square.
    if text.startswith("(") and text.endswith(")**2"):
        return u.Unit(text[1:-4], format="fits") ** 2
    return u.Unit(text, format="fits")


def same_units(expected, actual):
    if not all(expected) or not all(actual):
        return False
    if expected == actual:
        return True
    try:
        # Keep the samples unchanged. Dimensional equivalence alone is insufficient.
        return all(fits_unit(left) == fits_unit(right) for left, right in zip(expected, actual))
    except ValueError:
        return False


def paired_maps(path, wavelengths, sky, units):
    with fits.open(path, memmap=True) as f:
        data, stat = f["DATA"], f["STAT"]
        if data.shape != stat.shape or len(data.shape) != 3:
            raise ValueError("Invalid DATA/STAT geometry")
        actual_units = tuple(ext.header.get("BUNIT") for ext in (data, stat))
        if not same_units(units, actual_units):
            raise ValueError("Different or absent DATA/STAT units")
        samples = wavelength(data.header, data.shape[0])
        indices = np.abs(samples[:, None] - wavelengths[None, :]).argmin(axis=0)
        error = samples[indices] - wavelengths
        if len(set(indices)) != 5 or np.max(np.abs(error)) > .01:
            raise ValueError("No direct spectral pairing within 0.01 Angstrom")
        x, y = WCS(data.header).celestial.world_to_pixel(sky)
        if not (np.isfinite(x).all() and np.isfinite(y).all()):
            raise ValueError("Invalid mapping to comparison sky grid")
        x = np.where(np.abs(x - np.rint(x)) < 1e-7, np.rint(x), x)
        y = np.where(np.abs(y - np.rint(y)) < 1e-7, np.rint(y), y)
        ix, iy = np.floor(x).astype(int), np.floor(y).astype(int)
        dx, dy = x-ix, y-iy
        flux = np.zeros((5, *x.shape))
        variance = np.zeros_like(flux)
        valid = np.ones_like(flux, dtype=bool)
        for sx, sy, weights in ((0,0,(1-dx)*(1-dy)), (1,0,dx*(1-dy)),
                                (0,1,(1-dx)*dy), (1,1,dx*dy)):
            px, py = ix+sx, iy+sy
            inside = ((px >= 0) & (px < data.shape[-1]) &
                      (py >= 0) & (py < data.shape[-2]))
            px = np.clip(px, 0, data.shape[-1]-1)
            py = np.clip(py, 0, data.shape[-2]-1)
            # Read only the five planes, including for multi-GiB candidate cubes.
            values = np.stack([data.data[i, py, px] for i in indices])
            noise = np.stack([stat.data[i, py, px] for i in indices])
            good = inside & np.isfinite(values) & np.isfinite(noise) & (noise > 0)
            valid &= good | (weights <= 1e-10)
            flux += np.where(good, values, 0)*weights
            variance += np.where(good, noise, 0)*weights**2
    return flux, variance, valid, error


def stats(values):
    if not values.size:
        return {"n": 0}
    q10, median, q90 = np.quantile(values, [.1, .5, .9])
    return {"n": int(values.size), "q10": float(q10), "median": float(median),
            "q90": float(q90), "maxAbs": float(np.max(np.abs(values)))}


root = args.project
catalog = root/"BKL046-30Dor-A826-proiezione-IFU24-20261204"
exposures = (
    "MUSE.2014-08-19T09:10:05.503",
    "MUSE.2014-08-19T09:21:26.136",
    "MUSE.2014-08-19T09:32:45.366",
    "MUSE.2014-08-19T09:44:05.439",
)
raw = exposures[args.pose-1]
manifest = catalog/"acquisizione.json"
if digest(manifest) != "8e0b180a690bb6c23cffc615c025a68b041ef84d0b18bb4050a072de77e04290":
    raise ValueError("Archive catalogue differs")
records = [record for record in json.loads(manifest.read_bytes()) if record["raw"] == raw]
if len(records) != 1:
    raise ValueError("Expected one archive exposure")
record = records[0]
reference = catalog/record["name"]
if digest(reference) != record["sha256"]:
    raise ValueError("Historical OH cutout differs")
with fits.open(reference, memmap=True) as f:
    if f[0].header["PROV1"] != raw+".fits" or f[0].header["ARCFILE"] != record["id"]+".fits":
        raise ValueError("Wrong historical exposure")
    header = f["DATA"].header
    wavelengths = wavelength(header, f["DATA"].shape[0])
    if len(wavelengths) != 5 or abs(wavelengths[2]-6568.74) > .01:
        raise ValueError("Historical OH grid differs")
    units = tuple(f[name].header.get("BUNIT") for name in ("DATA", "STAT"))
    footprint = root/"BKL046-30Dor-MUSE-cubo-ESO-20261203/ADP.2016-07-14T14-17-17.826.fits"
    grid = fits.getheader(footprint, "DATA")
    projection = catalog/"riscontro.json"
    if digest(projection) != "0fee8aa9f97cdaf53d13e28d86b5679d877fa2c7659fc271166e3d1a5077cfa8":
        raise ValueError("Archive grid evidence differs")
    pin = json.loads(projection.read_bytes())["referenceDataHeaderSha256"]
    if sha256(grid.tostring().encode("ascii")).hexdigest() != pin:
        raise ValueError("Comparison sky grid differs")

xy_y, xy_x = np.mgrid[238:339,174:275]
sky = WCS(grid).celestial.pixel_to_world(xy_x, xy_y)
distance = np.hypot(xy_x-224, xy_y-288)*.2
regions = {
    "target25": (abs(xy_x-224)<=2)&(abs(xy_y-288)<=2),
    "annulus1.5-6arcsec": (distance >= 1.5)&(distance < 6),
    "annulus6-10arcsec": (distance >= 6)&(distance < 10),
}

candidate = reference
candidate_hash = record["sha256"]
receipt_hash = None
if args.archive:
    receipt = args.archive/"riscontro-scipost.json"
    receipt_hash = digest(receipt)
    proof = json.loads(receipt.read_bytes())
    if (proof["stage"] != raw+"_pst" or proof["verifiedInputIfus"] != 24
            or proof["archiveContentVerified"] is not True):
        raise ValueError("Receipt does not bind verified selected-pose output")
    candidate = args.archive/"DATACUBE_FINAL.fits"
    candidate_hash = digest(candidate)
    if candidate_hash != proof["products"][candidate.name]["sha256"]:
        raise ValueError("Candidate output differs from archive receipt")

ref, ref_var, ref_ok, _ = paired_maps(reference, wavelengths, sky, units)
run, run_var, run_ok, error = paired_maps(candidate, wavelengths, sky, units)
if not args.archive and (not np.array_equal(ref_ok, run_ok) or not np.array_equal(ref, run)):
    raise ValueError("Archive self comparison differs")

comparisons = {}
for name, region in regions.items():
    baseline = region & ref_ok.all(axis=0)
    candidate_ok = region & run_ok.all(axis=0)
    common = baseline & candidate_ok
    result = {
        "referenceValid": int(baseline.sum()), "candidateValid": int(candidate_ok.sum()),
        "commonValid": int(common.sum()), "maskDisagreement": int((baseline ^ candidate_ok).sum()),
        "fluxDifferenceByChannel": [stats(a[common]) for a in run-ref],
        "varianceDifferenceByChannel": [stats(a[common]) for a in run_var-ref_var],
    }
    for sides in (1,2):
        contrast = lambda flux: flux[2]-.5*(flux[2-sides]+flux[2+sides])
        result[f"contrastSides{sides}"] = {
            "reference": stats(contrast(ref)[common]), "candidate": stats(contrast(run)[common]),
            "difference": stats((contrast(run)-contrast(ref))[common]),
        }
    comparisons[name] = result

if not args.archive and not any(item["commonValid"] for item in comparisons.values()):
    raise ValueError("Self comparison has no valid support in any aperture")

report = {
    "scope": ("first exposure only" if args.pose==1 else f"exposure {args.pose} only")
             if args.archive else "historical archive self comparison",
    "raw": raw, "referenceSha256": record["sha256"], "candidateSha256": candidate_hash,
    "archiveReceiptSha256": receipt_hash, "gridHeaderSha256": pin,
    "airWavelengthsAngstrom": wavelengths.tolist(), "channelOffsetsAngstrom": error.tolist(),
    "units": units, "comparisons": comparisons,
    **({"candidateUnits": [fits.getval(candidate, "BUNIT", extname=name) for name in ("DATA", "STAT")]}
       if args.archive else {}),
    "varianceScope": "diagonal input variance propagated by squared bilinear weights",
    "scientificEquivalenceVerified": False,
}
with args.report.open("x", encoding="utf-8", newline="\n") as out:
    json.dump(report, out, sort_keys=True, indent=2)
    out.write("\n")