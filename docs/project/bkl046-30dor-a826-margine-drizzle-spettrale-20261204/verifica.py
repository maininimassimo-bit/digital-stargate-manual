"""Measure the spectral halo for a fixed linear A826 grid on the AIP DAR fixture."""
import hashlib
from io import BytesIO
import json
from pathlib import Path
import re
import sys
import tarfile

root, runtime, output = map(Path, sys.argv[1:])
sys.path.insert(0, str(runtime))
import numpy as np
from astropy.io.fits import open as open_fits

def pin(path, expected):
    with path.open("rb") as stream:
        actual = hashlib.file_digest(stream, "sha256").hexdigest()
    if actual != expected:
        raise ValueError(f"Different input: {path.name}")
    return actual

kits = root / "BKL046-30Dor-A826-mappa-calibrazioni-20261204"
kit = kits / "muse-kit-1.6.2.tar.gz"
kit_hash = pin(kit, "a4e3ad0074d4487e65631b539ae64efc950aab7a881b79f0ee8e97e6e7802a4a")
with tarfile.open(kit) as tar:
    nested = tar.extractfile("muse-kit-1.6.2/muse-1.6.2.tar.gz").read()
with tarfile.open(fileobj=BytesIO(nested)) as tar:
    sources = {f: tar.extractfile(f"muse-1.6.2/muse/{f}").read().decode()
               for f in ("muse_instrument.h", "muse_pixgrid.c", "muse_resampling.c")}
sampling = float(re.search(r"kMuseSpectralSamplingA = ([0-9.]+);", sources["muse_instrument.h"])[1])
for needle, name in [
    ("lround((lbda[n] - crval3) / cd33 + crpix3) - 1", "muse_pixgrid.c"),
    ("l2 = l - ld; l2 <= l + ld", "muse_resampling.c"),
    ("(zin + zout) / 2. - dz", "muse_resampling.c"),
    ("sumstat += stat[rows2[n]] * weight*weight", "muse_resampling.c"),
]:
    if needle not in sources[name]:
        raise ValueError(f"Source expression changed: {name}")

log_path = root / "BKL046-30Dor-A826-origine-e-archivio-20261204/pipeline-A826.log"
pin(log_path, "c2caec4efa2dd221b70891f1b3b0bd3e234b4c96b74d2f5f64e62d29a75a1b39")
match = re.search(r'muse_exp_combine:.*Starting resampling, using method "drizzle" '
                  r'\(pixfrac f=([.0-9]+),([.0-9]+),([.0-9]+), loop distance ld=(\d+)\)',
                  log_path.read_text(encoding="utf-8"))
fraction, loop = float(match[3]), int(match[4])
pub = root / "BKL046-30Dor-MUSE-cubo-ESO-20261203/ADP.2016-07-14T14-17-17.826.fits"
with open_fits(pub, memmap=True) as hdus:
    h = hdus["DATA"].header
    if (h["CTYPE3"], h["CUNIT3"]) != ("AWAV", "Angstrom"):
        raise ValueError("Unexpected spectral axis")
    if any(h[f"CD{i}_{j}"] != 0 for i, j in ((1, 3), (2, 3), (3, 1), (3, 2))):
        raise ValueError("Spectral axis is coupled")
    step, ref, pos = h["CD3_3"], h["CRVAL3"], h["CRPIX3"]
    planes = np.arange(h["NAXIS3"], dtype=np.int64)
    centres = (planes + 1 - pos) * step + ref
if step <= 0:
    raise ValueError("Unexpected increasing-axis convention")

fixture = root / "BKL046-30Dor-A826-lettura-finestra-pixtable-20261204/muse_test_dar_check_pixtable.fits"
fixture_hash = pin(fixture, "8eeb40f445d09f8b512055d5ac08e15f1405e20d1ccaee1cb9d1b29c9f1c537c")
with open_fits(fixture, memmap=True) as hdus:
    t = hdus[1].data
    wave, data, var = (t[k].astype(np.float64) for k in ("lambda", "data", "stat"))
    dq = t["dq"].copy()

# C lround rounds midpoint values away from zero. All tested planes are
# interior to the fixed grid, so grid clipping is irrelevant to their support.
coordinates = (wave - ref) / step + pos
grid = np.copysign(np.floor(np.abs(coordinates) + 0.5), coordinates).astype(np.int64) - 1
band = (centres >= 6563.0) & (centres <= 6575.0)
grid_centres = centres[band]
input_width = fraction * sampling
support = (input_width + step) / 2
visited_bound = (loop + 0.5) * step

def selected_rows(plane, centre, halo):
    keep = (dq == 0) & (np.abs(grid - plane) <= loop)
    if halo is not None:
        keep &= (wave >= grid_centres[0] - halo) & (wave <= grid_centres[-1] + halo)
    rows = np.flatnonzero(keep)
    distance = np.abs(wave[rows] - centre)
    numerator = np.where(distance + step / 2 <= input_width / 2, step, support - distance)
    weight = np.clip(numerator, 0, input_width) / input_width
    return rows, weight

planes_report = []
for plane, centre in zip(planes[band], grid_centres):
    all_rows, weights = selected_rows(plane, centre, None)
    if len(all_rows) == 0 or not np.isfinite(data[all_rows]).all() or not np.isfinite(var[all_rows]).all():
        raise ValueError("Fixture has empty or nonfinite eligible data in the test band")
    a = wave[all_rows]
    independent = np.maximum(0, np.minimum(a + input_width / 2, centre + step / 2)
                             - np.maximum(a - input_width / 2, centre - step / 2)) / input_width
    if not np.allclose(independent, weights, rtol=0, atol=1e-14):
        raise ValueError("Independent interval overlap differs")
    experiments = {}
    for name, margin in (("none", 0), ("positiveOverlap", support), ("allVisited", visited_bound)):
        rows, w = selected_rows(plane, centre, margin)
        positive = w > 0
        sum_w = np.sum(w[positive])
        if sum_w <= 0:
            raise ValueError("No spectral support")
        experiments[name] = dict(
            lostVisited=int(len(all_rows) - len(rows)),
            lostPositive=int(np.count_nonzero(weights) - np.count_nonzero(w)),
            weightedData=float(np.sum(data[rows[positive]] * w[positive]) / sum_w),
            propagatedVariance=float(np.sum(var[rows[positive]] * w[positive] ** 2) / sum_w ** 2))
        if name != "none" and not np.array_equal(rows[positive], all_rows[weights > 0]):
            raise ValueError("Positive spectral contributors lost")
        if name == "allVisited" and not np.array_equal(rows, all_rows):
            raise ValueError("Grid-neighbour contributors lost")
    planes_report.append(dict(centreAngstrom=float(centre), indexZeroBased=int(plane), **experiments))

if not any(row["none"]["lostPositive"] for row in planes_report):
    raise ValueError("Unpadded negative control did not remove contributing samples")
if not any(row["positiveOverlap"]["lostVisited"] for row in planes_report):
    raise ValueError("Fixture did not distinguish positive support and visited cells")

result = dict(museKitSha256=kit_hash, fixtureSha256=fixture_hash, spectralStepAngstrom=step,
              pixfracSpectral=fraction, neighbourCells=loop,
              positiveOverlapHaloAngstrom=support, allVisitedHaloAngstrom=visited_bound,
              fixedGridInteriorPlanes=planes_report, fullSpatialDrizzleVerified=False,
              originalA826PixelTablesUsed=False)
with output.open("xb") as stream:
    stream.write((json.dumps(result, indent=2, sort_keys=True) + "\n").encode())