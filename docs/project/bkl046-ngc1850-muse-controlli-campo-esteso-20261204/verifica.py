"""Replay the frozen selector on larger SODA cutouts, keeping its registration."""
from pathlib import Path
from hashlib import sha256
import json
import sys

archive, work, runtime, support = map(Path, sys.argv[1:])
prior = archive / "BKL046-NGC1850-MUSE-controlli-visite-estese-20261203"
prior_source = prior / "seleziona.py"
raw = prior_source.read_bytes()
if sha256(raw).hexdigest() != "1a17a9af4e9ae84c5f5b0da442905d3e10da1b413c959eb07d8eb92da12a6cbc":
    raise ValueError("Frozen replay differs")
source = raw.decode("utf-8-sig")
entry = 'result = namespace["main"](archive, runtime, protocol)'
if source.count(entry) != 1:
    raise ValueError("Prior selector boundary differs")
prefix, suffix = source.split(entry)
scope = {"__file__": str(prior_source), "__name__": "frozen_replay", "sys": sys}
sys.argv = [str(prior_source), *map(str, (archive, prior, runtime, support))]
exec(compile(prefix, str(prior_source), "exec"), scope)
np, fits, WCS = (scope[name] for name in ("np", "fits", "WCS"))
checked = scope["checked"]
old_report = json.loads(checked(prior / "riscontro.json",
    "e30ef02fd76b2eab3121012fea264ff15f5dc9081fee7b9c9e016726f8d1816e"))
plan = json.loads((work / "protocollo.json").read_bytes())
if [v["product"] for v in scope["visits"]] != [v["product"] for v in plan["visits"]]:
    raise ValueError("Unexpected visit order")

def compare(old_cube, new_cube):
    old_wcs, new_wcs = (WCS(c.header, naxis=2) for c in (old_cube, new_cube))
    _, h, w = old_cube.data.shape
    samples = np.array([(0, 0), (w-1, 0), (0, h-1), (w-1, h-1), (w/2, h/2)])
    delta = new_wcs.all_world2pix(old_wcs.all_pix2world(samples, 0), 0) - samples
    dx, dy = np.rint(delta[0]).astype(int)
    residual = float(np.max(np.abs(delta - [dx, dy])))
    if residual > 1e-5:
        raise ValueError("Celestial WCS does not preserve the pixel grid")
    wave = [WCS(c.header).spectral.all_pix2world(np.arange(c.data.shape[0]), 0)[0]
            for c in (old_cube, new_cube)]
    if not np.array_equal(*wave):
        raise ValueError("Spectral samples differ")
    _, nh, nw = new_cube.data.shape
    xlo, xhi = max(0, -dx), min(w, nw-dx)
    ylo, yhi = max(0, -dy), min(h, nh-dy)
    if xhi <= xlo or yhi <= ylo:
        raise ValueError("No matching image region")
    a = old_cube.data[:, ylo:yhi, xlo:xhi]
    b = new_cube.data[:, ylo+dy:yhi+dy, xlo+dx:xhi+dx]
    finite = np.isfinite(a) & np.isfinite(b)
    if not np.array_equal(a[finite], b[finite]) or np.count_nonzero(finite) < 1000:
        raise ValueError("Common finite pixels differ or lack support")
    return dict(oldShape=list(old_cube.data.shape), newShape=list(new_cube.data.shape),
                gridTranslation=[int(dx), int(dy)], maximumWcsResidualPixels=residual,
                commonFiniteVoxels=int(finite.sum()))

overlaps = []
for i, (visit, old_field, filed) in enumerate(zip(scope["visits"], scope["fields"], plan["visits"], strict=True)):
    new_field = work / f"campo-{i}.fits"
    checked(old_field, visit["fieldPin"])
    checked(new_field, filed["newSha256"])
    with fits.open(old_field, memmap=False) as old_image, fits.open(new_field, memmap=False) as new_image:
        geometry = compare(old_image["DATA"], new_image["DATA"])
    overlaps.append({"product":visit["product"], "oldSha256":visit["fieldPin"],
                     "newSha256":filed["newSha256"], **geometry})
    visit["fieldPin"] = filed["newSha256"]
    field_key = f"BKL046-SPCC-NGC1850-MUSE-epoche-v686/campo-{i+1}.fits"
    scope["virtual_fields"][field_key] = new_field

result = scope["namespace"]["main"](archive, runtime, scope["protocol"])
for name in ("catalogueEntries","prescreenCount","isolatedNotFitCount","strictCandidateCount"):
    if result[name] != old_report[name]:
        raise ValueError(f"Frozen candidate screen differs: {name}")
result["overlapChecks"] = overlaps
result["oldSelection"] = {name:old_report[name] for name in
    ("strictEligibleCommonCount", "widerEligibleCommonCount", "partialSupportByVisitCount")}
result["newPartialSupportByVisitCount"] = dict(sorted(__import__("collections").Counter(
    sum(visit.get("passes",False) for visit in row["visits"].values())
    for row in result["rows"] if row["visits"]).items()))
result["cutoutProtocolSha256"] = sha256((work / "protocollo.json").read_bytes()).hexdigest()
print(json.dumps(result, indent=2, allow_nan=False))
