"""Replay common-support measurements and test geometry under width-based kernels."""
from contextlib import redirect_stdout
from hashlib import sha256
from io import StringIO
from itertools import product
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

root = Path(__file__).parent
runtime, scipy, archive, output = map(Path, sys.argv[1:])
pins = {
    "protocol": "fcf0d04f5392944ad6afa85fb4efc2918e6f3cc340856bb1802c9231050fbe74",
    "loader": "e9037d1dd953711bd0b11db7938c48c0d7d7715db62d0fbf3a58d786994f1982",
    "baseline": "1761c5b9ea40bc9f73bb40305060e684bb674f9c404cf9746425b0c0b30026cc",
    "measurer": "c1b4613f59326d85d09e8e26d272cb4eea7814573b17a0db4cecd6605ef2593d",
    "discovery": "c5419d69f1aabe4417484538b33470a2d75dcb410f6b9a10addcf77512ad2b8c",
    "measuredCores": "245f7231f9cc66ae215161946178a7abe8d4cdec6280dd1c8ed9e49fe5cf9055",
}


def pinned(path, key):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != pins[key]:
        raise ValueError(f"{key} digest differs")
    return raw


protocol = json.loads(pinned(root / "protocollo.json", "protocol"))
bank = archive / "BKL046-30Dor-tre-strumenti-supporto-20261203"
loader = bank / "confronta.py"
baseline = pinned(bank / "confronto.json", "baseline")
source = pinned(loader, "loader").decode("utf-8-sig")
cores = json.loads(pinned(archive / "BKL046-30Dor-PSF-stelle-comuni-20261203/riscontro.json", "measuredCores"))
if cores["finalContinuumSubtractedPsfMeasured"] or not cores["onlyGaussianCore"]:
    raise ValueError("Measured reference scope differs")
by_image = {}
for star in cores["candidates"]:
    for image, row in star["images"].items():
        if row["state"] == "MEASURED":
            by_image.setdefault(image,[]).append(row["fwhmArcsec"])

sys.path[:0] = [str(runtime), str(scipy)]
import ast
from collections import Counter
from hashlib import file_digest
import numpy as np
from astropy.coordinates import SkyCoord
from astropy.io import fits
from astropy.wcs import WCS
from astropy.wcs.utils import proj_plane_pixel_scales
from scipy.optimize import least_squares

measurer = archive / "BKL046-30Dor-PSF-stelle-comuni-20261203/verifica.py"
measure_source = pinned(measurer, "measurer")
nodes = [node for node in ast.parse(measure_source).body
         if isinstance(node, ast.FunctionDef) and node.name=="fit_core"]
if len(nodes) != 1:
    raise ValueError("Frozen core operator not found")
fit_context = {"np":np, "least_squares":least_squares}
exec(compile(ast.Module(body=nodes,type_ignores=[]),str(measurer),"exec"),fit_context)
fit_core = fit_context["fit_core"]
folder = archive / "BKL046-F656N-verifica-visite-30Dor-v702"
discovery = json.loads(pinned(folder/"ingressi.json","discovery"))
coords = SkyCoord(ra=[row["ra"] for row in cores["candidates"]],dec=[row["dec"] for row in cores["candidates"]],unit="deg")
discovery_states = {}
for item in discovery:
    key = item["root"]
    path = archive / item["file"]
    with path.open("rb") as stream:
        if path.stat().st_size != item["bytes"] or file_digest(stream,"sha256").hexdigest() != item["sha256"]:
            raise ValueError("Changed discovery FITS")
    with fits.open(path,memmap=False) as image:
        if image[0].header["FILTER"]!="F656N" or image[0].header["PROPOSID"]!=11360:
            raise ValueError("Discovery provenance differs")
        sci = next(h for h in image if h.name=="SCI" and h.header["CCDCHIP"]==2)
        dq = image["DQ",sci.ver].data
        wcs = WCS(sci.header,image).celestial
        scale = proj_plane_pixel_scales(wcs)*3600
        if max(scale)/min(scale)>=1.12:
            raise ValueError("Discovery pixel scales differ")
        scale = float(np.sqrt(np.prod(scale)))
        xx,yy = wcs.world_to_pixel(coords)
        states = [fit_core(sci.data,dq,x,y,scale,True) if np.isfinite(x+y) else {"state":"OUTSIDE"}
                  for x,y in zip(xx,yy,strict=True)]
    by_image[key] = [row["fwhmArcsec"] for row in states if row["state"]=="MEASURED"]
    discovery_states[key] = dict(Counter(row["state"] for row in states))
    print(key, len(by_image[key]), "accepted", flush=True)
if len(discovery_states)!=4 or not all(by_image[key] for key in discovery_states):
    raise ValueError("Missing discovery core width")

rows = []
kernels = {}


def measure_support(np, smooth, maps, clear, rad, patch, pc, tiles, first, second, plan):
    observed_first = sorted(set(first)&by_image.keys())
    observed_second = sorted(set(second)&by_image.keys())
    if not observed_first or not observed_second or not set(tiles)<=by_image.keys():
        raise ValueError("No measured WFC3 pairs or N662 core widths")
    native_names = (*tiles, *observed_first, *observed_second)
    names = (*native_names, *pc)
    for label, percentile in (("unsmoothed",None), ("observedMedian",.5), ("observedP90",.9)):
        widths = {name:float(np.quantile(by_image[name],percentile)) for name in native_names} if percentile else {}
        target = max(widths.values(),default=0.)
        extra = {name:float(np.sqrt(max(0.,target**2-widths.get(name,0.)**2))) for name in names}
        scenario = dict(targetArcsec=target, inputCoreWidthsArcsec=widths, differentialKernelFwhmArcsec=extra)
        if label in kernels and kernels[label]!=scenario:
            raise ValueError("Kernels vary between frozen fields")
        kernels[label] = scenario
        blurred = {name:smooth(maps[name],clear&np.isfinite(maps[name]),extra[name]) for name in names}
        ring = (rad>=plan["skyAnnulusArcsec"][0]) & (rad<=plan["skyAnnulusArcsec"][1])
        for a,b in product(observed_first,observed_second):
            for subset, group in (("WFC3DeMCELS",(a,b,*tiles)),("WFPC2WFC3DeMCELS",(*pc,a,b,*tiles))):
                common = np.logical_and.reduce([np.isfinite(blurred[name]) for name in group])
                original = np.logical_and.reduce([np.isfinite(maps[name]) for name in group])
                if (common & ~original).any():
                    raise ValueError("Filter produced support outside original footprint")
                for radius in plan["radiiArcsec"]:
                    aperture = rad<=radius
                    sa,sb = aperture&common,ring&common
                    fractions = [float(sa.sum()/aperture.sum()),float(sb.sum()/ring.sum())]
                    row = dict(center=patch["musePixel"],radius=radius,scenario=label,subset=subset,
                               wfc3=[a,b],supportFractions=fractions,
                               passes=min(fractions)>=plan["minimumCommonFraction"])
                    if row["passes"]:
                        def contrast(images):
                            return {name:float(images[name][sa].mean()-np.median(images[name][sb])) for name in group}
                        row.update(filteredContrast=contrast(blurred),unfilteredSameSampleContrast=contrast(maps))
                    rows.append(row)


needle = "        for width in resolution[\"widths\"]:"
if source.count(needle) != 1:
    raise ValueError("Unexpected kernel hook boundary")
injection = ('        measure_support(np,smooth,maps,clear[i],rad,patch,pc_names,tiles,'
             'frozen["first"],frozen["second"],p)\n')
context = {"__file__":str(loader),"measure_support":measure_support}
exec(compile(source.replace(needle,injection+needle),str(loader),"exec"),context)
saved = sys.argv
with TemporaryDirectory(dir=root,prefix="paired-replay-") as work, redirect_stdout(StringIO()):
    try:
        sys.argv = [str(loader),work,str(runtime),str(scipy),str(archive)]
        context["main"]()
    finally:
        sys.argv = saved
    if (Path(work)/"confronto.json").read_bytes() != baseline:
        raise ValueError("Original report not exactly reproduced")
requirement = json.loads(baseline)["minSupport"]
if len(rows) != 1152 or requirement != .5:
    raise ValueError("Frozen cohort or support changed")
result = dict(schema="BKL046_30DOR_BANDWIDTH_PROXY_SUPPORT_RESULT_V2", pins=pins,
              entirePreviousCommonSupportReportReplayed=True, minimumCommonFraction=requirement,
              measuredCounts={name:len(vals) for name,vals in by_image.items()}, kernelScenarios=kernels,
              rows=rows, discoveryCoreStates=discovery_states, psfMatchingQualified=False, nativeExecutions=0, scientificClosures=0)
with output.open("x", encoding="utf-8", newline="\n") as out:
    json.dump(result,out,sort_keys=True,indent=2,allow_nan=False)
    out.write("\n")