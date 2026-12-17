"""Bound the effect of added photon noise on frozen WFI signal injections."""
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import runpy
import sys

from astropy.io import fits
import numpy as np

PINS = {
    "controlli.py": "295bef03a25ca1a73738cc6dc4c38a6002f21d77c1be54b12c62ef62b2a85467",
    "piano-controlli.json": "18180a25f45fe1fc208978c34fd2b44bb749bfc484f5bb89666a781a2dcffae6",
    "riscontro.json": "bd90335345daff74b6320bc444e017229407f9f30a511124f6a9ecd3f54e3844",
}
GAINS = (
    (1.5, 1.5, 1.5, 1.5),
    (2.0, 1.0/.45, 1.0/.45, 1.0/.45),
    (2.5, 2.5, 2.5, 2.5),
)
LEVELS = (2048, 4096, 8192, 16384, 32768)


def pinned(path, digest):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != digest:
        raise ValueError(f"{path.name}: pin differs")
    return raw


def estimator(stamps, fit, wx, wy, shift, degree):
    components = []
    norm = 0
    for x, y, data, offsets, sigma, _ in stamps:
        templates = np.column_stack([fit.gaussian(x, y, dx+shift, dy, wx, wy)
                                     for dx,dy in offsets])
        template = templates[:, 0]
        nuisance = np.column_stack((fit.background(x, y, degree), templates[:, 1:]))
        residual = fit.project(nuisance, template)
        weighted = residual / sigma**2
        norm += float(weighted @ template)
        components.append((weighted, template, data))
    coefficients = [(weighted/norm, template, data) for weighted, template, data in components]
    assert abs(sum(float(w @ t) for w,t,_ in coefficients) - 1) < 1e-11
    amplitude = sum(float(w @ data) for w,_,data in coefficients)
    unscaled_variances = np.array([float((w*w) @ t) for w,t,_ in coefficients])
    return amplitude, unscaled_variances


def lower_probability(amplitude, variances, level, gain, thresholds):
    delta = amplitude + level - thresholds
    variance = level * (variances @ (1 / np.array(gain)))
    positive = np.maximum(0, delta)
    return positive**2 / (positive**2 + variance)


def main(root, output):
    controls = root / "BKL046-NGC1850-WFI-controlli-fit-617-20261205"
    joint = root / "BKL046-NGC1850-WFI-fit-congiunto-617-20261205"
    source = root / "BKL046-NGC1850-WFI-Garrido-20261205"
    crowd_file = root / "BKL046-NGC1850-WFI-affollamento-617-20261205/riscontro.json"
    code = controls / "controlli.py"
    pinned(code, PINS["controlli.py"])
    mod = runpy.run_path(str(code))
    plan = json.loads(pinned(controls/"piano-controlli.json", PINS["piano-controlli.json"]))
    earlier = json.loads(pinned(controls/"riscontro.json", PINS["riscontro.json"]))
    fit = mod["fit_module"](joint/"fit.py", plan["fitCodeSha256"])
    model = json.loads(pinned(joint/"piano.json", plan["fitPlanSha256"]))
    trace = json.loads(pinned(source/"riscontro-traccia-locale.json", model["traceSha256"]))
    geometry = json.loads(pinned(source/"riscontro-geometria-wfi.json", model["geometrySha256"]))
    crowd = json.loads(pinned(crowd_file, model["crowdingSha256"]))
    geometry_by_id = {r["id"]:r for r in geometry["frames"]}
    crowd_by_id = {r["id"]:r for r in crowd["frames"]}
    points = [(0,0)] + [p for p in product(plan["skyGridIntegerOffsets"], repeat=2) if p != (0,0)]
    sky = np.array(points)*plan["gridStepArcsec"]
    assert earlier["controlEastNorthArcsec"] == sky[1:].tolist()
    by_pose, reported_header = [], []
    for path, pose in zip(mod["PLATES"], trace["poses"], strict=True):
        plate = json.loads(pinned(source/path, pose["plateSha256"]))
        identifier = pose["id"]
        by_pose.append(mod["pose_stamps"](fit, source, pose, geometry_by_id[identifier],
                                         crowd_by_id[identifier], plate["registration"], sky, model))
        with fits.open(source/(identifier.replace(":","-")+".fits"), memmap=True) as images:
            reported_header.append(images[pose["chip"]].header["ESO DET OUT1 GAIN"])
    assert reported_header == [0, .45, .45, .45]
    cases = []
    for case in earlier["cases"]:
        measured = [estimator(stamps, fit, model["dispersionFwhm"], case["crossFwhm"],
                              case["dispersionShift"], case["backgroundDegree"])
                    for stamps in zip(*by_pose, strict=True)]
        amplitudes = np.array([a for a,_ in measured])
        supplied = np.array([case["targetADU"], *case["controlsADU"]])
        np.testing.assert_allclose(amplitudes, supplied, rtol=0, atol=1e-6)
        variances = np.stack([v for _,v in measured])
        controls_only = supplied[1:].tolist()
        thresholds = [max(0,*controls_only)] + [
            max(0,*controls_only[:i],*controls_only[i+1:]) for i in range(len(controls_only))]
        results = []
        for gain in GAINS:
            for level in LEVELS:
                probs = lower_probability(amplitudes, variances, level, gain, np.array(thresholds))
                results.append(dict(inverseGainElectronPerADU=gain, injectedADU=level,
                                    targetProbabilityLowerBound=float(probs[0]),
                                    controlsWithBoundAbove95=int(np.count_nonzero(probs[1:]>=.95))))
        cases.append(dict(crossFwhm=case["crossFwhm"], dispersionShift=case["dispersionShift"],
                          backgroundDegree=case["backgroundDegree"], earlierAmplitudesReplayed=49,
                          levels=results))
    result = dict(schema="BKL046_NGC1850_WFI_ADDED_POISSON_SENSITIVITY_V1",
                  archivedHeaderGainValues=reported_header, captureSpecificGainQualified=False,
                  scope="conditional Cantelli bounds for independent added template photons",
                  masksAndBackgroundFixed=True, physicalUpperLimitQualified=False,
                  independentSpectrumQualified=False, cases=cases)
    with output.open("x", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(result, indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
