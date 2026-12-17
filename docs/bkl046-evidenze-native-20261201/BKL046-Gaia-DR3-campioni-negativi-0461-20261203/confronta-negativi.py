from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from math import asin, cos, degrees, isfinite, radians, sin, sqrt
from pathlib import Path
from statistics import median
import sys
from urllib.parse import urlencode
from urllib.request import urlopen
from zipfile import ZipFile


RECEIPT_SHA256 = "2659d034914bfa1b67a9756a7ce815e6ed9ff91df53a8f9d8cb6dcf8aad9be19"
ENDPOINT = "https://vizier.cfa.harvard.edu/viz-bin/asu-tsv"
HC = 6.62607015e-34 * 299792458
PHOTON_SCALE = 1_000_000  # Empirical working factor fixed by the earlier two-source comparison.


def separation(ra, dec, other_ra, other_dec):
    ra1, de1, ra2, de2 = map(radians, (ra, dec, other_ra, other_dec))
    a = sin((de2 - de1)/2)**2 + cos(de1)*cos(de2)*sin((ra2 - ra1)/2)**2
    return degrees(2*asin(sqrt(a))) * 3600


def parse(payload):
    grid = {}
    identity = None
    for line in payload.decode("utf-8").splitlines():
        if line.startswith("#"):
            continue
        row = line.split()
        if len(row) != 6 or not row[0].isdigit():
            continue
        source, ra, dec, wavelength, flux, error = row
        current = (source, float(ra), float(dec))
        nm = int(wavelength)
        flux, error = float(flux), float(error)
        if identity is not None and current != identity:
            raise ValueError("Multiple catalogue sources within search region")
        if nm in grid or not isfinite(flux) or not isfinite(error) or error <= 0:
            raise ValueError("Incomplete or unexpected catalogue sample")
        identity = current
        grid[nm] = (flux, error)
    if sorted(grid) != list(range(336, 1021, 2)):
        raise ValueError(f"Expected 343 distinct wavelengths, got {len(grid)}")
    return identity, grid


def compare(row, output, mode):
    ordinal = row["sourceRowIndex"]
    path = output / f"xp-{ordinal:03}.tsv"
    ra, dec = row["positionMagnitudeFlags"][:2]
    args = {"-source":"I/355/xpsample", "-out":"Source,RA_ICRS,DE_ICRS,lambda,Flux,e_Flux",
            "-out.max":"344", "-c":f"{ra:.9f} {dec:+.9f}", "-c.rs":"0.4"}
    url = ENDPOINT + "?" + urlencode(args)
    if mode == "acquire" and not path.exists():
        with urlopen(url, timeout=16) as response:
            payload = response.read(100_001)
    else:
        payload = path.read_bytes()
    if len(payload) > 100_000:
        raise ValueError("Unexpected response size")
    (source, ref_ra, ref_dec), grid = parse(payload)
    offset = separation(ra, dec, ref_ra, ref_dec)
    if offset > 0.1:
        raise ValueError("Sample identity exceeds positional tolerance")
    negatives = sorted(row["negativeWavelengthsNm"])
    if negatives != sorted(336+2*i for i in row["negativeSampleIndices"]):
        raise ValueError("Historical negative wavelength index differs")
    catalogue = [nm for nm in sorted(grid) if grid[nm][0] < 0]
    kept = sorted(set(negatives).intersection(catalogue))
    missing = sorted(set(negatives).difference(catalogue))
    added = sorted(set(catalogue).difference(negatives))
    closest = min(grid, key=lambda nm: grid[nm][0]*nm)
    ref_min = grid[closest][0]*closest*1e-9/HC*PHOTON_SCALE
    point_significance = [abs(grid[nm][0]) / grid[nm][1] for nm in kept]
    if mode == "acquire" and not path.exists():
        with path.open("xb") as file:
            file.write(payload)
    return dict(nativeRow=ordinal, gaiaDr3SourceId=source, responseSha256=sha256(payload).hexdigest(),
                offsetArcsec=round(offset,8), nativeNegative=negatives, catalogueNegative=catalogue,
                bothNegative=kept, nativeOnlyNegative=missing, catalogueOnlyNegative=added,
                matchedAbsoluteFluxOverPointUncertainty=point_significance,
                minimumRatioNativeOverCataloguePhoton=(row["minimum"]/ref_min if ref_min<0 else None))


def main():
    archive, output = map(Path, sys.argv[1:3])
    mode = sys.argv[3]
    if mode not in {"acquire","replay"}:
        raise ValueError("Expected acquire or replay")
    with ZipFile(archive) as archive_file:
        raw = archive_file.read("originali/0461.json")
    if sha256(raw).hexdigest() != RECEIPT_SHA256:
        raise ValueError("Frozen historical receipt differs")
    native = json.loads(raw)
    def run(row):
        try:
            return compare(row, output, mode)
        except Exception as e:
            raise RuntimeError(f"Source row {row['sourceRowIndex']}: {e}") from e
    with ThreadPoolExecutor(max_workers=4 if mode=="acquire" else 1) as pool:
        rows = list(pool.map(run,native["negativeSources"]))
    if len({r["gaiaDr3SourceId"] for r in rows}) != native["negativeSourceCount"]:
        raise ValueError("Source identities collapsed")
    counts = Counter({field:sum(len(r[field]) for r in rows) for field in (
        "nativeNegative","catalogueNegative","bothNegative","nativeOnlyNegative","catalogueOnlyNegative")})
    if counts["nativeNegative"] != native["negativeSampleCount"]:
        raise ValueError("Native negative sample count differs")
    significance = [s for r in rows for s in r["matchedAbsoluteFluxOverPointUncertainty"]]
    ratios = [r["minimumRatioNativeOverCataloguePhoton"] for r in rows
              if r["minimumRatioNativeOverCataloguePhoton"] is not None]
    print(json.dumps(dict(schema="BKL046_GAIADR3_NEGATIVE_NATIVE_XP_CASE_SERIES_V1", sourceSha256=RECEIPT_SHA256,
                          universeNativeSources=native["sourceCount"], selectedNativeNegativeSources=len(rows),
                          table="VizieR I/355/xpsample", coneRadiusArcsec=.4, counts=dict(counts),
                          exactNegativeWavelengthSets=sum(r["nativeNegative"]==r["catalogueNegative"] for r in rows),
                          pointwiseMatchedNegativesBelowOneSigma=sum(x<1 for x in significance),
                          pointwiseMatchedNegativesMedianSigma=median(significance) if significance else None,
                          medianMinimumRatio=median(ratios) if ratios else None,
                          matches=rows, scientificClosures=0), indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
