"""Select new, separated apertures from coverage before evaluating flux."""
from contextlib import redirect_stdout
from hashlib import sha256
from io import StringIO
from itertools import combinations, product
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

runtime, scipy, archive, output = map(Path, sys.argv[1:])
root = Path(__file__).parent
sys.path.insert(0,str(runtime))
import numpy as np
from astropy.coordinates import SkyCoord
from astropy import units as u

pins = {
    "protocol": "08ddbf99967e921acbf87acc713b47b8d1646189be7b00542346f438b6085dc6",
    "loader": "e9037d1dd953711bd0b11db7938c48c0d7d7715db62d0fbf3a58d786994f1982",
    "baseline": "1761c5b9ea40bc9f73bb40305060e684bb674f9c404cf9746425b0c0b30026cc",
    "widths": "32697ba07fab990c329cb56ea26e8080949a980295c637ff9d1b3dd39c911834",
    "muse": "a7e6a4e3f35bfe8caf20e24a3b512e8798484a202551790875e00f65a7bf543d",
}


def pinned(path,key):
    raw = path.read_bytes()
    if sha256(raw).hexdigest()!=pins[key]:
        raise ValueError(f"{key} digest differs")
    return raw


protocol = json.loads(pinned(root/"protocollo.json","protocol"))
bank = archive/"BKL046-30Dor-tre-strumenti-supporto-20261203"
loader = bank/"confronta.py"
source = pinned(loader,"loader").decode("utf-8-sig")
baseline = pinned(bank/"confronto.json","baseline")
widths = json.loads(pinned(root.parent/"BKL046-30Dor-Supporto-Kernel-Larghezze-20261207/riscontro.json","widths"))
if widths["psfMatchingQualified"] or widths["minimumCommonFraction"]!=.5:
    raise ValueError("Archived scope differs")
kernel_labels = ("observedMedian","observedP90")
muse = json.loads(pinned(archive/"BKL046-30Dor-MUSE-cubo-ESO-20261203/riscontro.json","muse"))
center_row = next(x for x in muse["rows"] if x["musePixel"]==[224,288])
reference = SkyCoord(center_row["ra"],center_row["dec"],unit="deg")
candidate_offsets = (-5.,-2.5,0.,2.5,5.)
max_kernel = max(widths["kernelScenarios"][label]["targetArcsec"] for label in kernel_labels)
if 5+8+4*max_kernel/np.sqrt(8*np.log(2))>=16:
    raise ValueError("Insufficient grid margin")

cases = []
candidates = []
ranges = {}
qualified = {}
anchor = '        for width in resolution["widths"]:'


def inspect_geometry(smooth,maps,clear,xx,yy,patch,pc,tiles,first,second,plan):
    centers = SkyCoord(patch["ra"],patch["dec"],unit="deg")
    low,high = plan["skyAnnulusArcsec"]
    radius_options = plan["radiiArcsec"]
    products = dict(zip(kernel_labels,({},{}),strict=True))
    for label, store in products.items():
        spec = widths["kernelScenarios"][label]["differentialKernelFwhmArcsec"]
        if set(maps)!=set(spec):
            raise ValueError("Image set differs from fixed widths")
        for key in maps:
            store[key] = smooth(maps[key],clear&np.isfinite(maps[key]),spec[key])
    pairings = list(zip(sorted(first),sorted(second),strict=True))
    if len(pairings)!=4 or len({name for pair in pairings for name in pair})!=8:
        raise ValueError("One of the fixed exposure groups changed")
    for x,y in product(candidate_offsets,repeat=2):
        sky = SkyCoord(lon=x*u.arcsec,lat=y*u.arcsec,frame=centers.skyoffset_frame()).icrs
        separation = float(sky.separation(reference).arcsec)
        tag = len(candidates)
        accepted = separation>=16.
        candidates.append([patch["musePixel"], x,y,separation,accepted])
        if not accepted:
            continue
        rad = np.hypot(xx-x,yy-y)
        ring = (rad>=low)&(rad<=high)
        for pair_ids in combinations(range(len(pairings)),2):
            wfc3 = [name for pair in pair_ids for name in pairings[pair]]
            for subset,names in (("WFC3DeMCELS",(*wfc3,*tiles)),("WFPC2WFC3DeMCELS",(*pc,*wfc3,*tiles))):
                masks = {s:np.logical_and.reduce([np.isfinite(prod[name]) for name in names])
                         for s,prod in products.items()}
                for radius in radius_options:
                    aperture = rad<=radius
                    sample = {s:(aperture&mask,ring&mask) for s,mask in masks.items()}
                    parts = [[float(a.sum()/aperture.sum()),float(b.sum()/ring.sum())] for a,b in sample.values()]
                    quality = min(v for row in parts for v in row)
                    identifier = (subset,radius)
                    pick = (tag,list(pair_ids),parts,quality)
                    cases.append([subset,radius,*pick])
                    if identifier not in ranges or quality>ranges[identifier]:
                        ranges[identifier] = quality
                    if quality>=plan["minimumCommonFraction"]:
                        prior = qualified.get(identifier)
                        if prior is None or quality>prior["quality"]:
                            qualified[identifier] = dict(candidate=tag,wfc3=wfc3,names=names,parts=parts,
                                 quality=quality,sample=sample, products=products, maps=maps)


if source.count(anchor)!=1:
    raise ValueError("Loader hook changed")
hook = ('        inspect_geometry(smooth,maps,clear[i],wx.reshape(rad.shape),wy.reshape(rad.shape),'
        'patch,pc_names,tiles,frozen["first"],frozen["second"],p)\n')
scope = {"__file__":str(loader),"inspect_geometry":inspect_geometry}
exec(compile(source.replace(anchor,hook+anchor),str(loader),"exec"),scope)
saved = sys.argv
with TemporaryDirectory(dir=root,prefix="paired-replay-") as work, redirect_stdout(StringIO()):
    try:
        sys.argv = [str(loader),work,str(runtime),str(scipy),str(archive)]
        scope["main"]()
    finally:
        sys.argv = saved
    if (Path(work)/"confronto.json").read_bytes() != baseline:
        raise ValueError("Entire previous comparison differs")
if len(candidates)!=150 or len(cases)!=24*sum(bool(c[-1]) for c in candidates):
    raise ValueError("Unexpected coverage-grid records")
selected = {}
for (subset,radius), entry in qualified.items():
    by_scenario = {}
    for label,(a,b) in entry["sample"].items():
        by_scenario[label] = {}
        for case,images in (("filtered",entry["products"][label]),("unfilteredSameSupport",entry["maps"])):
            by_scenario[label][case] = {key:float(images[key][a].mean()-np.median(images[key][b]))
                                        for key in entry["names"]}
    selected[f"{subset}/{radius}"] = dict(candidate=entry["candidate"],wfc3=entry["wfc3"],
        supportFractionsByScenario=entry["parts"],worstSupport=entry["quality"],contrasts=by_scenario)
result = dict(schema="BKL046_30DOR_GEOMETRY_SELECTED_APERTURES_RESULT_V1", pins=pins,
              entirePreviousCommonSupportReportReplayed=True, candidates=candidates, cases=cases,
              candidateColumns=["museSeed","xArcsec","yArcsec","separationFromPriorArcsec","retained"],
              caseColumns=["subset","radiusArcsec","candidateIndex","wfc3PairIndices","supportByScenario","worstSupport"],
              scenarioOrder=list(kernel_labels), maxWorstSupport={f"{k}/{r}":s for (k,r),s in ranges.items()},
              selected=selected, psfMatchingQualified=False, nativeExecutions=0, scientificClosures=0)
with output.open("x", encoding="utf-8", newline="\n") as out:
    json.dump(result,out,sort_keys=True,separators=(",",":"),allow_nan=False)
    out.write("\n")