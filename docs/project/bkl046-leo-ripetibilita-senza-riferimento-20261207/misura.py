"""Transfer the M51 reference-free color endpoints to single RAW exposures in Leo."""
from hashlib import sha256
import json
from pathlib import Path
import sys

base, packages, output = map(Path, sys.argv[1:])
root = Path(__file__).parent
sys.path.insert(0, str(packages))
import numpy as np

pins = {
    "protocol": "de11e205b3d40f0c884162223449509e535d2d8f9fc2ed6ccb6477053ebf1ad8",
    "photometry": "a53aa444bc56b0ca8e843e9edf0642d38cf73c0d7f0e33bf2d453002d5340738",
    "astrometry": "91015d01fe823bce12ecbbbf678248abec44eef0394e547625197e8a6f3db195",
    "m51Cohort": "21b425374b071bb126738ceb2bf9401820431274e1660c59c1c3ce64c15aa9f1",
    "m51Endpoints": "92d145ff9b34950559b109ac48d72d33bc02a007b9651559814fbd6fbe22f65b",
}


def pinned(path, key):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != pins[key]:
        raise ValueError(f"{key} digest differs")
    return raw


protocol = json.loads(pinned(root / "protocollo.json", "protocol"))
plate = json.loads(pinned(base / "BKL046-Leo-Gaia-20261203/riscontro.json", "astrometry"))
baseline = pinned(base / "BKL046-Leo-trasferimento-cromatico-20261203/riscontro.json", "photometry")
raw_replay = pinned(root / "replica-fotometria.json", "photometry")
if baseline != raw_replay:
    raise ValueError("Replayed photometry differs")
photometry = json.loads(raw_replay)
m51 = json.loads(pinned(base / "BKL046-M51-colore-GaiaXP-20261203/riscontro.json", "m51Cohort"))
driver = base / "BKL046-M51-Ripetibilita-Senza-Riferimento-20261207/misura.py"
text = pinned(driver, "m51Endpoints").decode("utf-8-sig")
begin, end = text.index("def endpoints(delta):"), text.index("\nquadrants =")
metrics = {"np": np}
exec(compile(text[begin:end], str(driver), "exec"), metrics)
score, gap, envelope = metrics["endpoints"], metrics["paired_gap"], metrics["envelope"]
candidate_ids = set(plate["heldOutIdsCommonToThreeFrames"])
frames = photometry["reportFrames"]
routes = ("direct", "bilinear")
if (len(candidate_ids) != 53 or len(frames) != 3 or
        candidate_ids & set(m51["fitIds"] + m51["testIds"])):
    raise ValueError("Source identities differ")
for image, match in zip(frames, plate["frames"], strict=True):
    points = match["gaiaCentroidsNativeXY"]
    if set(image) != candidate_ids or not candidate_ids <= set(points["test"]) or candidate_ids & set(points["train"]):
        raise ValueError("Unexpected astrometric membership")
full = sorted((key for key in candidate_ids if all(
    frame[key][route]["status"] == "MEASURED" for frame in frames for route in routes)), key=int)
xp = set(photometry["testIds"])
if not xp <= set(full) or len(xp) != 19:
    raise ValueError("Unexpected XP subset")
xy = plate["frames"][0]["gaiaCentroidsNativeXY"]["test"]
cohorts = {"allMeasured":full, "priorXp": [key for key in full if key in xp],
           "other": [key for key in full if key not in xp]}
by_cohort = {}
for group, stars in cohorts.items():
    data = np.asarray([[[frame[key][route]["blueMinusRedMag"] for key in stars] for frame in frames]
                       for route in routes])
    if len(stars) < 6 or not np.isfinite(data).all():
        raise ValueError("Insufficient valid instrument color")
    x, y = np.asarray([xy[key] for key in stars]).T
    if not ((x >= 0) & (x < 5496) & (y >= 0) & (y < 3670)).all():
        raise ValueError("Invalid visible detector coordinate")
    quadrants = {"lowerLeft":(x < 2748) & (y < 1835), "lowerRight":(x >= 2748) & (y < 1835),
                 "upperLeft":(x < 2748) & (y >= 1835), "upperRight":(x >= 2748) & (y >= 1835)}
    shifts = np.asarray([[.2,-.8,.3],[-.3,.1,-.4]])[:,:,None]
    modified = data + shifts + np.linspace(-2.,2.,len(stars))[None,None,:]
    rows = {}
    for earlier, later in protocol["pairs"]:
        a, b = earlier-1,later-1
        delta = data[:,b]-data[:,a]
        value = score(delta)
        np.testing.assert_allclose(score(modified[:,b]-modified[:,a]), value, atol=2e-15, rtol=0)
        np.testing.assert_allclose(score(-delta), value, atol=2e-15, rtol=0)
        deletions = [gap(score(np.delete(delta,i,axis=1))).tolist() for i in range(len(stars))]
        regions = {name:dict(removed=int(mask.sum()), tested=int((~mask).sum()),
                            gap=gap(score(delta[:,~mask])).tolist() if (~mask).sum()>=5 else None)
                   for name, mask in quadrants.items()}
        rows[f"{earlier}-{later}"] = dict(endpointsMag=dict(zip(routes,value.tolist(),strict=True)),
                    bilinearMinusDirectMag=gap(value).tolist(), quadrantDeletion=regions,
                    starDeletion=envelope(deletions), commonMedianShiftMag=np.median(delta,axis=1).tolist())
    by_cohort[group] = dict(stars=len(stars), unorderedContrasts=len(stars)*(len(stars)-1)//2, pairs=rows)
report = dict(schema="BKL046_LEO_REFERENCE_FREE_REPEATABILITY_RESULT_V1", pins=pins,
              astrometricCandidates=len(candidate_ids), byCohort=by_cohort, rawPhotometryReplayByteExact=True,
              disjointStellarIdentitiesFromM51=True, sameNightNominalOptics=True,
              offsetsAndConstantReferenceInvarianceVerified=True, nativeExecutions=0, scientificClosures=0)
with output.open("x", encoding="utf-8", newline="\n") as out:
    json.dump(report, out, sort_keys=True, indent=2, allow_nan=False)
    out.write("\n")