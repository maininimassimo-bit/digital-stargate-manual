"""Compare bright SMP31 controls and faint held stars at the same target PSF."""
from hashlib import sha256
import json
from pathlib import Path
import sys

from astropy.coordinates import SkyCoord
import numpy as np


ROOT = Path(__file__).parent.parent
REPEAT = ROOT / "BKL046-DeMCELS-SMP31-controlli-luminosi-ripetizione-PSF-20261206"
SCRIPT_SHA = "990b4e2ca25db0f07dca74763e5bb76913d93012d359019d789a26a86f1e3521"
REPORT_SHA = "fb76edea20bd517dd816adb04e8f779db013e405bdd96f2ea8b6df8b9e36226e"
RADII = (2.5, 3.5)


def checked(path, expected):
    payload = path.read_bytes()
    if sha256(payload).hexdigest() != expected:
        raise ValueError(f"{path.name}: fingerprint differs")
    return payload


def load_previous():
    script = REPEAT / "verifica.py"
    previous = {"__file__": str(script), "__name__": "pinned_repeat"}
    exec(compile(checked(script, SCRIPT_SHA), str(script), "exec"), previous)
    return previous, json.loads(checked(REPEAT / "riscontro.json", REPORT_SHA))


def measure(frame, row, points, photo, psf, mask):
    image, dq, wcs, _ = frame
    masked = np.where(dq == 0, image, np.nan)
    results, rejected = {}, {}
    for sid, position in points.items():
        try:
            model = psf["width"](masked, wcs, position, 0)
            center = wcs.pixel_to_world(*model["centroidXY"])
            if center.separation(position).arcsec > 0.5:
                raise ValueError("Centroid shifts more than 0.5 arcsec from input")
            native = photo["measure"](frame, center, RADII)
            if not all(r["eligibleForPhotometricComparison"] for r in native):
                raise ValueError("Native aperture eligibility")
            mask["SOURCE"] = center
            stamp = mask["load_short"](None, row, 1, lambda _d, _r: frame)
            cov = np.asarray(model["covarianceSkyArcsec2"])
            eig = np.linalg.eigvalsh(cov)
            if not np.all(np.isfinite(eig)) or eig[0] <= 0:
                raise ValueError("Invalid local PSF covariance")
            results[sid] = stamp, cov, center, float(eig[-1])
        except ValueError as exc:
            rejected[sid] = str(exc)
    return results, rejected


def ratio(a, b, target, broaden, kernel, aperture, index):
    src, dst = (broaden(stamp, target - cov, kernel, center)[0]
                for stamp, cov, center, _ in (a, b))
    left, right = aperture(src, index), aperture(dst, index)
    if min(left, right) <= 0:
        raise ValueError("Nonpositive flux in common PSF aperture")
    return right / left


def run():
    old, report = load_previous()
    core = old["sources"]()
    photo, psf, mask, wing, gauss, calcode = (core["program"](x) for x in
        ("photometry", "psf", "mask", "wing", "gaussian", "calibrationCode"))
    cat = json.loads(old["checked"](old["CAT"], old["CAT_SHA"]))
    observed = json.loads(old["checked"](old["BRIGHT"], old["BRIGHT_SHA"]))
    candidate = {tuple(r["rawXY1Based"]): r for r in observed["candidates"] if r.get("detectedInBothPoses")}
    bright = {s["dr4"]["sourceId"]: SkyCoord(*candidate[tuple(s["rawXY1Based"])]["skyDegrees"], unit="deg")
              for s in cat["sources"] if s["dr4"]["photVariableFlag"] == "NON_VARIABLE"}
    points = dict(calcode["candidates"](core["read"]("catalog")[1]))
    cal = json.loads(core["read"]("calibration")[1])
    train, held = set(cal["trainingSourceIds"]), set(cal["holdoutSourceIds"])
    assert not train & held and not set(points) & set(bright)
    assert set(points) == train | held and (len(train), len(held), len(bright)) == (15, 15, 2)
    points.update(bright)
    proxy = core["C"]
    refs = sorted({c["short"] for c in report["cases"]})
    assert len(refs) == 6 and {c["long"] for c in report["cases"]} == {proxy}
    rows = {r["observation"]: r for r in json.loads(core["read"]("detectors")[1])["observations"]}
    cache, excluded = {}, {}
    for name in (proxy, *refs):
        frame = photo["prepare"](core["DETECTORS"], rows[name])
        cache[name], excluded[name] = measure(frame, rows[name], points, photo, psf, mask)
        del frame
    pairs = []
    for short in refs:
        left, right = cache[short], cache[proxy]
        shared = sorted(s for s in left.keys() & right.keys() if left[s][2].separation(right[s][2]).arcsec <= 0.5)
        offset_rejected = sorted((left.keys() & right.keys()) - set(shared))
        variance = max(max(left[s][3], right[s][3]) for s in shared) + 0.015
        target = variance * np.eye(2)
        for index, radius in enumerate(RADII):
            ratios, aperture_rejected = {}, {}
            for sid in shared:
                try:
                    ratios[sid] = ratio(left[sid], right[sid], target, wing["broaden"],
                                        gauss["kernel"], old["aperture"], index)
                except ValueError as exc:
                    aperture_rejected[sid] = str(exc)
            t = {s: v for s, v in ratios.items() if s in train}
            h = {s: v for s, v in ratios.items() if s in held}
            detail = dict(short=short, radiusArcsec=radius, commonFwhmArcsec=float(np.sqrt(8*np.log(2)*variance)),
                          offsetRejected=offset_rejected, apertureRejected=aperture_rejected,
                          trainingRatios=t, heldRatios=h)
            if min(len(t), len(h)) < 3:
                pairs.append(detail | {"failure": "Fewer than three training or holdout stars"})
                continue
            scale = float(np.median(list(t.values())))
            median_held = float(np.median(list(h.values())))
            controls = {}
            for sid in sorted(bright):
                if sid in ratios:
                    observation = ratios[sid]
                    controls[sid] = dict(
                        normalizedByTraining=observation/scale-1,
                        differentialToHeldMedian=observation/median_held-1,
                        heldBelow=sum(v < observation for v in h.values()),
                        heldAbove=sum(v > observation for v in h.values()),
                    )
            pairs.append(detail | dict(scale=scale, heldMedianNormalized=median_held/scale-1, bright=controls))
    return dict(schema="BKL046_SMP31_SHARED_PSF_HELD_STAR_COMPARISON_V1",
                priorBrightComparisonSha256=REPORT_SHA, sameLongExposure=proxy,
                PSFCommonAcrossSourcesWithinEachPosePair=True, scalesFittedOnMatchedTrainingApertures=True,
                brighterStarsUsedInFit=False, repeatedShortsAreIndependentLongReplicates=False,
                absoluteLinearityQualified=False, scientificClosure=False,
                excludedByExposure=excluded, pairs=pairs)


if __name__ == "__main__":
    result = run()
    with Path(sys.argv[1]).open("x", encoding="utf-8", newline="\n") as out:
        json.dump(result, out, indent=2, allow_nan=False)
        out.write("\n")

