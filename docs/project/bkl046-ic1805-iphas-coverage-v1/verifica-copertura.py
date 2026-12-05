from hashlib import file_digest, sha256
import json
from pathlib import Path
import sys
from zipfile import ZipFile

sys.path.insert(0, sys.argv.pop(1))

import numpy as np
from astropy.io import fits
from astropy.wcs import WCS


def image_hdu(hdus):
    image, = (hdu for hdu in hdus if hdu.header.get("NAXIS") == 2 and hdu.is_image)
    return image


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def checked_json(path, expected):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != expected:
        raise ValueError(f"Input changed: {path}")
    return json.loads(raw)


def freeze(path, result):
    data = (json.dumps(result, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()
    if path.exists():
        if path.read_bytes() != data:
            raise ValueError(f"Replay differs: {path}")
    else:
        with path.open("xb") as stream:
            stream.write(data)


def main():
    base, geometry_file, gaia_file, capture = map(Path, sys.argv[1:])
    geometry_hash = "c927342ac9b9a1755034adb45cd060a4345861bd3683ed6d1ab14f2fd9bfe61a"
    gaia_hash = "e205be51911ba9d4ea5a8132c0ec2dc2133f5049049e02da0f0531be75912071"
    geometry = checked_json(geometry_file, geometry_hash)
    gaia = checked_json(gaia_file, gaia_hash)
    if not gaia["associationPassed"] or digest(capture) != geometry["captureZip"]:
        raise ValueError("IC 1805 certificate or capture changed")
    with ZipFile(capture) as archive, archive.open(gaia["field"]["fitsMember"]) as stream:
        header = fits.Header.fromfile(stream)
    header_hash = sha256(header.tostring().encode("ascii")).hexdigest()
    if header_hash != gaia["inputs"]["header"]:
        raise ValueError("FITS astrometric header changed")

    grid = np.array([(x, y) for y in range(12) for x in range(16)])
    cell = geometry["cell"]
    if geometry["shape"] != [16 * cell, 12 * cell]:
        raise ValueError("Grid dimensions changed")
    binned = grid * cell + (cell - 1) / 2 + geometry["origin"]
    shape = np.array(gaia["field"]["shape"])
    affine = np.array(gaia["associations"]["affine"])
    signs = np.array(gaia["associations"]["reflection"])
    if abs(np.linalg.det(affine[1:])) < 1:
        raise ValueError("Degenerate astrometric transform")
    image_wcs = WCS(header, naxis=2)

    def sky_for(points):
        projected = ((points - affine[0]) @ np.linalg.inv(affine[1:])) * 1024 + shape / 4
        mirror_center = (shape / 2 - 1) / 2
        projected = (projected - mirror_center) * signs + mirror_center
        native = 2 * projected + 0.5
        return image_wcs.pixel_to_world(*native.T).galactic

    fractions = np.linspace(-0.5, 0.5, 9)
    offsets = np.array([(x, y) for y in fractions for x in fractions])
    sample_sky = sky_for((binned[:, None, :] + offsets * cell).reshape(-1, 2))
    protocol = dict(schema="BKL046_IC1805_IPHAS_HIPS_COVERAGE_V1",
                    axes=["DIFFUSE_BACKGROUND/1", "DIFFUSE_BACKGROUND/3"],
                    geometrySha256=geometry_hash, gaiaSha256=gaia_hash, sourceHeaderSha256=header_hash,
                    sampling="9 by 9 per cell, from edge to edge. Nearest CDS TAN pixel, identical WCS positions across bands.",
                    presence="Finite and nonzero in every required band. Zero is treated as ambiguous, even where another band is valid.",
                    requiredBands=["halpha", "r"], optionalContinuumBand="i",
                    minimumCoverageFraction=0.9, minimumCellsPerPartition=12,
                    scope="Reprojected image availability. No flux scale transfer, continuum subtraction, confidence-map check, or diffuse-signal assessment.")
    freeze(base / "protocollo.json", protocol)
    inputs = json.loads((base / "acquisizione-cds.json").read_bytes())
    if set(inputs) != {"halpha", "r", "i"}:
        raise ValueError("Unexpected acquisition set")
    sample_types = {}
    previous = None
    for band, receipt in sorted(inputs.items()):
        path = base / receipt["filename"]
        if digest(path) != receipt["hash"]:
            raise ValueError(f"Cutout changed: {band}")
        with fits.open(path, memmap=False) as hdus:
            image = image_hdu(hdus)
            pos = np.column_stack(WCS(image.header).celestial.world_to_pixel(sample_sky))
            if not np.isfinite(pos).all():
                raise ValueError(f"Invalid sample projections: {band}")
            if previous is not None and not np.allclose(pos, previous, atol=1e-5, rtol=0):
                raise ValueError(f"FITS WCS grids differ: {band}")
            previous = pos
            p = np.floor(pos + 0.5).astype(int)
            if (p < 0).any() or (p >= np.array(image.data.shape[::-1])).any():
                raise ValueError(f"Cell outside cutout: {band}")
            values = image.data[p[:, 1], p[:, 0]].reshape(len(grid), len(offsets))
            sample_types[band] = np.where(~np.isfinite(values), -1, np.where(values == 0, 0, 1))

    x, y = grid.T
    parity = (x + y) % 2
    held_out = {"parity0": parity == 1, "parity1": parity == 0, "left": x < 2,
                "right": x >= 14, "top": y < 2, "bottom": y >= 10}
    populations = {}
    groups = {"Halpha+r": ("halpha", "r"), "Halpha+r+i": ("halpha", "r", "i")}
    cell_counts = {}
    for label, bands in groups.items():
        present = np.logical_and.reduce([sample_types[band] == 1 for band in bands])
        cell_counts[label] = present.sum(axis=1).tolist()
        support = present.mean(axis=1)
        eligible = support >= protocol["minimumCoverageFraction"]
        folds = {name: dict(training=int((~held & eligible).sum()), validation=int((held & eligible).sum()))
                 for name, held in held_out.items()}
        populations[label] = dict(sampledCentersPresent=int(present[:, len(offsets) // 2].sum()),
                                  cellsAtLeast90Percent=int(eligible.sum()),
                                  cellsFullyCovered=int((support == 1).sum()),
                                  minimumCellCoverage=float(support.min()), folds=folds,
                                  passesGeometryMinimum=all(min(row.values()) >= protocol["minimumCellsPerPartition"]
                                                            for row in folds.values()))
    summary = {band: dict(nonfinite=int((values < 0).sum()), zero=int((values == 0).sum()))
               for band, values in sample_types.items()}
    result = dict(schema=protocol["schema"], cells=len(grid), sitesPerCell=len(offsets),
                  inputs=inputs, sampleValues=summary, groups=populations,
                  nativeExecutions=0, scienceClosures=0)
    freeze(base / "riscontro.json", result)
    freeze(base / "celle.json", dict(grid=grid.tolist(), validSamples=cell_counts,
                                   samplesPerCell=len(offsets)))
    print(json.dumps(result))


if __name__ == "__main__":
    main()

