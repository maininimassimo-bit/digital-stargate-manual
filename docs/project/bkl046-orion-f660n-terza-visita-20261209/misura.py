"""Verify original visit 04 on the same clean sky support as visits 02 and 06."""
from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path
import runpy
import sys

import numpy as np


ROOT = Path(__file__).resolve().parent
PRIOR = ROOT.parent / "BKL046-Orion-F660N-Fotometria-Combinata-20261209"
VISITS = ("02", "04", "06")
BANDS = ("F658N", "F660N")
PINS = {
    ROOT / "PROTOCOLLO.md": "c46cd677dbb34c1998b53d9a49a02b42958de7cc18b1378d2c3724e76b0f2a7a",
    PRIOR / "misura.py": "89c33c9d12cb5c39d28e78747d28e09b98cbd73b99c4ebd9356f4690649d6288",
    PRIOR / "riscontro.json": "11d471d1dd87dcff31f456213069af4969786eb23b351adededf84aff0a0e797",
}


def intervals(values):
    return {"count": int(values.size),
            "p05MedianP95": np.quantile(values, [0.05, 0.5, 0.95]).tolist() if values.size else None}


def compare(samples, coords, reducer):
    images = samples.reshape(len(BANDS)*len(VISITS), 2, *samples.shape[-2:])
    mixed = reducer(images, np.ones((len(images), 2, 1, 1))).reshape(len(BANDS), len(VISITS), *samples.shape[-2:])
    shared = np.isfinite(mixed).all(axis=(0, 1))
    fraction = shared.mean(axis=-1)
    keep = fraction >= 0.8
    means = np.where(shared[None, None, keep], mixed[:, :, keep], 0).sum(axis=-1) / shared[keep].sum(axis=-1)
    comparisons = {}
    for left, right in combinations(range(len(VISITS)), 2):
        good = (means[:, left] > 0) & (means[:, right] > 0)
        ratio = np.full((len(BANDS), int(keep.sum())), np.nan)
        np.divide(means[:, right], means[:, left], out=ratio, where=good)
        chromatic = good.all(axis=0)
        comparisons[f"{VISITS[right]}/{VISITS[left]}"] = {
            "byBand": {name: intervals(row[valid]) for name, row, valid in zip(BANDS, ratio, good, strict=True)},
            "differentialF660NOverF658N": intervals(ratio[1, chromatic]/ratio[0, chromatic]),
        }
    return {"retained80Percent": int(keep.sum()), "maxCoverage": float(fraction.max()),
            "commonCounts": shared[keep].sum(axis=-1).tolist(), "offsetsEastNorthArcsec": coords[keep].tolist(),
            "groupMeans": means.tolist(), "comparisons": comparisons}


def main(output, earlier_folder, added_folder):
    for path, digest in PINS.items():
        if sha256(path.read_bytes()).hexdigest() != digest:
            raise ValueError(f"Pin differs: {path}")
    linked = runpy.run_path(str(PRIOR / "misura.py"))
    for path, digest in linked["PINS"].items():
        if sha256(path.read_bytes()).hexdigest() != digest:
            raise ValueError(f"Earlier study source differs: {path}")
    previous = linked["PRIOR"]
    tools = runpy.run_path(str(previous / "verifica.py"))
    geom = json.loads((previous / "riscontro.json").read_bytes())
    report = json.loads((PRIOR / "riscontro.json").read_bytes())
    manifest = (previous / "acquisizione.json").read_bytes()
    if sha256(manifest).hexdigest() != geom["acquisitionSha256"]:
        raise ValueError("Earlier FLC roster differs")
    supplied = (ROOT / "acquisizione.json").read_bytes()
    prior_records = json.loads(manifest)
    added_records = json.loads(supplied)
    if len(added_records) != 4 or any(row["visit"] != "04" for row in added_records):
        raise ValueError("Visit 04 roster differs")
    records = prior_records + added_records
    order = np.array([[[i for i, row in enumerate(records)
                        if (row["filter"], row["visit"]) == (band, visit)] for visit in VISITS] for band in BANDS])
    if order.shape != (2, 3, 2):
        raise ValueError("Expected two images per band per visit")
    eligible = report["reportByExtraBlurArcsec"]["1"]["apertureIndices"]
    aperture_centers = np.array(geom["geometryOffsetsEastNorthArcsec"])[eligible]
    grid, coords = tools["setup_sky"]()
    positions = {tuple(center): i for i, center in enumerate(grid)}
    coords = coords[[positions[tuple(center)] for center in aperture_centers]]
    folders = [earlier_folder]*len(prior_records) + [added_folder]*len(added_records)
    projected = [tools["geometry"](row, coords, folder) for row, folder in zip(records, folders, strict=True)]
    chips = np.array([node[0] for node in projected])[order].transpose(1, 0, 2, 3).reshape(3, 4, -1)
    keep = ((chips != 0).all(axis=(0, 1)) & (chips == chips[:, :1]).all(axis=(0, 1)))
    if not keep.any() or not (chips[0, 0, keep] == chips[2, 0, keep]).all():
        raise ValueError("No compatible three-visit geometry")
    sample_data = np.array([tools["science_samples"](row, coords[keep], node[0][keep], node[2], folder)
                            for row, node, folder in zip(records, projected, folders, strict=True)])
    modes = {str(mode): compare(sample_data[:, mode][order], aperture_centers[keep], linked["combine"])
             for mode in (0, 1)}
    xs = np.array([node[1][keep, 0] for node in projected])[order].mean(axis=(0, 2))
    positions_by_visit = {visit: intervals(values) for visit, values in zip(VISITS, xs, strict=True)}
    shifts = {f"{VISITS[right]}/{VISITS[left]}": intervals(xs[right]-xs[left])
              for left, right in combinations(range(len(VISITS)), 2)}
    reported = {"preselectedApertures": len(eligible), "threeVisitGeometryApertures": int(keep.sum()),
                "chipOrders": sorted({tuple(map(int, row)) for row in chips[:, 0, keep].T}),
                "xPixelByVisit": positions_by_visit, "xPixelShift": shifts, "resultByBlurArcsec": modes,
                "acquisitionSha256": sha256(supplied).hexdigest(),
                "sourcePins": {str(path.parent.name + "/" + path.name): digest for path, digest in PINS.items()},
                "localPassbandCalibrated": False, "nativeExecutions": 0, "scientificClosure": False}
    with output.open("x", encoding="utf-8", newline="\n") as stream:
        stream.write(json.dumps(reported, indent=2, sort_keys=True, allow_nan=False) + "\n")


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
