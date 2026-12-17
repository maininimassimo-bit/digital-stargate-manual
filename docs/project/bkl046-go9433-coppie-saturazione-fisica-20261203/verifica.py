"""Measure reference-companion recovery on observed GO-9433 long exposures."""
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

protocol_sha = "5a46d45967c7e179955205696f38326afe5daef3be6af48e07f7b317b694b79d"
p = json.loads(read(work / "protocollo.json", protocol_sha))
engine_dir = archive / "bkl046-ngc104-go9433-crowding-v761"
extras_dir = archive / "bkl046-ngc104-go9433-repeat-v763"
engine = engine_dir / "flux-crowding.py"
code = read(engine,p["engineSha256"]).decode()
head, boundary, _ = code.partition("\none,reg1=visit(")
if not boundary:
    raise ValueError("Pinned engine boundary absent")
base = archive / "bkl046-ngc104-go9433-fits-v756"
source_matches = archive / "bkl046-ngc104-go9433-short-matches-v757" / "short-matches.json"
pam = archive / "bkl046-ngc104-go9433-pam-v759"
scope = {"__name__":"fixed_engine", "__file__":str(engine)}
old = sys.argv
try:
    sys.argv = [str(engine),str(base),str(source_matches),str(work),str(packages),str(pam)]
    exec(compile(head,str(engine),"exec"),scope)
finally:
    sys.argv = old

np = scope["np"]
short_pairs = json.loads(read(archive / "bkl046-go9433-observed-close-pairs" / "report.json",
                              p["observedPairsSha256"]))["pairs"]
baseline = json.loads(read(engine_dir / "flux-ledger.json", p["baselineSha256"]))
repeat = json.loads(read(extras_dir / "repeat-ledger.json", p["repeatSha256"]))
extra_inputs = json.loads(read(extras_dir / "fits-manifest.json", p["extraManifestSha256"]))
if repeat["additionalFrames"] != extra_inputs or len(short_pairs) != 11:
    raise ValueError("Supplied visits or short pairs differ")
scope["manifest"].update({r["root"]:r | {"file":str((extras_dir / r["file"]).resolve())}
                          for r in extra_inputs})

def count_flags(dq, position):
    stamp = scope["stamp"](dq, position)
    if stamp is None:
        return None
    local = stamp[scope["rsq"] <= p["coreSaturationRadiusPixels"] ** 2]
    return dict(fullWell=int(((local & 256)!=0).sum()), adc=int(((local & 2048)!=0).sum()),
                allBits=int(np.bitwise_or.reduce(local)), centerPixelBits=int(stamp[scope["side"],scope["side"]]))

rows = []
radius = p["footprintRadiusPixels"]
disk = scope["rsq"] <= radius * radius
for visit, (short,*longs) in p["visits"].items():
    short_data = scope["read"](short,10)
    short_wcs = {i:data[2] for i,data in short_data.items()}
    del short_data
    for i, root in enumerate(longs):
        reg = baseline["registration"][visit] if i == 0 else repeat["registration"][root]
        if max(x["heldOutP90Px"] for x in reg.values()) > .75:
            raise ValueError("Stored heldout registration failed")
        long_data = scope["read"](root,340)
        for pair in short_pairs:
            fixed = pair[visit]
            ordinal = pair["sourceOrdinals"]
            first = ordinal.index(fixed["hotterSourceOrdinal"])
            leader, companion = fixed["points"][first], fixed["points"][1-first]
            chip = leader["extension"]
            if chip != companion["extension"] or fixed["root"] != short:
                raise ValueError("Short-pair identity differs")
            sci, dq, wcs, _, err = long_data[chip]
            short_xy = np.array([leader["measuredCenter"],companion["measuredCenter"]])
            long_xy = wcs.all_world2pix(short_wcs[chip].all_pix2world(short_xy,0),0,
                                        quiet=True,maxiter=30,tolerance=1e-5)
            long_xy += np.asarray(reg[str(chip)]["translationPx"])
            center, secondary = long_xy
            row = dict(visit=visit, exposure=root, pair=ordinal, primary=ordinal[first],
                       shortSeparationPx=fixed["distancePixels"],
                       heldOutRegistrationP90Px=reg[str(chip)]["heldOutP90Px"])
            rows.append(row)
            if not np.isfinite(long_xy).all():
                row.update(state="OFF_IMAGE")
                continue
            center_dq, companion_dq = count_flags(dq, center), count_flags(dq, secondary)
            frame, stamp_dq, errors = [scope["stamp"](plane,center) for plane in (sci,dq,err)]
            if frame is None or companion_dq is None:
                row.update(state="EDGE")
                continue
            row.update(primaryCoreDq=center_dq, companionCoreDq=companion_dq)
            background = scope["sky"](frame,stamp_dq)
            if background is None:
                row.update(state="SKY_SUPPORT")
                continue
            if (not np.isfinite(frame[scope["tiny"]]).all() or
                    np.sum(frame[scope["tiny"]]-background,dtype=np.float64) <= 0):
                row.update(state="CENTRAL_FLUX")
                continue
            peaks = scope["local_neighbours"](frame,stamp_dq,errors,disk,background)
            offset = secondary-np.rint(center)
            def distance(peak):
                return float(np.linalg.norm(np.asarray(peak["offsetPixels"])-offset))
            def passes(peak):
                return peak["dq"] == 0 and peak["relativeCoreFlux"] >= p["minimumRelativeCompanionFlux"]
            raw_near = [peak | {"distancePx":distance(peak)} for peak in peaks
                        if distance(peak) <= p["companionTolerancePixels"]]
            selected = [peak for peak in peaks if passes(peak)]
            row.update(state="MEASURED", expectedCompanionOffset=offset.tolist(),
                       nearbyPeaksBeforeDqAndRelativeCut=raw_near,
                       detected=any(distance(peak)<=p["companionTolerancePixels"] for peak in selected),
                       unassociatedSelectedPeaks=sum(distance(peak)>p["companionTolerancePixels"] for peak in selected))
        del long_data

if len(rows)!=66:
    raise ValueError("Expected 11 short pairs in each of six long exposures")
subsets = {
    "primaryCoreFullWell":lambda r:r["primaryCoreDq"]["fullWell"]>0,
    "neitherCoreFullWell":lambda r:r["primaryCoreDq"]["fullWell"]==r["companionCoreDq"]["fullWell"]==0,
    "companionOnlyCoreFullWell":lambda r:r["primaryCoreDq"]["fullWell"]==0 and r["companionCoreDq"]["fullWell"]>0,
}
summary = {}
for name, predicate in subsets.items():
    kept = [row for row in rows if row["state"]=="MEASURED" and predicate(row)]
    summary[name] = dict(cases=len(kept), pairCount=len({tuple(r["pair"]) for r in kept}),
                         rawNearby=sum(bool(r["nearbyPeaksBeforeDqAndRelativeCut"]) for r in kept),
                         detections=sum(r["detected"] for r in kept),
                         unassociatedSelectedPeaks=sum(r["unassociatedSelectedPeaks"] for r in kept))
primary_center=[r for r in rows if r["state"]=="MEASURED" and r["primaryCoreDq"]["centerPixelBits"] & 256]
summary["primaryCenterFullWell"]=dict(cases=len(primary_center),pairCount=len({tuple(r["pair"]) for r in primary_center}),detections=sum(r["detected"] for r in primary_center))
print(json.dumps(dict(schema="BKL046_GO9433_REAL_LONG_PAIR_SCREEN_RESULT_V1", protocolSha256=protocol_sha,
                      stateCounts=Counter(r["state"] for r in rows), measuredSummary=summary, rows=rows,
                      nativelyExecuted=False, scientificClosures=0), indent=2, allow_nan=False))