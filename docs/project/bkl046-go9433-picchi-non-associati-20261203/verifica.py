"""Trace unmatched long-exposure GO-9433 peaks to the short frames."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys

archive, work, packages = map(Path, sys.argv[1:])
def read(path, pin=None):
    raw = path.read_bytes()
    if pin is not None and sha256(raw).hexdigest() != pin:
        raise ValueError(f"Different pinned source: {path.name}")
    return raw

protocol_sha = "8cca1c8ecb5dc1cd5e78cef23085946c937143e9c1a4070255d45217a306a037"
p = json.loads(read(work / "protocollo.json", protocol_sha))
parent = archive / "BKL046-GO9433-coppie-saturazione-fisica-20261203"
prior = json.loads(read(parent / "riscontro.json", p["previousResultSha256"]))
recipe = parent / "verifica.py"
code = read(recipe,p["previousScriptSha256"]).decode()
head, boundary, _ = code.partition("\nif len(rows)!=66:")
anchor = '            selected = [peak for peak in peaks if passes(peak)]'
if not boundary or head.count(anchor) != 1 or head.count("    del short_data") != 1:
    raise ValueError("Pinned parent boundary differs")
head = head.replace("    del short_data", "    preserved[visit] = short_data")
head = head.replace(anchor,anchor+'\n'
    '            gather(row, pair, chip, center, selected, distance, wcs, short_wcs[chip],\n'
    '                   reg[str(chip)]["translationPx"], p["companionTolerancePixels"])')

preserved, candidates = {}, []
def gather(row,pair,chip,center,selected,distance,long_wcs,short_wcs,shift,companion_cut):
    import numpy as np
    for peak in selected:
        if distance(peak) <= companion_cut:
            continue
        observed = np.rint(center) + np.asarray(peak["offsetPixels"])
        sky = long_wcs.all_pix2world([observed-np.asarray(shift)],0)
        short_xy = short_wcs.all_world2pix(sky,0,quiet=True,maxiter=30,tolerance=1e-5)[0]
        if not np.isfinite(short_xy).all():
            raise ValueError("Long candidate projection nonfinite")
        candidates.append(dict(row=row, pair=pair, chip=chip, short=short_xy.tolist(),
                               longPixel=observed.astype(int).tolist(),
                               relativeLongFlux=peak["relativeCoreFlux"]))

namespace = {"__file__":str(recipe),"preserved":preserved,"gather":gather}
original = sys.argv
try:
    sys.argv = [str(recipe),str(archive),str(parent),str(packages)]
    exec(compile(head,str(recipe),"exec"),namespace)
finally:
    sys.argv = original
if namespace["rows"] != prior["rows"] or len(candidates) != 25:
    raise ValueError("Previous physical-pair result did not replay")

engine = namespace["scope"]
np = engine["np"]
short_footprint = engine["rsq"] <= namespace["radius"]**2
tolerance = p["positionTolerancePixels"]

def lookup(source_visit, destination_visit, item):
    ordinal = item["row"]["primary"]
    pair = item["pair"]
    index = pair["sourceOrdinals"].index(ordinal)
    original = pair[source_visit]["points"][index]
    other = pair[destination_visit]["points"][index]
    src = preserved[source_visit][original["extension"]]
    dst = preserved[destination_visit][other["extension"]]
    target = np.asarray(item["short"])
    center = np.asarray(other["measuredCenter"])
    if source_visit != destination_visit:
        src_center = np.asarray(original["measuredCenter"])
        relative = dst[2].all_world2pix(src[2].all_pix2world([target,src_center],0),0,
                                       quiet=True,maxiter=30,tolerance=1e-5)
        target = center + relative[0]-relative[1]
    result = dict(state="UNRESOLVED_GEOMETRY")
    if not np.isfinite(target).all():
        return result
    sci,dq,_,_,err = dst
    result.update(targetPixel=target.tolist())
    x,y = np.rint(target).astype(int)
    if 1 <= x < sci.shape[1]-1 and 1 <= y < sci.shape[0]-1:
        pixel = np.s_[y-1:y+2,x-1:x+2]
        result.update(targetCentral3x3Flags=int(np.bitwise_or.reduce(dq[pixel].ravel())),
                      targetCentral3x3Finite=int(np.count_nonzero(np.isfinite(sci[pixel]))))
    else:
        return result
    image,flags,errors = [engine["stamp"](plane,center) for plane in (sci,dq,err)]
    if image is None:
        return result
    background = engine["sky"](image,flags)
    if background is None:
        result.update(state="UNRESOLVED_SKY")
        return result
    local = engine["local_neighbours"](image,flags,errors,short_footprint,background)
    absolute = np.rint(center)
    near = [peak | {"distancePx":float(np.linalg.norm(absolute+peak["offsetPixels"]-target))}
            for peak in local]
    near = [peak for peak in near if peak["distancePx"] <= tolerance]
    accepted = [r for r in near if r["dq"] == 0 and
                r["relativeCoreFlux"] >= namespace["p"]["minimumRelativeCompanionFlux"]]
    result.update(state="CONFIRMED" if accepted else "NO_QUALIFYING_PEAK",
                  nearbyBeforeDqAndRelativeCut=near)
    return result

measurements = []
for item in candidates:
    row = item["row"]
    visit = row["visit"]
    alternate, = set(preserved)-{visit}
    other_longs = sorted({c["row"]["exposure"] for c in candidates
        if c["row"]["visit"] == visit and c["row"]["exposure"] != row["exposure"]
        and c["row"]["pair"] == row["pair"]
        and np.linalg.norm(np.asarray(c["short"])-np.asarray(item["short"])) <= tolerance})
    measurements.append(dict(visit=visit,exposure=row["exposure"],pair=row["pair"],
                             primaryCenterFullWell=bool(row["primaryCoreDq"]["centerPixelBits"]&256),
                             longPixel=item["longPixel"],relativeLongFlux=item["relativeLongFlux"],
                             sameVisitShort=lookup(visit,visit,item),
                             otherVisitShort=lookup(visit,alternate,item),
                             repeatedInOtherLongExposures=other_longs))

print(json.dumps(dict(schema="BKL046_GO9433_UNASSOCIATED_PEAK_READBACK_RESULT_V1",
                      protocolSha256=protocol_sha,parentRowsReplayed=len(prior["rows"]),
                      sameVisitShort=Counter(r["sameVisitShort"]["state"] for r in measurements),
                      otherVisitShort=Counter(r["otherVisitShort"]["state"] for r in measurements),
                      confirmedByEitherShort=sum(any(r[k]["state"]=="CONFIRMED"
                          for k in ("sameVisitShort","otherVisitShort")) for r in measurements),
                      confirmedByBothShort=sum(all(r[k]["state"]=="CONFIRMED"
                          for k in ("sameVisitShort","otherVisitShort")) for r in measurements),
                      repeatedInSameVisitLong=sum(bool(r["repeatedInOtherLongExposures"]) for r in measurements),
                      rows=measurements, nativeExecutions=0, scientificClosures=0),
                 indent=2, allow_nan=False))