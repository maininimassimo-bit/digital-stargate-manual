"""Replay the frozen 30 Doradus apertures with an additive ring estimator."""
from hashlib import sha256
import json
from pathlib import Path
import sys

archive, output = map(Path, sys.argv[-3::2])
source = archive / "verifica.py"
prior_path = archive / "riscontro.json"
source_bytes = source.read_bytes()
prior_bytes = prior_path.read_bytes()
assert sha256(source_bytes).hexdigest() == "b66bef373f6ab1f3bcbdc8c4dfcc6f8b899e43100507d6881be5bfd77edb1bdb"
assert sha256(prior_bytes).hexdigest() == "102b551b5adc53de8694077b3414f8bc9d69b784ff7de4d0b9616dcad66c45fe"
head, anchor, _ = source_bytes.decode().partition('with output.open("x",encoding="utf-8",newline="\\n") as stream:')
assert anchor
scope = {"__file__": str(source)}
exec(compile(head, str(source), "exec"), scope)
prior = json.loads(prior_bytes)
assert json.loads(json.dumps(scope["rows"])) == prior["rows"]
np, radius, annulus, star_clear = (scope[k] for k in ("np", "radius", "annulus", "star_clear"))
hst, final, products = (scope[k] for k in ("hst_values", "decam_values", "tiles"))
patches = scope["namespace"]["patches"]
rows = []

def linear(data, ap, ring):
    return float(np.mean(data[ap]) - np.mean(data[ring]))

for i, patch in enumerate(patches):
    common = star_clear[i].copy()
    for data in [*hst.values(), *final.values(), *products.values()]:
        common &= np.isfinite(data[i])
    pair = [r for r in prior["rows"] if r["musePixel"] == patch["musePixel"]]
    for old in pair:
        whole = radius <= old["radiusArcsec"]
        ap, ring = whole & common, annulus & common
        assert [ap.sum()/whole.sum(), ring.sum()/annulus.sum()] == old["support"]
        row = dict(musePixel=old["musePixel"], radiusArcsec=old["radiusArcsec"],
                   support=old["support"], state=old["state"])
        rows.append(row)
        if old["state"] != "EVALUATED":
            continue
        row["hstLinearByExposure"] = {key: linear(data[i], ap, ring) for key, data in hst.items()}
        row["hstLinearMedian"] = float(np.median(list(row["hstLinearByExposure"].values())))
        row["hstPrior"] = old["hstMedian"]
        row["tiles"] = {}
        for tile, data in final.items():
            n = np.asarray(products[tile, "N662"][i], dtype=np.float64)
            f = np.asarray(data[i], dtype=np.float64)
            before, after = linear(n, ap, ring), linear(f, ap, ring)
            delta = linear(n - f, ap, ring)
            residual = before - after - delta
            scale = max(float(np.max(np.abs(n[ap | ring]))),
                        float(np.max(np.abs(f[ap | ring]))), 1.0)
            assert abs(residual) <= 64 * np.finfo(np.float64).eps * scale
            row["tiles"][tile] = dict(narrow=before, final=after, difference=delta,
                                      closureResidual=residual,
                                      signChanged=bool(np.sign(before) != np.sign(after)),
                                      priorNarrow=old["tiles"][tile]["narrowContrast"],
                                      priorFinal=old["tiles"][tile]["finalLineContrast"])
assert len(rows) == len(prior["rows"])
with output.open("x", encoding="utf-8", newline="\n") as stream:
    json.dump(dict(schema="BKL046_30DOR_DEMCELS_LINEAR_RING_V1", rows=rows,
                   priorExactlyReplayed=True, nativeExecutions=0,
                   absolutePhotometryQualified=False, noPsfHomogenization=True),
              stream, sort_keys=True, indent=2, allow_nan=False)
    stream.write("\n")
