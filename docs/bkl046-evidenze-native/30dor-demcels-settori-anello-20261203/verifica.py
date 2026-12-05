"""Paired sector deletion and planar background sensitivity on the frozen grid."""
from hashlib import sha256
import json
from pathlib import Path
import sys

archive, output = map(Path, sys.argv[-3::2])
linear_dir = archive.parent / "BKL046-30Dor-DeMCELS-fondo-lineare-20261203"
source = linear_dir / "verifica.py"
raw = source.read_bytes()
prior = (linear_dir / "riscontro.json").read_bytes()
assert sha256(raw).hexdigest() == "47348f2886cb51819dca5c03071670558101608291ba034cf932dfc0d97bcd52"
assert sha256(prior).hexdigest() == "464be3ba6597e95eea19e922548ced963e9e570caf6d73a51406f4a203cf73f5"
head, anchor, _ = raw.decode().partition('with output.open("x", encoding="utf-8", newline="\\n") as stream:')
assert anchor
s = {"__file__": str(source)}
exec(compile(head, str(source), "exec"), s)
assert s["rows"] == json.loads(prior)["rows"]
np, radius, annulus, star_clear, hst, final, products = (
    s[key] for key in ("np", "radius", "annulus", "star_clear", "hst", "final", "products")
)
grid = s["scope"]["namespace"]
x, y = (grid[key].ravel()[grid["within"]] for key in ("xx", "yy"))
assert np.array_equal(np.hypot(x, y), radius)
design = np.column_stack((np.ones_like(x), x, y))
quadrants = {"x+y+": (x >= 0) & (y >= 0), "x-y+": (x < 0) & (y >= 0),
             "x-y-": (x < 0) & (y < 0), "x+y-": (x >= 0) & (y < 0)}
assert np.all(sum(mask.astype(int) for mask in quadrants.values()) == 1)
rows = []

def measured(data, ap, ring):
    vals = np.asarray(data, dtype=np.float64)
    coeff, _, rank, singular = np.linalg.lstsq(design[ring], vals[ring], rcond=None)
    assert rank == 3
    return dict(mean=float(np.mean(vals[ap])-np.mean(vals[ring])),
                plane=float(np.mean(vals[ap] - design[ap] @ coeff)),
                ringPlaneResidualRms=float(np.sqrt(np.mean((vals[ring] - design[ring] @ coeff)**2))),
                condition=float(singular[0] / singular[-1]))

for i, patch in enumerate(s["patches"]):
    common = star_clear[i].copy()
    for data in [*hst.values(), *final.values(), *products.values()]:
        common &= np.isfinite(data[i])
    for old in s["rows"]:
        if old["musePixel"] != patch["musePixel"]:
            continue
        row = {key: old[key] for key in ("musePixel", "radiusArcsec", "state", "support")}
        rows.append(row)
        if old["state"] != "EVALUATED":
            continue
        ap = (radius <= old["radiusArcsec"]) & common
        ring = annulus & common
        row["fits"] = {}
        for omitted, mask in {"none": np.zeros_like(annulus), **quadrants}.items():
            subset = ring & ~mask
            possible = annulus & ~mask
            fraction = float(subset.sum() / possible.sum())
            result = dict(ringSamples=int(subset.sum()), ringFraction=fraction)
            row["fits"][omitted] = result
            if fraction < grid["p"]["minimumCommonFraction"]:
                result["state"] = "INSUFFICIENT_COMMON_SUPPORT"
                continue
            result["state"] = "EVALUATED"
            result["hst"] = {key: measured(data[i], ap, subset) for key, data in hst.items()}
            result["tiles"] = {
                tile: dict(narrow=measured(products[tile, "N662"][i], ap, subset),
                           final=measured(data[i], ap, subset)) for tile, data in final.items()
            }
            if omitted == "none":
                for tile, pair in result["tiles"].items():
                    assert pair["narrow"]["mean"] == old["tiles"][tile]["narrow"]
                    assert pair["final"]["mean"] == old["tiles"][tile]["final"]
assert len(rows) == 12
with output.open("x", encoding="utf-8", newline="\n") as stream:
    json.dump(dict(schema="BKL046_30DOR_RING_SECTORS_V1", rows=rows,
                   priorExactlyReplayed=True, nativeExecutions=0,
                   quadrantOmissionsAreDependent=True, uncertaintyQualified=False),
              stream, sort_keys=True, indent=2, allow_nan=False)
    stream.write("\n")
