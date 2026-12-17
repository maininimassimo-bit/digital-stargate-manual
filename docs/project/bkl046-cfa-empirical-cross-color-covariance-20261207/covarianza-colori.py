"""Evaluate empirical cross-color covariance in matched-scale CFA aperture photometry."""
from hashlib import sha256
import json
from pathlib import Path
import math
import statistics
import sys

EMPIRICAL_DRIVER = "ef20d80b5bd726db0ec7ee2a5dcd70fdb78eb6e7d3616bf9935a8ce7342f5681"
BIAS_REPORT = "08d6e11a9a800799982e963f8d8f5111e4f6379d1a4d6214ad185ec296b97b7d"
GAINS = (.25, 1., 4.)
SCALES = (1., 4., 16., 64., 256., 1024.)
MODES = ("directCfa", "strictBilinear")

def read(path, pin):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != pin:
        raise ValueError(f"{path.name}: pin differs")
    return raw

base, packages, dll, wfc, ztf, output = map(Path, sys.argv[1:])
driver = base/"BKL046-CFA-Debayer-Covarianza-Empirica-20261207"/"propaga.py"
code = read(driver,EMPIRICAL_DRIVER).decode("utf-8-sig")
env = {}
saved = sys.argv
try:
    sys.argv = [str(driver), *map(str,(base,packages,dll,wfc,ztf,output))]
    exec(compile(code[:code.index("\nmodels = calibrators()")],str(driver),"exec"),env)
finally:
    sys.argv = saved

g = env["geometry"]
np = env["np"]
side = env["SIZE"]
bias = json.loads(read(base/"BKL046-CFA-Debayer-Bias-Varianza-20261207"/"riscontro.json",BIAS_REPORT))
if bias["pins"]["covarianceReport"] != env["OP_REPORT"]:
    raise ValueError("Bias source has different covariance lineage")
truth = {ch:g["source_signal"](g["GX"].ravel(),g["GY"].ravel(),ch) for ch in "RGB"}

def dark_covariance(first, second, phases, covariances):
    var_a, var_b, cross = 0., 0., 0.
    for a,b,phase in zip(first.reshape(-1,side**2),second.reshape(-1,side**2),phases,strict=True):
        matrix = covariances[phase]
        var_a += float(a@matrix@a)
        var_b += float(b@matrix@b)
        cross += float(a@matrix@b)
    marginal = var_a+var_b
    full = marginal-2*cross
    if min(var_a,var_b,full,marginal) <= 0 or abs(cross)>math.sqrt(var_a*var_b)*(1+1e-12):
        raise ValueError("Invalid propagated color covariance")
    return {"fullVarianceAdu2":full,"noCrossColorVarianceAdu2":marginal,
            "crossCovarianceAdu2":cross,"crossCorrelation":cross/math.sqrt(var_a*var_b)}

def aperture_params(matrices, mask, ch):
    matrix, _, signal = matrices[ch]
    weight = matrix[mask].sum(axis=0)*g["ELECTRON_WEIGHTS"]
    wanted = truth[ch][mask].sum()*g["ELECTRON_WEIGHTS"]
    return weight,float(weight@signal-wanted),float((weight*weight)@signal)

def measure(reference, frames, models):
    points = []
    summary = {}
    for point in reference["points"]:
        exposures = g["geometry"](frames[0][0],frames,point["pixel"])
        phase = [(int(e[5][0]%2),int(e[4][0]%2)) for e in exposures]
        operators = {mode:{ch:g["normalized_operator"](exposures,"RGGB",ch,mode) for ch in "RGB"} for mode in MODES}
        metrics = {}
        for ch in "RB":
            color = ch+"-G"
            control = point["patterns"]["RGGB"][color]["params"]
            mask = g["APERTURE"] & np.logical_and.reduce([operators[mode][k][1] for mode in MODES for k in (ch,"G")])
            if mask.sum()<25:
                raise ValueError("Insufficient common two-channel aperture")
            outputs = {key:{} for key in models}
            for mode in MODES:
                first,bias_a,shot_a = aperture_params(operators[mode],mask,ch)
                second,bias_b,shot_b = aperture_params(operators[mode],mask,"G")
                if np.any(first*second):
                    raise ValueError("Shot-noise support should be disjoint")
                np.testing.assert_allclose([bias_a-bias_b,shot_a+shot_b,first@first+second@second],
                    [control[mode][field] for field in ("bias","shot","read")],atol=1e-12,rtol=1e-12)
                for key,(covariances,_) in models.items():
                    outputs[key][mode] = {**dark_covariance(first,second,phase,covariances),
                                         "bias":bias_a-bias_b,"shotCoefficient":shot_a+shot_b}
            metrics[color] = {"pixels":int(mask.sum()),"models":outputs}
        points.append({"pixel":point["pixel"],"colors":metrics})
    for color in ("R-G","B-G"):
        summary[color] = {}
        for key in models:
            rows = [p["colors"][color]["models"][key] for p in points]
            cov_summary = {mode:{metric:np.percentile([p[mode][metric] for p in rows],[10,50,90]).tolist()
                                for metric in ("crossCorrelation","crossCovarianceAdu2")} for mode in MODES}
            grid = {}
            for gain in GAINS:
                grid[str(gain)] = {}
                for scale in SCALES:
                    ratios = {}
                    for variance in ("fullVarianceAdu2","noCrossColorVarianceAdu2"):
                        cost = [{mode:r[mode]["bias"]**2*scale**2 + r[mode]["shotCoefficient"]*scale/gain+r[mode][variance]
                                 for mode in MODES} for r in rows]
                        ratios[variance] = [r["strictBilinear"]/r["directCfa"] for r in cost]
                    f,c = (ratios[k] for k in ("fullVarianceAdu2","noCrossColorVarianceAdu2"))
                    grid[str(gain)][str(scale)] = {"fullMedianRatio":statistics.median(f),
                                                   "withoutCrossColorMedianRatio":statistics.median(c),
                                                   "strictBetterFull":sum(x<1 for x in f),
                                                   "crossColorChangesPreference":sum((a<1)!=(b<1) for a,b in zip(f,c,strict=True))}
            summary[color][key] = {"covarianceP10P50P90":cov_summary,"gainScenarios":grid}
    return {"points":points,"summary":summary}

models = env["calibrators"]()
reference = {r["instrumentRegion"]:r for r in bias["groups"]}
groups = {}
for chip in (1,2):
    key = f"WFC3/UVIS{chip}"
    groups[key] = measure(reference[key],[g["wfc_frame"](ref,chip) for ref in g["wfc_ids"]],models)
key = "ZTF/Orion CCD8 q1"
groups[key] = measure(reference[key],[g["ztf_frame"](ref) for ref in g["ztf_ids"]],models)
if sum(len(item["points"]) for item in groups.values())!=42:
    raise ValueError("Changed geometry count")
report = {"schema":"BKL046_CFA_EMPIRICAL_CROSS_COLOR_COVARIANCE_V1",
          "pins":{"empiricalDriver":EMPIRICAL_DRIVER,"biasReport":BIAS_REPORT,"calibratorReport":env["CAL_REPORT"]},
          "gainHypothesesElectronsPerAdu":GAINS,"unitProfileScalesAdu":SCALES,
          "shotNoiseModeledIndependent":True,"gainMeasured":False,"magnitudeColors":False,
          "includesWithinColorDarkCovarianceInBothComparedModels":True,
          "groups":groups,"nativeExecutions":0,"scientificClosures":0}
with output.open("x", encoding="utf-8",newline="\n") as writer:
    writer.write(json.dumps(report,sort_keys=True,indent=2,allow_nan=False)+"\n")
