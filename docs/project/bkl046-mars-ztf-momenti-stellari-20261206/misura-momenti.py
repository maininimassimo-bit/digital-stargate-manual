"""Measure empirical stellar moments in paired ZTF stamps with fixed support."""
from collections import Counter
import json
from hashlib import sha256
import math
from pathlib import Path
import runpy
import sys
import warnings

from astropy.wcs import FITSFixedWarning
from astropy.wcs.utils import proj_plane_pixel_scales
import numpy as np

PARENT = "BKL046-MARS-ZTF-seeing-appaiato-20261206"
PARENT_HASH = "465dec7c90cc707e3b538e8dfa313e000e8a1c058427948c65293095163a339f"
SAMPLES = ("radius4Signed", "radius6Signed", "radius6Positive")
y, x = np.mgrid[-12:13, -12:13]
coords = np.column_stack((x.ravel(), y.ravel()))
r2 = x*x+y*y
ring = (r2 >= 64) & (r2 <= 144)


def moments(image, scale, support, radius, positive):
    subset = r2 <= radius**2
    xy = coords[subset.ravel()]
    delta = image - np.median(image[support])
    weight = delta[subset]
    if positive:
        weight = np.maximum(weight, 0)
    total = weight.sum()
    if not np.isfinite(total) or total <= 0:
        return None
    center = (weight @ xy)/total
    diff = xy - center
    covariance = (diff.T*weight) @ diff / total * scale**2
    eig = np.linalg.eigvalsh(covariance)
    if not np.all(np.isfinite(eig)) or eig[0] <= 0:
        return None
    return {
        "varianceArcsec2": float(eig.mean()),
        "quadrupoleEllipticity": float((eig[1]-eig[0])/eig.sum()),
        "netFlux": float(total),
    }


def compare(left, right, stars, prior, core, aperture):
    photo, dq, world, lh = left
    other, dqo, woro, rh = right
    scales = [float(np.sqrt(np.prod(proj_plane_pixel_scales(w))))*3600 for w in (world,woro)]
    nominal = ((rh["SEEING"]*scales[1])**2-(lh["SEEING"]*scales[0])**2)/(8*math.log(2))
    fixed = {row["id"]: row for row in prior["rows"]}
    assert len(fixed) == prior["measured"]
    rows, rejected = [], Counter()
    for entry in stars:
        key = entry["gaiaSource"]
        if key not in fixed:
            continue
        p, center = core["centroid"](photo,dq,entry["peak"])
        predicted = woro.world_to_pixel(world.pixel_to_world(*center))
        q, _ = core["centroid"](other,dqo,np.asarray(predicted))
        a, b = [core["image_stamp"](im, k, 12) for im,k in ((photo,p),(other,q))]
        ma, mb = [core["image_stamp"](im, k, 12) for im,k in ((dq,p),(dqo,q))]
        measured = aperture["paired_apertures"](a,b,ma,mb)
        for radius, value in measured["flux"].items():
            assert abs(value["treatedDn"]/value["referenceDn"]-fixed[key]["rawRatios"][radius]) < 1e-12
        used = ring & (ma == 0) & (mb == 0) & np.isfinite(a) & np.isfinite(b)
        assert np.count_nonzero(used) == measured["skySupport"]
        result = {}
        for tag, radius, positive in zip(SAMPLES,(4,6,6),(False,False,True),strict=True):
            pair = [moments(im,scale,used,radius,positive) for im,scale in zip((a,b),scales,strict=True)]
            if None in pair:
                rejected[tag] += 1
                continue
            result[tag] = pair
        rows.append({"id": key, "sector": entry["sector"], "moments": result})
    assert len(rows) == len(fixed)
    outcomes = {}
    for name in SAMPLES:
        measured = [r for r in rows if name in r["moments"]]
        assert len(measured) + rejected[name] == len(fixed)
        a = np.array([r["moments"][name][0]["varianceArcsec2"] for r in measured])
        b = np.array([r["moments"][name][1]["varianceArcsec2"] for r in measured])
        delta = b-a
        groups = np.array([sum(r["sector"]) % 2 for r in measured])
        folds = []
        for i in (0,1):
            train, test = delta[groups==i], delta[groups!=i]
            if min(len(train),len(test)) < 5:
                continue
            model = np.median(train)
            folds.append({
                "trainingGroup": i, "trainStars": len(train), "testStars": len(test),
                "trainedMedianDeltaArcsec2": float(model),
                "trainedModelAbsoluteP90Arcsec2": float(np.percentile(abs(test-model),90)),
                "headerModelAbsoluteP90Arcsec2": float(np.percentile(abs(test-nominal),90)),
            })
        outcomes[name] = {
            "measured": len(measured), "rejectedCovariance": rejected[name],
            "medianVarianceArcsec2": [float(np.median(v)) for v in (a,b)],
            "deltaP10P50P90Arcsec2": np.percentile(delta,[10,50,90]).tolist(),
            "directionAgreesWithHeader": int(np.count_nonzero(delta*nominal > 0)),
            "folds": folds,
        }
    return {
        "epoch": rh["FILENAME"], "headerVarianceChangeArcsec2": nominal,
        "baselineStars": len(rows), "measurements": outcomes, "stars": rows,
    }


def run(root, output):
    warnings.filterwarnings("ignore", category=FITSFixedWarning)
    code = root/PARENT/"confronta-seeing.py"
    assert sha256(code.read_bytes()).hexdigest() == PARENT_HASH
    parent = runpy.run_path(str(code))
    verify = parent["verified"]
    cuts = root/"BKL046-MARS-ZTF-epoche-controllo-20261206"
    replay = root/"BKL046-MARS-ZTF-epoche-riproduzione-pubblica-20261206"
    sources = parent["SOURCES"]
    stage = replay/"scaricati-irsa"
    full = stage/"BKL046-MARS-ZTF-coppia-continua-v1-input"
    core = runpy.run_path(str(verify(cuts/"misura-ripetibilita.py", sources["misura-ripetibilita.py"])))
    aperture = runpy.run_path(str(verify(replay/"aperture.py", sources["aperture.py"])))
    epoch = json.loads(verify(cuts/"epoche.json",sources["epoche.json"]).read_bytes())
    prior = json.loads(verify(cuts/"ripetibilita.json",sources["ripetibilita.json"]).read_bytes())
    roster = json.loads(verify(replay/"stelle.json",sources["stelle.json"]).read_bytes())
    refs = json.loads(verify(replay/"riferimenti.json",sources["riferimenti.json"]).read_bytes())
    mask_pins = {r["name"]: r["sha256"] for r in epoch["publicFits"]}
    out = []
    for field in prior["fields"]:
        name = field["field"]
        original = refs["fields"][name]
        left = parent["read_epoch"](
            verify(full/f"{name}-sci.fits",original["science"]["sha256"]),
            verify(full/f"{name}-dq.fits",original["mask"]["sha256"]),core)
        incoming = stage/cuts.name/("ritagli" if name == "Orion" else "ritagli-m20")
        controls = []
        for record, earlier in zip(epoch["fields"][name]["products"],field["controls"],strict=True):
            right = parent["read_epoch"](*(verify(incoming/record[k],mask_pins[record[k]]) for k in ("image","mask")),core)
            assert right[-1] == earlier["controlHeader"] and left[-1] == earlier["referenceHeader"]
            controls.append(compare(left,right,roster["fields"][name],earlier,core,aperture))
            del right
        out.append({"field": name,"controls": controls})
        del left
    with output.open("x", encoding="utf-8", newline="\n") as f:
        json.dump({
            "schema": "BKL046_ZTF_EMPIRICAL_TRUNCATED_STELLAR_MOMENTS_V1",
            "sourcePins": sources,"seeingExperimentSourceSha256": PARENT_HASH,
            "fields": out,"skyAnnulusPixels": [8,12],
            "usesDetectorGrid": True,"commonSkyMaskPerPair": True,"absolutePsfQualified": False,
            "independentScientificAcceptanceThresholdsEstablished": False,"nativePixInsightExecution": False,
        }, f, separators=(",", ":"), allow_nan=False)
        f.write("\n")


if __name__ == "__main__":
    run(Path(sys.argv[1]), Path(sys.argv[2]))
