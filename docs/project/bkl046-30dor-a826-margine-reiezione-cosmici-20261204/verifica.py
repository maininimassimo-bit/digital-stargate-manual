"""Test fixed-grid drizzle window margins with a port of median CR rejection."""
from collections import defaultdict
from hashlib import file_digest
from io import BytesIO
from itertools import product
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
        if file_digest(stream, "sha256").hexdigest() != expected:
            raise ValueError(f"Different input {path.name}")

kit = root / "BKL046-30Dor-A826-mappa-calibrazioni-20261204/muse-kit-1.6.2.tar.gz"
pin(kit, "a4e3ad0074d4487e65631b539ae64efc950aab7a881b79f0ee8e97e6e7802a4a")
with tarfile.open(kit) as tar:
    nested = tar.extractfile("muse-kit-1.6.2/muse-1.6.2.tar.gz").read()
with tarfile.open(fileobj=BytesIO(nested)) as tar:
    source = tar.extractfile("muse-1.6.2/muse/muse_resampling.c").read().decode()
radius = int(re.search(r"#define CR_LD (\d+)", source)[1])
for needle in ("CPL_STATS_MEDIAN | CPL_STATS_MAD", "level + aSigma * dev",
               "if (data[rows[irow]] > limit)", "dq[rows[irow]] |= EURO3D_COSMICRAY"):
    if needle not in source:
        raise ValueError(f"Rejection expression missing: {needle}")
log = root / "BKL046-30Dor-A826-origine-e-archivio-20261204/pipeline-A826.log"
pin(log, "c2caec4efa2dd221b70891f1b3b0bd3e234b4c96b74d2f5f64e62d29a75a1b39")
match = re.search(r"muse_exp_combine:.*Using median statistics \(([\d.]+) sigma level\)",
                  log.read_text(encoding="utf-8"))
sigma = float(match[1])
log = log.read_text(encoding="utf-8")
if 'pixfrac f=0.600,0.600,0.600, loop distance ld=1' not in log[log.index("start processing MUSE.2014-08-19T09:10:05.503_tpl.ab"):]:
    raise ValueError("Unexpected A826 drizzle configuration")
fixture = root / "BKL046-30Dor-A826-lettura-finestra-pixtable-20261204/muse_test_dar_check_pixtable.fits"
pin(fixture, "8eeb40f445d09f8b512055d5ac08e15f1405e20d1ccaee1cb9d1b29c9f1c537c")

step = 1.25
ref = 4599.98876953125
out_planes = np.flatnonzero((ref + np.arange(3801)*step >= 6563) &
                            (ref + np.arange(3801)*step <= 6575))
left, right = ref + out_planes[[0,-1]] * step
drizzle_radius = 1
drizzle_margin = (drizzle_radius + 0.5) * step
combined_margin = (drizzle_radius + radius + 0.5) * step
with open_fits(fixture, memmap=True) as hdus:
    table = hdus[1].data
    keep = (table["lambda"] >= left - 8) & (table["lambda"] <= right + 8)
    wave, x, y, data, variance = (table[k][keep].astype(float)
                                   for k in ("lambda", "xpos", "ypos", "data", "stat"))
    dq = table["dq"][keep]
if np.any(dq != 0) or not np.isfinite(np.array([wave,x,y,data,variance])).all():
    raise ValueError("Fixture selected region has unexpected initial quality flags or nonfinite data")

def round_away(a):
    return np.copysign(np.floor(np.abs(a) + 0.5), a).astype(np.int32)

cells = np.stack((round_away(x), round_away(y), round_away((wave - ref) / step + 1)-1), axis=1)
targets = tuple(product(range(-56,57), range(-10,11), map(int,out_planes)))
shifts = tuple(product(range(-1,2), repeat=3))
mask_bit = 1 << 30

def neighbours(cell, offsets):
    i,j,k = cell
    for a,b,c in offsets:
        yield i+a,j+b,k+c

def build_grid(margin):
    index = defaultdict(list)
    for row in np.flatnonzero((wave >= left - margin) & (wave <= right + margin)):
        index[tuple(cells[row])].append(row)
    return index

def do_drizzle(index, rejection, direction):
    # Statistics include previously tagged CRs. The input fixture has no other DQ bits.
    if direction == "X":
        reject_offsets = tuple(s for s in shifts if s[1] or s==(0,0,0))
    elif direction == "Y":
        reject_offsets = tuple(s for s in shifts if s[0] or s==(0,0,0))
    else:
        reject_offsets = shifts
    cosmic = set()
    if rejection:
        # Only cells visited by the requested output planes can affect the result.
        for cell, rows in index.items():
            if not out_planes[0]-1 <= cell[2] <= out_planes[-1]+1:
                continue
            context = [r for key in neighbours(cell, reject_offsets) for r in index.get(key, ())]
            if len(context) >= 3:
                values = data[context]
                median = np.median(values)
                mad = np.median(np.abs(values-median))
                cosmic.update(r for r in rows if data[r] > median + sigma*mad)
    float_out = np.zeros((len(targets),2), dtype=np.float64)
    quality = np.full(len(targets), mask_bit, dtype=np.int32)
    for idx, cell in enumerate(targets):
        rows = [r for key in neighbours(cell, shifts) for r in index.get(key,()) if r not in cosmic]
        if not rows:
            continue
        i,j,k = cell
        distance = np.vstack((np.abs(x[rows]-i), np.abs(y[rows]-j), np.abs(wave[rows]-(ref+k*step))))
        width_out = np.array([1.,1.,step])[:,None]
        width_in = 0.6*width_out
        weights = np.prod(np.clip((width_in+width_out)/2-distance,0,width_in)/width_in,axis=0)
        denom = weights.sum()
        if denom > 0:
            float_out[idx] = (np.dot(data[rows],weights)/denom,
                              np.dot(variance[rows],weights*weights)/(denom*denom))
            quality[idx] = 0
    return float_out,quality,cosmic

def compare(ref_values, candidate):
    a,dq,rays=ref_values
    b,new_dq,new_rays=candidate
    return dict(
        fluxDifferent=int(np.count_nonzero(a[:,0]!=b[:,0])),
        varianceDifferent=int(np.count_nonzero(a[:,1]!=b[:,1])),
        maskDifferent=int(np.count_nonzero(dq!=new_dq)),
        cosmicFlagDifferences=len(rays.symmetric_difference(new_rays)),
        maxAbsoluteFluxDifference=float(np.max(np.abs(a[:,0]-b[:,0]))))

grids={m:build_grid(m) for m in (0,drizzle_margin,combined_margin,8)}
if radius != 1 or sigma != 10 or drizzle_margin >= combined_margin:
    raise ValueError("Unexpected dependency width")
cases={}
for direction in ("X","Y","all"):
    reference=do_drizzle(grids[8],True,direction)
    variants={str(m):compare(reference,do_drizzle(grids[m],True,direction))
              for m in (0,drizzle_margin,combined_margin)}
    if any(variants[str(combined_margin)].values()) or not variants["0"]["fluxDifferent"]:
        raise ValueError("Unexpected positive or negative margin result")
    cases[direction] = dict(referenceCosmicFlags=len(reference[2]),
                            referenceSupported=int(np.count_nonzero(reference[1]==0)),
                            **variants)
control=compare(do_drizzle(grids[8],False,"X"),do_drizzle(grids[drizzle_margin],False,"X"))
if any(control.values()):
    raise ValueError("Kernel-only margin should pass with rejection disabled")
report=dict(gridVoxelCount=len(targets), referenceInputRows=len(wave), drizzleOnlyMarginAngstrom=drizzle_margin,
            withCosmicStatisticsMarginAngstrom=combined_margin, medianThresholdSigma=sigma,
            variantsBySpatialNeighbourMode=cases, noRejectionControl=control, nativeCPLRun=False,
            realA826Reconstruction=False)
with output.open("xb") as stream:
    stream.write((json.dumps(report,indent=2,sort_keys=True)+"\n").encode())
