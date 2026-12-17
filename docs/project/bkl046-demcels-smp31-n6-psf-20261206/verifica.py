"""Compare exact SMP31 N6 exposures at a shared Gaussian PSF."""
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import sys

sys.path.insert(0,sys.argv[1])
from astropy.coordinates import SkyCoord
import numpy as np

ROOT = Path(__file__).parent.parent
NATIVE = ROOT/"BKL046-DeMCELS-SMP31-recupero-reale-controllo-590s-20261206"
RECOVERED = ROOT/"BKL046-DeMCELS-SMP31-file-esclusi-20261206"
CENSUS = ROOT/"BKL046-DeMCELS-SMP31-N6-controlli-luminosi-20261206"
GAIA = ROOT/"BKL046-DeMCELS-SMP31-N6-Gaia-20261206"
PINS = {
    "nativeCode": "619e86929c7d6b487ecbb646e101954207f4de3ed7b55790a677ec71adc3bd9c",
    "recovered": "8a23314c35e2e460c89a756b299e559209825d92a2536d677148546a5c785d21",
    "census": "a5df6d0edeb79ea20f12f87d53d95761cb32b5b8dca960b9b3c455fc336d1e69",
    "gaia": "4ec237f291e96caa1dade9d8d10224ab994ba21474c28799113efae984e68669",
}
SHORT, LONG = 810107, 810113
RADII = (2.5, 3.5)


def checked(path,key):
    val = path.read_bytes()
    if sha256(val).hexdigest() != PINS[key]:
        raise ValueError(f"{path.name}: fingerprint differs")
    return val


def fit_source(point, frames, clean, photo, psf):
    fits = {}
    for exposure in (SHORT,LONG):
        frame = frames[exposure]
        model = psf["width"](clean[exposure],frame[2],point,0)
        center = frame[2].pixel_to_world(*model["centroidXY"])
        raw, = photo["measure"](frame,center,(2.5,))
        if not raw["eligibleForPhotometricComparison"]:
            raise ValueError("Ineligible native aperture")
        fits[exposure] = (center, np.asarray(model["covarianceSkyArcsec2"]), raw["netFluxPerSecond"])
    if fits[LONG][0].separation(fits[SHORT][0]).arcsec > .5:
        raise ValueError("Centroid gap exceeds 0.5 arcsec")
    return fits


def paired_stamp(frame, center, covariance, target, mask, wing, gaussian, row):
    mask["SOURCE"] = center
    stamp = mask["load_short"](None,row,1,lambda _dir,_row:frame)
    smoothed,_ = wing["broaden"](stamp,target-covariance,gaussian["kernel"],center)
    return stamp,smoothed


def flux(stamp, support, idx):
    weights = stamp["weights"][idx+1]
    good = support & (weights>0)
    coverage = float(weights[good].sum()/weights.sum())
    if coverage < .995:
        raise ValueError(f"Aperture coverage {coverage:.6f} is below 0.995")
    value = float(weights[good]@stamp["intensity"][good])
    if value <= 0:
        raise ValueError("Nonpositive flux")
    return value,coverage


def matched_ratios(fits,frames,image_rows,target,mask,wing,gaussian):
    windows = {
        e:paired_stamp(frames[e],center,covariance,target,mask,wing,gaussian,image_rows[e])
        for e,(center,covariance,_) in fits.items()
    }
    outcomes = []
    for idx,radius in enumerate(RADII):
        try:
            values = {}
            for e,(native,broadened) in windows.items():
                support = native["valid"] & broadened["valid"]
                initial,coverage = flux(native,support,idx)
                smooth,_ = flux(broadened,support,idx)
                values[e] = initial,smooth,coverage
            a,b = values[SHORT],values[LONG]
            outcomes.append(dict(radiusArcsec=radius,nativeRatio=b[0]/a[0],commonPsfRatio=b[1]/a[1],
                                 supportShort=a[2],supportLong=b[2]))
        except ValueError as exc:
            outcomes.append(dict(radiusArcsec=radius,failure=str(exc)))
    return outcomes


def summarize(rows,field):
    v = [r[field] for r in rows]
    if not v:
        return dict(n=0)
    return dict(n=len(v),median=median(v),minimum=min(v),maximum=max(v),
                negative=sum(t<0 for t in v),withinFivePercent=sum(abs(t)<=.05 for t in v))


def run():
    source = NATIVE/"verifica.py"
    core = {"__file__":str(source),"__name__":"fixed_source"}
    exec(compile(checked(source,"nativeCode"),str(source),"exec"),core)
    photo,psf,calibration,mask,wing,gaussian = (core["program"](x) for x in
        ("photometry","psf","calibrationCode","mask","wing","gaussian"))
    frame_data = json.loads(checked(RECOVERED/"riscontro.json","recovered"))
    image_rows = {r["measurements"]["exposureNumber"]:r for r in frame_data["observations"] if r["version"]=="vx"}
    assert set(image_rows) == {SHORT,LONG}
    frames = {
        e:photo["prepare"](RECOVERED,dict(scienceDetector=r["scienceSubset"],fullMask=r["fullMask"],
                        detectorsContainingSource=[dict(actualFitsHduIndex=r["actualHduIndex"])]))
        for e,r in image_rows.items()
    }
    clean = {e:np.where(frame[1]==0,frame[0],np.nan) for e,frame in frames.items()}
    gaia = json.loads(checked(GAIA/"riscontro.json","gaia"))
    census = json.loads(checked(CENSUS/"riscontro.json","census"))
    assert gaia["sourceReportSha256"] == PINS["census"]
    selected = dict(calibration["candidates"](core["read"]("catalog")[1]))
    calibrators = census["calibrators"]
    known = {tuple(r["rawXY1Based"]):r for r in gaia["sources"]}
    entries,fit_map = {},{}
    for sid,cal in sorted(calibrators.items()):
        entries[sid] = dict(sourceId=sid,cohort=cal["cohort"])
        fit_map[sid] = fit_source(selected[sid],frames,clean,photo,psf)
        ratio = fit_map[sid][LONG][2] / fit_map[sid][SHORT][2]
        if not np.isclose(ratio,cal["ratio"],atol=1e-8,rtol=0):
            raise ValueError(f"Native calibrator does not replay: {sid}")
    held_overlap = []
    for row in census["candidates"]:
        identity = known[tuple(row["rawXY1Based"])]
        assert identity["uniqueGaiaMatch"]
        sid = identity["sourceId"]
        if sid in entries:
            if entries[sid]["cohort"] != "held":
                raise ValueError(f"Brightness test source is also used to train: {sid}")
            held_overlap.append(sid)
        entries[sid]=dict(sourceId=sid,cohort="bright",gaiaScreen=identity["passesCatalogIsolationScreen"],
                          nativeOriginal=row["relativeToFaintTraining"],peakFractionOfThreshold=row["peakFractionOfThreshold"])
        point = SkyCoord(*row["positionDeg"],unit="deg")
        fit_map[sid] = fit_source(point,frames,clean,photo,psf)
        ratio = fit_map[sid][LONG][2] / fit_map[sid][SHORT][2]
        if not np.isclose(ratio,row["ratio"],atol=1e-8,rtol=0):
            raise ValueError(f"Native brightness test source does not replay: {sid}")

    variance = max(float(np.linalg.eigvalsh(covariance)[-1])
                   for fits in fit_map.values() for _,covariance,_ in fits.values()) + .015
    target = np.eye(2)*variance
    for sid,entry in entries.items():
        try:
            entry["outcomes"] = matched_ratios(fit_map[sid],frames,image_rows,target,mask,wing,gaussian)
        except ValueError as exc:
            entry["outcomes"] = [dict(radiusArcsec=radius,failure=str(exc)) for radius in RADII]
    scales,rollup = {},{}
    for idx,radius in enumerate(RADII):
        good = [entry for entry in entries.values() if "failure" not in entry["outcomes"][idx]]
        training = [r["outcomes"][idx] for r in good if r["cohort"]=="training"]
        if len(training)<3:
            raise ValueError("Insufficient independent training stars at matched support")
        before,after = (median(r[key] for r in training) for key in ("nativeRatio","commonPsfRatio"))
        scales[str(radius)] = dict(training=len(training),native=before,commonPsf=after)
        for entry in good:
            terms = entry["outcomes"][idx]
            terms.update(nativeFractionalDifference=terms["nativeRatio"]/before-1,
                         commonPsfFractionalDifference=terms["commonPsfRatio"]/after-1)
        cohorts = {
            "held":[r["outcomes"][idx] for r in good if r["cohort"]=="held"],
            "bright":[r["outcomes"][idx] for r in good if r["cohort"]=="bright"],
            "gaiaScreened":[r["outcomes"][idx] for r in good if r.get("gaiaScreen")],
        }
        rollup[str(radius)] = {label:dict(native=summarize(rows,"nativeFractionalDifference"),
            commonPsf=summarize(rows,"commonPsfFractionalDifference")) for label,rows in cohorts.items()}
    return dict(schema="BKL046_SMP31_N6_SHARED_GAUSSIAN_PSF_V1",pins=PINS,
                exposures=[SHORT,LONG],processingVersion="vx",
                heldStarsOverlappingBrightnessTestExcludedFromHeldSummary=held_overlap,
                nativePhotometryReplayCount=len(fit_map),singleTargetFwhmArcsec=float(np.sqrt(8*np.log(2)*variance)),
                calibratorScalesFromIdenticalCoverageRule=scales,summary=rollup,sources=list(entries.values()),
                physicalPsfEqualityProven=False,stellarVariabilityDuringPosesMeasured=False,
                absoluteLinearityQualified=False,scientificClosure=False)


if __name__ == "__main__":
    result=run()
    with Path(sys.argv[2]).open("x", encoding="utf-8", newline="\n") as out:
        json.dump(result,out,indent=2,allow_nan=False)
        out.write("\n")
