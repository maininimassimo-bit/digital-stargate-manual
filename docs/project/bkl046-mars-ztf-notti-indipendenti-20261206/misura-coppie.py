"""Check the frozen comparison on new ZTF exposures, with no old reference pixels."""
from collections import Counter
import json
from hashlib import sha256
from pathlib import Path
import runpy
import sys
import warnings

from astropy.io.fits import getheader
from astropy.wcs import FITSFixedWarning, WCS
from astropy.wcs.utils import proj_plane_pixel_scales
import numpy as np

PINS = {
    "piano.json": "36fd123799d56c0bdc699738fdcc2517337fc092166049e72c86053c37864cb6",
    "acquisizione-v3.json": "89d7b856c9d2c24017503382e4aa2102ae81da54da2e4b3d4f5131100e70254a",
    "confronta-seeing.py": "465dec7c90cc707e3b538e8dfa313e000e8a1c058427948c65293095163a339f",
    "misura-momenti.py": "a66aea295ba6d29a8bab5d87b92e64e79ead8acc2637e8c6ea4cfafe817e0cc3",
    "collauda-flusso.py": "3e3bfb99473ad30aa86118fcaa3e6c8447e39518cbf49592b9f984657449362e",
}


def pinned(path,digest):
    assert sha256(path.read_bytes()).hexdigest() == digest, path
    return path


def baseline(left,right,roster,oldwcs,core,aper):
    data,dq,wcs,_ = left
    other,nq,nwcs,_ = right
    adjusted, rows, rejected = [], [], Counter()
    for star in roster:
        point = np.asarray(wcs.world_to_pixel(oldwcs.pixel_to_world(*star["peak"])),dtype=float)
        if not np.all(np.isfinite(point)):
            rejected["reference_nonfinite_wcs"] += 1
            continue
        p = core["centroid"](data,dq,point)
        if p is None:
            rejected["reference_centroid_or_footprint"] += 1
            continue
        peak,locus = p
        target = np.asarray(nwcs.world_to_pixel(wcs.pixel_to_world(*locus)),dtype=float)
        if not np.all(np.isfinite(target)):
            rejected["control_nonfinite_wcs"] += 1
            continue
        q = core["centroid"](other,nq,target)
        if q is None:
            rejected["control_centroid_or_footprint"] += 1
            continue
        op,olocus = q
        if np.linalg.norm(olocus-target) > 2:
            rejected["control_centroid_offset"] += 1
            continue
        images = [core["image_stamp"](im, k, 12) for im,k in ((data,peak),(other,op),(dq,peak),(nq,op))]
        try:
            values = aper["paired_apertures"](*images)
        except aper["PairDomainError"] as error:
            rejected[str(error)] += 1
            continue
        adjusted.append(dict(star,peak=point.tolist()))
        rows.append({"id": star["gaiaSource"], "rawRatios": {
            r: v["treatedDn"]/v["referenceDn"] for r,v in values["flux"].items()}})
    assert len(rows)+sum(rejected.values()) == len(roster)
    return adjusted,{"rows":rows,"measured":len(rows)},dict(sorted(rejected.items()))


def measure_pair(ids, left, right, catalogue, geometry, core, aperture, moment, shape):
    stars, prior, rejected = baseline(left,right,catalogue,geometry,core,aperture)
    item = {
        "referenceIds":ids,"rosterCount":len(catalogue),"pairedStars":len(stars),
        "baselineExclusions":rejected,
    }
    if not stars:
        return dict(item,state="NO_PAIRED_APERTURES")
    derivation = moment["compare"](left,right,stars,prior,core,aperture)
    item["empiricalMoments"] = derivation
    model = [[r["moments"]["radius6Signed"][1]["varianceArcsec2"]-r["moments"]["radius6Signed"][0]["varianceArcsec2"]
              for r in derivation["stars"] if sum(r["sector"])%2==g and "radius6Signed" in r["moments"]]
             for g in (0,1)]
    if min(map(len,model)) < 5:
        return dict(item,state="INSUFFICIENT_MOMENT_TRAINING")
    scales = [float(np.sqrt(np.prod(proj_plane_pixel_scales(v[2]))))*3600 for v in (left,right)]
    requested = [derivation["headerVarianceChangeArcsec2"], *(float(np.median(v)) for v in model)]
    if any(max(0,d)/scales[0]**2 >= 1 or max(0,-d)/scales[1]**2 >= 1 for d in requested):
        return dict(item,state="OUTSIDE_COMPACT_KERNEL_VARIANCE_DOMAIN",requestedMomentVariancesArcsec2=requested)
    evaluate = shape["experiment"]({right[-1]["FILENAME"]:derivation},moment["moments"])
    comparison = evaluate(left,right,stars,prior,core,aperture)
    state = "COMPLETE" if all(f["statistics"] for f in comparison["folds"]) else "INSUFFICIENT_SHARED_PHOTOMETRIC_SUPPORT"
    return dict(item,state=state,comparison=comparison)


def run(root, folder, output):
    warnings.filterwarnings("ignore",category=FITSFixedWarning)
    plan = json.loads(pinned(folder/"piano.json",PINS["piano.json"]).read_bytes())
    acquisitions = json.loads(pinned(folder/"acquisizione-v3.json",PINS["acquisizione-v3.json"]).read_bytes())
    assert len(acquisitions["completePairs"])==4 and acquisitions["planSha256"]==PINS["piano.json"]
    files = {(r["referenceId"],r["role"]):r for r in acquisitions["inputs"]}
    assert len(files)==16 and len({r["sha256"] for r in files.values()})==16
    stage = root/"BKL046-MARS-ZTF-epoche-riproduzione-pubblica-20261206"
    old = stage/"scaricati-irsa"/"BKL046-MARS-ZTF-coppia-continua-v1-input"
    locations = {
        "confronta-seeing.py":root/"BKL046-MARS-ZTF-seeing-appaiato-20261206",
        "misura-momenti.py":root/"BKL046-MARS-ZTF-momenti-stellari-20261206",
        "collauda-flusso.py":root/"BKL046-MARS-ZTF-kernel-empirico-20261206",
    }
    seeing,moment,shape = [
        runpy.run_path(str(pinned(location/name,PINS[name]))) for name,location in locations.items()
    ]
    sources = seeing["SOURCES"]
    core = runpy.run_path(str(pinned(root/"BKL046-MARS-ZTF-epoche-controllo-20261206"/"misura-ripetibilita.py",
                                   sources["misura-ripetibilita.py"])))
    aperture = runpy.run_path(str(pinned(stage/"aperture.py",sources["aperture.py"])))
    roster = json.loads(pinned(stage/"stelle.json",sources["stelle.json"]).read_bytes())
    refs = json.loads(pinned(stage/"riferimenti.json",sources["riferimenti.json"]).read_bytes())
    result = []
    observed_ids = set()
    for field in plan["fields"]:
        name = field["field"]
        oldpath = pinned(old/f"{name}-sci.fits",refs["fields"][name]["science"]["sha256"])
        geometry = WCS(getheader(oldpath)).celestial
        results = []
        for pair in field["pairs"]:
            ids = [row["filefracday"] for row in pair]
            assert not set(ids)&observed_ids and all(k[:8] not in field["excludedPreviouslyExaminedDates"] for k in ids)
            observed_ids.update(ids)
            exposures = []
            for item in ids:
                pair_files = [files[item,role] for role in ("science","mask")]
                args = [pinned(folder/"ritagli"/record["path"],record["sha256"]) for record in pair_files]
                exposures.append(seeing["read_epoch"](*args,core))
            results.append(measure_pair(ids,*exposures,roster["fields"][name],geometry,core,aperture,moment,shape))
            del exposures
        result.append(dict(field=name,pairs=results))
    assert len(observed_ids)==8
    with output.open("x", encoding="utf-8", newline="\n") as f:
        json.dump(dict(schema="BKL046_ZTF_UNTESTED_NIGHT_PAIRS_MEASUREMENT_V1", pins=PINS, fields=result,
                       usesOldReferenceWcsForRosterOnly=True,usesOldReferenceSciencePixels=False,
                       nativePixInsightExecution=False,scientificAcceptanceThresholdsEstablished=False),
                  f,separators=(",",":"),allow_nan=False)
        f.write("\n")


if __name__ == "__main__":
    run(*map(Path,sys.argv[1:]))
