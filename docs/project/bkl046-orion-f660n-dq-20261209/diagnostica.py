"""Attribute common-support losses without reading flagged flux into results."""
from hashlib import file_digest
import json
from pathlib import Path
import runpy
import sys

from astropy.io import fits
from astropy.wcs import WCS
import numpy as np
from scipy.ndimage import map_coordinates


ROOT = Path(__file__).resolve().parent
PRIOR = ROOT.parent / "BKL046-Orion-F660N-Controllo-CCD-20261209"
BITS = tuple(1 << bit for bit in range(16))
PINS = {
    ROOT / "PROTOCOLLO.md": "c56782c43b23418d4d5b52c4704f39494b0afa60a2de49884e559c43ebab7e61",
    PRIOR / "verifica.py": "4636c0c30f290149439a8d624d7c1d7cd020638fa2bf25092a79b657870c2dd0",
    PRIOR / "riscontro.json": "043261b0146072498634dd051a89f84f2f4b7ae9d92cdaa2d25047ba2307ec4e",
}


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def sample_masks(hdus, extension, coords, project):
    sci, err, dq = (hdus[key, extension] for key in ("SCI", "ERR", "DQ"))
    x, y = project(WCS(sci.header, hdus).celestial, coords)
    if not (np.isfinite(x).all() and np.isfinite(y).all()):
        raise ValueError("Nonfinite projection")
    x0, y0 = int(x.min()), int(y.min())
    section = np.s_[y0:int(y.max())+2, x0:int(x.max())+2]
    signal = np.asarray(sci.section[section], dtype=float)
    error = np.asarray(err.section[section], dtype=float)*err.header.get("BSCALE", 1) + err.header.get("BZERO", 0)
    flags = np.asarray(dq.section[section], dtype=np.int64)*dq.header.get("BSCALE", 1) + dq.header.get("BZERO", 0)
    if flags.dtype.kind not in "iu" or np.any((flags < 0) | (flags >= 1 << 16)):
        raise ValueError("Unexpected DQ encoding")
    usable = np.isfinite(signal) & np.isfinite(error) & (error > 0)
    xy = [y-y0, x-x0]

    def projects(mask):
        return map_coordinates(mask.astype(float), xy, order=1, mode="constant", cval=0) >= 1-1e-8

    strict = projects(usable & (flags == 0))
    present = np.array([~projects((flags & bit) == 0) for bit in BITS])
    allowances = np.array([projects(usable & ((flags & (65535 ^ bit)) == 0)) for bit in BITS])
    return strict, present, allowances


def coverage(mask):
    fractions = mask.mean(axis=1)
    return {"retained80Percent": int((fractions >= 0.8).sum()), "maxCoverage": float(fractions.max())}


def main(output, folder):
    for path, expected in PINS.items():
        if digest(path) != expected:
            raise ValueError(f"Pin differs: {path.name}")
    prior = json.loads((PRIOR / "riscontro.json").read_bytes())
    manifest = PRIOR / "acquisizione.json"
    if digest(manifest) != prior["acquisitionSha256"]:
        raise ValueError("Acquisition manifest differs")
    records = json.loads(manifest.read_bytes())
    tools = runpy.run_path(str(PRIOR / "verifica.py"))
    grid, coords = tools["setup_sky"]()
    geometry = [tools["geometry"](record, coords, folder) for record in records]
    offsets = {tuple(row) for row in prior["geometryOffsetsEastNorthArcsec"]}
    selected = np.array([tuple(row) in offsets for row in grid])
    chips = np.asarray(prior["physicalChip"])
    if selected.sum() != len(chips) or any(np.any(row[0][selected] != chips) for row in geometry):
        raise ValueError("Aperture geometry differs")
    coords = coords[selected]
    shape = (len(records), *coords.shape)
    strict = np.empty(shape, dtype=bool)
    present = np.empty((len(BITS), *shape), dtype=bool)
    allowances = np.empty_like(present)
    for index, (record, (_, _, refs)) in enumerate(zip(records, geometry, strict=True)):
        with fits.open(folder / record["file"], memmap=True, do_not_scale_image_data=True) as hdus:
            for chip in np.unique(chips):
                group = np.flatnonzero(chips == chip)
                clean, flags, candidate = sample_masks(hdus, refs[chip], coords[group], tools["project"])
                strict[index, group] = clean
                present[:, index, group] = flags
                allowances[:, index, group] = candidate
    common = strict.all(axis=0)
    if (common.mean(axis=1).tolist() != prior["evaluatedModes"][0]["commonCoverageForGeometry"]
            or [coverage(layer)["retained80Percent"] for layer in strict]
            != prior["evaluatedModes"][0]["retainedByExposureBeforeIntersection"]):
        raise ValueError("Reconstructed strict mask differs")
    groups = {(band, visit): [index for index, record in enumerate(records)
                            if (record["filter"], record["visit"]) == (band, visit)]
              for band in tools["BANDS"] for visit in tools["VISITS"]}
    if any(len(indices) != 2 for indices in groups.values()):
        raise ValueError("Unexpected exposure group")
    alternate = np.array([strict[indices].any(axis=0) for indices in groups.values()])
    results = {
        "strict": coverage(common),
        "geometryQualifiedApertures": len(chips),
        "samplesPerAperture": coords.shape[1],
        "flags": {str(bit): {"samplesFlaggedAnyExposure": int(flags.any(axis=0).sum()),
                             "countsByExposure": flags.sum(axis=(1, 2)).tolist(),
                             "ifOnlyThisBitWereIgnored": coverage(candidate.all(axis=0))}
                  for bit, flags, candidate in zip(BITS, present, allowances, strict=True) if flags.any()},
        "alternateExposureCleanCoverage": coverage(alternate.all(axis=0)),
        "alternateBothVisitsInBand": {band: coverage(alternate[2*index:2*index+2].all(axis=0))
                                      for index, band in enumerate(tools["BANDS"])},
        "exposureOrder": [row["file"] for row in records],
        "sourceReportSha256": PINS[PRIOR / "riscontro.json"],
        "protocolSha256": PINS[ROOT / "PROTOCOLLO.md"],
        "photometricResultsProduced": False,
        "scientificClosure": False,
        "nativeExecutions": 0,
    }
    with output.open("x", encoding="utf-8", newline="\n") as stream:
        stream.write(json.dumps(results, indent=2, sort_keys=True, allow_nan=False) + "\n")


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
