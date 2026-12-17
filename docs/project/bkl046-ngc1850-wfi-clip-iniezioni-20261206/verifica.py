"""Check the frozen target aperture against the mask and signed Poisson tails."""
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import runpy
import sys

import numpy as np

PRIOR = "BKL046-NGC1850-WFI-rumore-fotonico-iniezioni-20261206"
GAINS = "BKL046-NGC1850-WFI-guadagno-calibrazioni-20261206"
PINS = {
    "verifica.py": "c5fddf83de72481710bc4e789f3b20194e9e24b0d1d79be2b31b4a68ce794ea5",
    "riscontro-iniezioni.json": "16d8ef07b50ddb4fe754100757857a6c9b716c756513cc0e4c406d4593dc8e8d",
}


def pinned(path, digest):
    data = path.read_bytes()
    if sha256(data).hexdigest() != digest:
        raise ValueError(f"{path.name}: pin differs")
    return data


def coefficients(stamps, fit, wx, wy, shift, degree):
    components = []
    norm = 0.0
    for x, y, data, offsets, sigma, _ in stamps:
        templates = np.column_stack([fit.gaussian(x, y, dx+shift, dy, wx, wy)
                                     for dx, dy in offsets])
        signal = templates[:, 0]
        nuisance = np.column_stack((fit.background(x, y, degree), templates[:, 1:]))
        w = fit.project(nuisance, signal) / sigma**2
        norm += float(w @ signal)
        components.append((w, signal, data))
    return [(w/norm, t, data) for w, t, data in components]


def signed_log_tail(rate, scale, margin):
    """Use any evaluated t >= 0 as a valid exponential bound."""
    if margin <= 0:
        return 0.0
    variance = float(rate @ (scale*scale))
    t = min(margin / variance, 300 / max(abs(scale)))
    best = 0.0
    for _ in range(40):
        v = t * scale
        value = float(rate @ (np.expm1(v)-v)) - t * margin
        best = min(best, value)
        if value <= -100:
            break
        t *= 0.5
    return best


def clip_log_union(rate, limit):
    """Bound the union of per-pixel Poisson upper tails."""
    if np.any(limit <= rate):
        return 0.0
    selected = rate > 0
    count, mean = limit[selected], rate[selected]
    logs = count * (1 + np.log(mean/count)) - mean
    peak = float(logs.max())
    return float(min(0, peak + np.log(np.exp(logs-peak).sum())))


def main(root, output):
    prior = root/PRIOR/"verifica.py"
    pinned(prior, PINS["verifica.py"])
    mod = runpy.run_path(str(prior))
    controls = root/"BKL046-NGC1850-WFI-controlli-fit-617-20261205"
    joint = root/"BKL046-NGC1850-WFI-fit-congiunto-617-20261205"
    source = root/"BKL046-NGC1850-WFI-Garrido-20261205"
    plan = json.loads(pinned(controls/"piano-controlli.json", mod["PINS"]["piano-controlli.json"]))
    earlier = json.loads(pinned(controls/"riscontro.json", mod["PINS"]["riscontro.json"]))
    code = controls/"controlli.py"
    pinned(code, mod["PINS"]["controlli.py"])
    aperture = runpy.run_path(str(code))
    fit = aperture["fit_module"](joint/"fit.py", plan["fitCodeSha256"])
    model = json.loads(pinned(joint/"piano.json", plan["fitPlanSha256"]))
    trace = json.loads(pinned(source/"riscontro-traccia-locale.json", model["traceSha256"]))
    geometry = json.loads(pinned(source/"riscontro-geometria-wfi.json", model["geometrySha256"]))
    crowd_path = root/"BKL046-NGC1850-WFI-affollamento-617-20261205/riscontro.json"
    crowd = json.loads(pinned(crowd_path, model["crowdingSha256"]))
    by_id = lambda rows: {row["id"]: row for row in rows["frames"]}
    stamps = []
    for path, pose in zip(aperture["PLATES"], trace["poses"], strict=True):
        plate = json.loads(pinned(source/path, pose["plateSha256"]))
        identifier = pose["id"]
        target, = aperture["pose_stamps"](fit, source, pose, by_id(geometry)[identifier],
                                         by_id(crowd)[identifier], plate["registration"],
                                         np.zeros((1, 2)), model)
        stamps.append(target)
    measured = json.loads(pinned(root/GAINS/"riscontro-iniezioni.json",
                                 PINS["riscontro-iniezioni.json"]))
    rows = []
    for case_number, case in enumerate(earlier["cases"]):
        parts = coefficients(stamps, fit, model["dispersionFwhm"], case["crossFwhm"],
                             case["dispersionShift"], case["backgroundDegree"])
        amplitude = sum(float(w @ data) for w, _, data in parts)
        np.testing.assert_allclose(amplitude, case["targetADU"], rtol=0, atol=1e-6)
        np.testing.assert_allclose(sum(float(w @ t) for w,t,_ in parts), 1, rtol=0, atol=1e-11)
        threshold = max(0, *case["controlsADU"])
        for scenario, gains in enumerate(measured["poseGainQuartileScenariosElectronPerADU"]):
            baseline = np.concatenate([data for _,_,data in parts])
            scale = np.concatenate([-w/g for (w,_,_),g in zip(parts,gains,strict=True)])
            rate_per_adu = np.concatenate([t*g for (_,t,_),g in zip(parts,gains,strict=True)])
            gain_per_pixel = np.concatenate([np.full(len(data),g)
                                              for (_,_,data),g in zip(parts,gains,strict=True)])
            headroom = model["saturationAdU"] - baseline
            pixel_limit = np.ceil(headroom * gain_per_pixel - 1e-9)
            for level in mod["LEVELS"]:
                rate = level*rate_per_adu
                variance = float(rate @ (scale*scale))
                margin = amplitude+level-threshold
                positive = max(0.0, margin)
                cantelli = positive**2/(variance+positive**2)
                signed = signed_log_tail(rate,scale,margin)
                clip = clip_log_union(rate,pixel_limit)
                cantelli_failure = -np.log1p(positive**2/variance)
                combined = min(0.0, np.logaddexp(min(signed,cantelli_failure),clip))
                lower = -np.expm1(combined)
                rows.append(dict(case=case_number, gainScenario=scenario, levelADU=level,
                                 signedFailureLogBound=signed, maskCrossingLogUnionBound=clip,
                                 cantelliLowerBound=cantelli, combinedFailureLogBound=float(combined),
                                 detectionAndMaskStabilityLowerBound=float(lower),
                                 minimumMeanHeadroomADU=float(min(headroom-rate/gain_per_pixel))))
    summary = {}
    for level in mod["LEVELS"]:
        selected = [row for row in rows if row["levelADU"]==level]
        assert len(selected)==54
        lower = [r["detectionAndMaskStabilityLowerBound"] for r in selected]
        summary[str(level)] = dict(scenarios=len(selected), atLeast95=sum(1 for r in selected if r["combinedFailureLogBound"]<=np.log(.05)),
                                   lowerBoundRange=[min(lower),max(lower)],
                                   worstCombinedFailureLogBound=max(r["combinedFailureLogBound"] for r in selected),
                                   worstMaskCrossingLogBound=max(r["maskCrossingLogUnionBound"] for r in selected),
                                   minimumMeanHeadroomADU=min(r["minimumMeanHeadroomADU"] for r in selected))
    result = dict(schema="BKL046_WFI_SIGNED_POISSON_AND_FROZEN_MASK_SENSITIVITY_V1",
                  archivedInputPins=PINS, maskCutAdU=model["saturationAdU"],
                  physicalNonlinearityQualified=False, independentSpectrumQualified=False,
                  scope="fixed target template, nuisance basis, weights and control threshold",
                  includedPixelsByPose=[len(s[2]) for s in stamps],
                  maskedPixelsByPose=[s[-1] for s in stamps], summary=summary, scenarios=rows)
    encoded = json.dumps(result, indent=2, allow_nan=False)+"\n"
    with output.open("x", encoding="utf-8", newline="\n") as f:
        f.write(encoded)


if __name__=="__main__":
    main(*map(Path,sys.argv[1:]))
