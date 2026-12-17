"""Compare spatially paired Zubercal and archival ZTF PSF magnitudes."""
from collections import Counter, defaultdict
from hashlib import file_digest, sha256
from itertools import combinations
import json
from pathlib import Path
import sys
import warnings

ACQ_SHA = "e49ce787ea1a676e54b4362d1e218075d47d6875c53872370af6f67cff5e8c07"
ROSTER = Path("U:/coordinatore-r4-bkl046/BKL046-MARS-ZTF-notti-indipendenti-20261206")
ROSTER_SHA = "89d7b856c9d2c24017503382e4aa2102ae81da54da2e4b3d4f5131100e70254a"
FIELDS = {
    "Orion": ("ztf_0835_1040_r.parquet", 408, 83.69, -3.23),
    "M20": ("ztf_2695_0780_r.parquet", 282, 269.84, -24.68),
}
RC = 28
COLS = ("objectid", "mjd", "mag", "magerr", "fieldid", "rcidin", "info", "flag", "objra", "objdec")


def sha(path):
    with path.open("rb") as reader:
        return file_digest(reader, "sha256").hexdigest()


def read(path, expected):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != expected:
        raise ValueError(f"Unexpected source: {path.name}")
    return json.loads(raw)


def checked(path, item):
    if path.stat().st_size != item["bytes"] or sha(path) != item["sha256"]:
        raise ValueError(f"Data bytes differ: {path.name}")
    return path


def match(zx, zy, ox, oy, np):
    # This small tangent plane is sufficient for a one-arcsecond cross-match.
    radius = .8
    groups = defaultdict(list)
    for i, (x, y) in enumerate(zip(ox, oy, strict=True)):
        groups[int(np.floor(x / radius)), int(np.floor(y / radius))].append(i)
    proposed = {}
    counts = Counter()
    for i, (x, y) in enumerate(zip(zx, zy, strict=True)):
        gx, gy = int(np.floor(x / radius)), int(np.floor(y / radius))
        candidates = [j for a in range(gx - 1, gx + 2) for b in range(gy - 1, gy + 2)
                      for j in groups[a, b] if (x - ox[j])**2 + (y - oy[j])**2 <= radius**2]
        if len(candidates) == 1:
            proposed[i] = candidates[0]
            counts[candidates[0]] += 1
    return {i: j for i, j in proposed.items() if counts[j] == 1}


def robust(values, np):
    residual = values - np.median(values)
    return dict(p90AbsCenteredMmag=float(np.percentile(np.abs(residual), 90) * 1000),
                medianMmag=float(np.median(values) * 1000))


def main(root, output, retry_path=None):
    catalogue = read(root / "acquisizione.json", ACQ_SHA)
    entries = {item["name"]: item for item in catalogue["inputs"]}
    retry_sha = None
    if retry_path is not None:
        retry_sha = sha(retry_path)
        for retry in json.loads(retry_path.read_bytes()):
            if retry["name"] not in entries or retry["url"] != entries[retry["name"]]["url"]:
                raise ValueError("Retry source differs")
            if retry["downloaded"]:
                entries[retry["name"]] = retry
    roster = read(ROSTER / "acquisizione-v3.json", ROSTER_SHA)
    sys.path[:0] = [str(root / "runtime"), "O:/BKL046-ACS-WFC-runtime-7.2.0"]
    import numpy as np
    import pyarrow
    import pyarrow.parquet as pq
    from astropy import units as u
    from astropy.coordinates import EarthLocation, SkyCoord
    from astropy.io import fits
    from astropy.time import Time
    from astropy.utils import iers
    from astropy.wcs import FITSFixedWarning, WCS
    if pyarrow.__version__ != "19.0.1" or np.__version__ != "2.3.5":
        raise ValueError("Unexpected numeric environment")
    iers.conf.auto_download = False
    warnings.filterwarnings("ignore", category=FITSFixedWarning)
    observatory = EarthLocation.from_geodetic(-116.863 * u.deg, 33.356 * u.deg, 1706 * u.m)

    results = {}
    for field, (tile, fieldid, ra0, dec0) in FIELDS.items():
        epochs = [r for r in roster["inputs"] if (r["field"], r["role"]) == (field, "science")]
        evidence = checked(root / "inputs" / tile, entries[tile])
        table = pq.read_table(evidence, columns=list(COLS), filters=[
            ("fieldid", "=", fieldid), ("rcidin", "=", RC), ("flag", "=", 0)
        ])
        z = {name: table[name].to_numpy() for name in COLS}
        use = {}
        removed = []
        visits = {}
        for record in epochs:
            ref = record["referenceId"]
            psf_name = record["path"].replace("_sciimg.fits", "_psfcat.fits")
            if not entries[psf_name]["downloaded"]:
                removed.append(ref)
                continue
            science = checked(ROSTER / "ritagli" / record["path"], record)
            hdr = fits.getheader(science)
            utc_mjd = hdr["OBSJD"] - 2400000.5
            wcs = WCS(hdr).celestial
            narrow = (np.abs(z["mjd"] - utc_mjd) < .012) & (z["magerr"] > 0) & (z["magerr"] <= 500)
            narrow &= (z["mag"] >= 15) & (z["mag"] <= 18) & ((z["info"] & (1 << 25)) == 0)
            rows = {k: v[narrow] for k, v in z.items()}
            t = Time(utc_mjd, format="mjd", scale="utc", location=observatory) + hdr["EXPTIME"] * .5 * u.s
            coords = SkyCoord(rows["objra"] * u.deg, rows["objdec"] * u.deg)
            arrival = (t + t.light_travel_time(coords)).utc.mjd
            offset = (rows["mjd"] - arrival) * 86400
            x, y = wcs.world_to_pixel_values(rows["objra"], rows["objdec"])
            good = (np.abs(offset) <= 25) & (x >= 0) & (x < hdr["NAXIS1"]) & (y >= 0) & (y < hdr["NAXIS2"])
            indexes = np.flatnonzero(good)
            multiplicity = Counter(int(i) for i in rows["objectid"][indexes])
            indexes = np.asarray([i for i in indexes if multiplicity[int(rows["objectid"][i])] == 1], dtype=int)
            psf = checked(root / "inputs" / psf_name, entries[psf_name])
            with fits.open(psf, memmap=False) as stack:
                ph = stack[0].header
                if (ph["FIELDID"] != fieldid or ph["RCID"] != RC or abs(ph["OBSMJD"] - utc_mjd) > 1e-6
                        or (ph["INFOBITS"] & (1 << 25))):
                    raise ValueError(f"Unexpected native catalogue identity or image quality: {ref}")
                values = stack["PSF_CATALOG"].data
                clean = (values["flags"] == 0) & (values["sigmag"] > 0) & (values["sigmag"] <= .05)
                clean &= np.isfinite(values["mag"]) & np.isfinite(values["ra"]) & np.isfinite(values["dec"])
                orig = {k: values[k][clean].astype(float) for k in ("ra", "dec", "mag")}
                zp = float(ph["MAGZP"])
            ra_scale = 3600 * np.cos(np.deg2rad(dec0))
            matched = match((rows["objra"][indexes] - ra0) * ra_scale, (rows["objdec"][indexes] - dec0) * 3600,
                            (orig["ra"] - ra0) * ra_scale, (orig["dec"] - dec0) * 3600, np)
            use[ref] = {}
            accepted_offsets = []
            for local_index, native_index in matched.items():
                i = indexes[local_index]
                source = int(rows["objectid"][i])
                sector = int(4 * x[i] / hdr["NAXIS1"]) + 4 * int(4 * y[i] / hdr["NAXIS2"])
                use[ref][source] = (float(rows["mag"][i]), orig["mag"][native_index] + zp, sector)
                accepted_offsets.append(float(offset[i]))
            visits[ref] = dict(timingSkyAndQualityCandidates=len(indexes), unambiguousMatches=len(matched),
                               residualSecondsP50=float(np.median(accepted_offsets)) if matched else None,
                               residualSecondsRange=[min(accepted_offsets), max(accepted_offsets)] if matched else None)
        pairs = []
        for first, second in combinations(use, 2):
            common = sorted(use[first].keys() & use[second].keys())
            if not common:
                pairs.append(dict(first=first, second=second, common=0))
                continue
            before, after = (np.array([use[epoch][star] for star in common]) for epoch in (first, second))
            same = before[:, 2] == after[:, 2]
            before, after = before[same], after[same]
            if not len(before):
                pairs.append(dict(first=first, second=second, common=len(common), commonSameSector=0))
                continue
            change = after[:, :2] - before[:, :2]
            pairs.append(dict(first=first, second=second, common=len(common), commonSameSector=len(before),
                              sectors=sorted(set(before[:, 2].astype(int).tolist())),
                              zubercal=robust(change[:, 0], np), archive=robust(change[:, 1], np),
                              differential=robust(change[:, 0] - change[:, 1], np)))
        results[field] = dict(tile=tile, visits=visits, unavailableArchiveCatalogues=removed, pairs=pairs)
    report = dict(schema="BKL046_ZTF_ZUBERCAL_PAIRED_PHOTOMETRY_V1", fields=results,
                  acquisition=ACQ_SHA, retryAcquisition=retry_sha, roster=ROSTER_SHA,
                  independentRawPhotonMeasurements=False, nativeExecutions=0, scientificClosures=0)
    raw = (json.dumps(report, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()
    if output.exists():
        if output.read_bytes() != raw:
            raise ValueError("Replay differs")
    else:
        with output.open("xb") as writer:
            writer.write(raw)
    print(sha256(raw).hexdigest())


if __name__ == "__main__":
    main(*(Path(value) for value in sys.argv[1:]))
