"""Project both Gaia sources into the published WiFeS pointing chart."""
from hashlib import sha256
import json
from pathlib import Path
import sys

root, out = map(Path, sys.argv[1:])
prior = root / "BKL046-NGC1850-WiFeS-posizione-617-corretta-20261204"
runner = prior / "georeferenzia.py"
catalog = root / "BKL046-SPCC-WFC3-conteggi-v667" / "ngc1850-gaia-asu.tsv"
ids = ("4661271076597871488", "4661271072268077952")

def pinned(path, digest):
    data = path.read_bytes()
    if sha256(data).hexdigest() != digest:
        raise ValueError(f"Pin differs: {path.name}")
    return data

source = pinned(runner, "53ae98cb43b3fe9fa7d254612c93a3e8aab014fa5642d427e4719741f96adbbc").decode("utf-8-sig")
previous = json.loads(pinned(prior / "riscontro-identita-e-geometria.json",
    "9dd92071958911af9ed8515b7e02c82743ae93c3f0010394238a79305299a64c"))
gaia = pinned(catalog, "83d15dbde6f4db54b5a32072503022eac270dd9856606e9d0ac4b4e2ea6cc3a8")
entries = {}
for line in gaia.decode().splitlines():
    cols = line.split("\t")
    key = cols[0].strip()
    if key in ids:
        if key in entries:
            raise ValueError("Duplicate Gaia source")
        entries[key] = list(map(float, cols[1:6]))
if set(entries) != set(ids):
    raise ValueError("Both source IDs are required")

old = '''        fits_.append({"samples":int(subset.sum()),"fitCorrelation":float(-fit.fun),
                      "disjointCorrelation":c,"pdfTargetPixel":point.tolist(),
                      "signedDistanceFromApproximateEdgesPdfPixels":distances})'''
new = old + '''
        fitted_transforms.append(dict(matrix=matrix.tolist(), offset=params[4:].tolist(), referenceShape=d.shape))
'''
end = '    with Path(sys.argv[1]).open('
if source.count(old) != 1 or source.count(end) != 1:
    raise ValueError("Prior geometry instrumentation boundary differs")
code = source.replace(old,new).partition(end)[0] + "    return report\n"
context = {"__file__":str(runner),"__name__":"wifes_pair","fitted_transforms":[]}
exec(compile(code,str(runner),"exec"),context)
old_result = context["main"]()
if json.loads(json.dumps(old_result)) != previous:
    for key in sorted(set(old_result) | set(previous)):
        if old_result.get(key) != previous.get(key):
            print(key, old_result.get(key), previous.get(key), file=sys.stderr)
    raise ValueError("Previous chart registration did not replay exactly")
np, fits, WCS, SkyCoord = (context[k] for k in ("np","fits","WCS","SkyCoord"))
data = prior / "dss2-red.fits"
with fits.open(data, memmap=False) as h:
    wcs = WCS(h[0].header).celestial
coords, projects = {}, {}
epoch = 2018.70
for sid,(ra, dec, pmra, pmdec, g) in entries.items():
    epoch_ra = ra + (epoch-2016)*pmra/(3_600_000*np.cos(np.deg2rad(dec)))
    epoch_dec = dec + (epoch-2016)*pmdec/3_600_000
    coords[sid] = dict(icrsGaia2016=[ra,dec],icrsPropagated=[epoch_ra,epoch_dec],g=g)
    x,y = wcs.world_to_pixel_values(epoch_ra, epoch_dec)
    fits_ = []
    for transform in context["fitted_transforms"]:
        corrected_wcs = np.array([x,transform["referenceShape"][0]-1-y])
        px,py = np.linalg.solve(transform["matrix"], corrected_wcs-transform["offset"])+[466.,604.]
        distances = {}
        for name,(left,top,right,bottom) in old_result["footprintRectangles"].items():
            dx,dy=max(left-px,px-right,0),max(top-py,py-bottom,0)
            edge = -(min(px-left,right-px,py-top,bottom-py)) if dx==dy==0 else np.hypot(dx,dy)
            distances[name]=round(float(edge*old_result["pixelScalePdfApproxArcsec"]),6)
        fits_.append(dict(pdfPixel=[float(px),float(py)], signedApproximateEdgeArcsec=distances))
    projects[sid] = fits_
a,b = [SkyCoord(*coords[s]["icrsPropagated"],unit="deg") for s in ids]
report = dict(schema="BKL046_NGC1850_WIFES_PAIR_PUBLISHED_FOOTPRINT_V1", epochJulianYear=epoch,
              coords=coords, projections=projects, separationArcsec=float(a.separation(b).arcsec),
              previousFitReproduced=True, threeFits=True, actualCubeVerified=False,
              independentSourceSpectraVerified=False, scientificClosures=0)
with out.open("x",encoding="utf-8",newline="\n") as handle:
    print(json.dumps(report,indent=2,sort_keys=True,allow_nan=False),file=handle)


