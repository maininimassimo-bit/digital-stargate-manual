import csv
from collections import Counter
from hashlib import file_digest
import json
from pathlib import Path
import sys

sys.path.insert(0, sys.argv.pop(1))
import numpy as np
from astropy.coordinates import SkyCoord
from astropy.io import fits
from astropy.time import Time
from astropy.wcs import WCS

ROOT = Path("O:/")
BASES = [ROOT / f"BKL046-IC1805-IGAPS-{name}-v1" for name in ("trasferimento", "continuo")]
MAP = ROOT / "BKL046-IC1805-IGAPS-v1"
CATALOG = ROOT / "BKL046-IC1805-Gaia-v1/gaia-esa.csv"
PINS = [
    "d2d13578812ca6d6d629b2380dfd24a770e934d5169d08cf8fea841fe796f865",
    "9f2f44db691c31316754735e2036c85250802210b9dd819a4c51afd68fa63b54",
    "94999d60422202ab0be2c9399744254c82171afbe84a65726a6177a0da66bf48",
    "d2976d0ce4e7801258ba4d5b878f964e08a09e08ca307883dc10391a46b9f8ad",
]
PAIRS = [(373926, 373929), (1027135, 1027138)]
SIZES = (1, 3, 7)
SY, SX = np.mgrid[-32:32, -32:32]
DESIGN = np.column_stack((np.ones(SX.size), SX.ravel()/64, SY.ravel()/64))
PROJECTION = np.linalg.pinv(DESIGN)


def checked(path, digest):
    with path.open("rb") as handle:
        if file_digest(handle, "sha256").hexdigest() != digest:
            raise ValueError(f"Input hash mismatch: {path}")
    return path


def seal(path, value):
    raw = (json.dumps(value, indent=2, sort_keys=True, allow_nan=False) + "\n").encode()
    if path.exists():
        if path.read_bytes() != raw:
            raise ValueError(f"Replay mismatch: {path}")
    else:
        with path.open("xb") as handle:
            handle.write(raw)


def load(base, row, maps):
    entry = maps[row["confmap"]]
    science = checked(base / row["file"], row["sha256"])
    confidence = checked(MAP / "confmap" / entry["file"], entry["sha256"])
    with fits.open(science, memmap=False) as raw, fits.open(confidence, memmap=False) as conf:
        h = raw[1].header
        quality = conf[row["ccd"]]
        if (h["RUN"], h["IMAGEID"], h["CCDNAME"]) != (
            row["run"], row["ccd"], quality.header["CCDNAME"]
        ):
            raise ValueError("CCD identity mismatch")
        data = raw[1].data.astype(float)
        good = np.isfinite(data) & (data < .8*h["SATURATE"]) & (quality.data >= 80)
        return dict(data=data * 10**(-.4*(h["PHOTZP"]-25)), good=good,
                    wcs=WCS(h, naxis=2), mjd=h["MJD-OBS"], ccd=row["ccd"])


def project_stars(stars, frame):
    ra, dec, pr, pd, ref = stars
    known = np.isfinite(pr+pd+ref)
    dt = Time(frame["mjd"], format="mjd").jyear-ref[known]
    epoch_ra, epoch_dec = ra.copy(), dec.copy()
    epoch_ra[known] += pr[known]*dt/(3.6e6*np.cos(np.deg2rad(dec[known])))
    epoch_dec[known] += pd[known]*dt/3.6e6
    return frame["wcs"].world_to_pixel(SkyCoord(epoch_ra, epoch_dec, unit="deg"))


def inside(x, y, shape):
    return (np.isfinite(x+y) & (x >= 0) & (y >= 0)
            & (x < shape[1]-1) & (y < shape[0]-1)).all()


def interpolate(frame, x, y):
    i, j = np.floor(x).astype(int), np.floor(y).astype(int)
    dx, dy = x-i, y-j
    value = np.zeros_like(x)
    for oy, wy in enumerate((1-dy, dy)):
        for ox, wx in enumerate((1-dx, dx)):
            if not frame["good"][j+oy, i+ox].all():
                return None
            value += wx*wy*frame["data"][j+oy, i+ox]
    return value


def detrend(patch):
    flat = patch.ravel()
    res = flat-DESIGN@(PROJECTION@flat)
    mad = 1.4826*np.median(np.abs(res-np.median(res)))
    if mad <= 0 or np.max(np.abs(res)) > 15*mad:
        return None
    return res.reshape(patch.shape)


def measure(a, b, n):
    def sums(patch):
        windows = np.lib.stride_tricks.sliding_window_view(patch,(n,n))[::n+2,::n+2]
        return windows.sum(axis=(-1,-2)).ravel()
    a, b = sums(a), sums(b)
    va, vb = np.var(a, ddof=1), np.var(b, ddof=1)
    plus = np.var((a+b)/np.sqrt(2), ddof=1)
    minus = np.var((a-b)/np.sqrt(2), ddof=1)
    cross = np.cov(a,b,ddof=1)[0,1]
    np.testing.assert_allclose([plus,minus],[(va+vb)/2+cross,(va+vb)/2-cross],
                               rtol=1e-12,atol=1e-12)
    ratio = np.sqrt(va*vb)
    return dict(varA=float(va), varB=float(vb), sum=float(plus), difference=float(minus),
                cross=float(cross), correlation=float(cross/ratio), samples=len(a))


def paired_tiles(frame, others, stars):
    gx, gy = project_stars(stars, frame)
    count = Counter()
    tiles = []
    for iy, y in enumerate(range(64, frame["data"].shape[0]-64,128)):
        for ix, x in enumerate(range(64, frame["data"].shape[1]-64,128)):
            if np.any((gx-x)**2+(gy-y)**2 <= 64**2):
                count["GAIA_NEIGHBOR"] += 1
                continue
            if not frame["good"][y+SY,x+SX].all():
                count["REFERENCE_QUALITY"] += 1
                continue
            corners = frame["wcs"].pixel_to_world(x+SX[::63,::63], y+SY[::63,::63])
            candidates = [other for other in others if inside(
                *other["wcs"].world_to_pixel(corners), other["data"].shape)]
            if len(candidates) != 1:
                count["NO_UNIQUE_FULL_OVERLAP"] += 1
                continue
            other = candidates[0]
            world = frame["wcs"].pixel_to_world(x+SX,y+SY)
            u,v = other["wcs"].world_to_pixel(world)
            b = interpolate(other,u,v) if inside(u,v,other["data"].shape) else None
            if b is None:
                count["PARTNER_QUALITY_OR_EDGE"] += 1
                continue
            a,b = detrend(frame["data"][y+SY,x+SX]),detrend(b)
            if a is None or b is None:
                count["EXTREME_OR_DEGENERATE_RESIDUAL"] += 1
                continue
            count["ACCEPTED"] += 1
            tiles.append(dict(ccd=frame["ccd"], partnerCCD=other["ccd"], center=[x,y],
                              parity=(ix+iy)%2, apertures={n:measure(a,b,n) for n in SIZES}))
    return count, tiles


def summarize(rows):
    summaries = []
    for n in SIZES:
        values = [tile["apertures"][n] for tile in rows]
        errors = []
        for parity in (0,1):
            train = [tile["apertures"][n] for tile in rows if tile["parity"] == parity]
            held = [tile["apertures"][n] for tile in rows if tile["parity"] != parity]
            if min(len(train),len(held)) < 8:
                continue
            factor = float(np.median([2*v["cross"]/(v["varA"]+v["varB"]) for v in train]))
            for v in held:
                marginal = (v["varA"]+v["varB"])/2
                errors.append([abs(marginal/v["difference"]-1),
                               abs(marginal*(1-factor)/v["difference"]-1)])
        summaries.append(dict(side=n, tiles=len(values),
            medianSumOverDifference=float(np.median([v["sum"]/v["difference"] for v in values])),
            medianCorrelation=float(np.median([v["correlation"] for v in values])),
            positiveCovarianceTiles=sum(v["cross"] > 0 for v in values),
            diagnosticHeldoutTiles=len(errors),
            medianAbsoluteRelativeError=np.median(errors,axis=0).tolist() if errors else None))
    return summaries


def main():
    out = Path(sys.argv[1])
    paths = [base/"acquisizione.json" for base in BASES] + [MAP/"acquisizione-confmap.json", CATALOG]
    for path,digest in zip(paths,PINS,strict=True):
        checked(path,digest)
    left,right,maps = [json.loads(path.read_bytes()) for path in paths[:3]]
    protocol = dict(schema="BKL046_IC1805_IGAPS_PAIRED_BACKGROUND_V1", axis="NOISE_FLUX/3",
        inputSHA256=dict(zip((str(path) for path in paths),PINS,strict=True)),
        runs=PAIRS, band="r_i", reference="0834 native pixel grid",
        partner="0834o bilinear WCS, all four taps must pass QC",
        tileSide=64, stride=128, confidenceMinimum=80, maximumSaturationFraction=.8,
        gaiaCenterExclusionPixels=64, maximumResidualRobustSigma=15, apertureSides=SIZES,
        apertureStride="side+2", normalization="10**(-0.4*(PHOTZP-25))",
        residual="fit and subtract a plane independently for each registered tile",
        diagnostic="train median normalized cross term from opposite lattice parity; both diagnostic estimates use measured held-out marginal variances",
        scope="illuminated residuals, including remaining sky, seeing, registration and detector effects")
    seal(out/"protocollo-finale.json",protocol)
    control = np.random.default_rng(46)
    a,b,common = control.normal(size=(3,64,64))
    for n in SIZES:
        normal,shared = measure(a,b,n),measure(a+common,b+common,n)
        np.testing.assert_allclose(normal["difference"],shared["difference"],rtol=1e-13)
        if shared["sum"] <= normal["sum"]:
            raise ValueError("Shared-signal control did not increase sum variance")
    detail,summary = [],[]
    for run, partner in PAIRS:
        refs = [load(BASES[0],r,maps) for r in left if r["run"] == run and r["band"] == "r_i"]
        others = [load(BASES[1],r,maps) for r in right if r["run"] == partner and r["band"] == "r_i"]
        with CATALOG.open(newline="",encoding="utf-8-sig") as handle:
            rows=list(csv.DictReader(handle))
        stars = [np.array([float(r[k]) if r[k] else np.nan for r in rows])
                 for k in ("ra","dec","pmra","pmdec","ref_epoch")]
        tiles=[]
        selections={}
        for frame in refs:
            reasons, accepted = paired_tiles(frame,others,stars)
            selections[frame["ccd"]] = dict(reasons)
            tiles.extend(accepted)
        if not tiles:
            raise ValueError(f"No paired tiles for {run}")
        detail.append(dict(runs=[run,partner], selection=selections, tiles=tiles))
        summary.append(dict(runs=[run,partner], selection=selections, apertures=summarize(tiles)))
    seal(out/"riscontro.json",detail)
    seal(out/"riepilogo.json",dict(axis="NOISE_FLUX/3", sharedSignalControl=True,
                                 varianceIdentityVerified=True, pairs=summary,
                                 scientificClosure=False))


if __name__ == "__main__":
    main()
