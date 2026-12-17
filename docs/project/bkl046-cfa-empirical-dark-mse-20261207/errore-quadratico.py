"""Combine previously verified aperture bias, modeled shot noise and measured dark covariance."""
from hashlib import sha256
import json
from pathlib import Path
import math
import statistics
import sys

BIAS_REPORT = "08d6e11a9a800799982e963f8d8f5111e4f6379d1a4d6214ad185ec296b97b7d"
DARK_REPORT = "1e7f427e76922f0d9bb852eb83f48dced472422c4aa6316f12bd40afcb756aec"
GAINS = (.25, 1., 4.)
SIGNALS = (1., 4., 16., 64., 256., 1024.)
MODES = ("directCfa", "strictBilinear")

def load(path, pin):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != pin:
        raise ValueError(f"{path.name}: pin differs")
    return json.loads(raw)

def ratio_at(params, signal, gain, variance):
    squared = {mode: row["bias"]**2 * signal**2 + row["shot"] * signal/gain + row[variance]
               for mode,row in params.items()}
    return squared["strictBilinear"]/squared["directCfa"]

def crossover(params, gain, variance):
    first, second = (params[mode] for mode in MODES)
    a = second["bias"]**2-first["bias"]**2
    b = (second["shot"]-first["shot"])/gain
    c = second[variance]-first[variance]
    discriminant = b*b-4*a*c
    if a == 0:
        roots = [-c/b] if b else []
    elif discriminant < 0:
        roots = []
    else:
        q = -.5*(b+math.copysign(math.sqrt(discriminant),b))
        roots = [q/a,c/q] if q else [0.]
    positive = sorted({r for r in roots if r > 0})
    for r in positive:
        if not math.isclose(ratio_at(params,r,gain,variance),1,rel_tol=1e-10):
            raise ValueError("MSE crossover fails round trip")
    return positive

def bind(bias, dark):
    if bias["pins"]["covarianceReport"] != dark["pins"]["operatorReport"]:
        raise ValueError("Different covariance operator ancestry")
    if dark["includesSourceShotNoise"] or not dark["assumesIndependentExposures"]:
        raise ValueError("Unexpected dark-noise scope")
    persisted = {g["instrumentRegion"]:g for g in bias["groups"]}
    groups = {}
    for region, case in dark["groups"].items():
        points = []
        for b,d in zip(persisted[region]["points"],case["points"],strict=True):
            if b["pixel"] != d["pixel"]:
                raise ValueError("Mismatched geometry")
            detect = {}
            for channel, regimes in d["channels"].items():
                stats = b["patterns"]["RGGB"][channel]
                control = stats["params"]
                for key,signal in zip(stats["expectedMse"],map(float,stats["expectedMse"]),strict=True):
                    for mode,row in control.items():
                        expected = row["bias"]**2 * signal**2 + row["shot"]*signal + 25*row["read"]
                        if not math.isclose(expected, stats["expectedMse"][key][mode], rel_tol=1e-12):
                            raise ValueError("Former MSE does not reproduce")
                detect[channel] = {model:{mode:dict(bias=control[mode]["bias"], shot=control[mode]["shot"],
                    full=row[mode]["fullVarianceAdu2"], inputDiagonal=row[mode]["inputDiagonalVarianceAdu2"])
                    for mode in MODES} for model,row in regimes.items()}
            points.append({"pixel":b["pixel"], "params":detect})
        groups[region] = points
    return groups

def evaluate(groups):
    summaries = {}
    for region, points in groups.items():
        first = points[0]["params"]
        by_model = {}
        for model in first["R"]:
            by_channel = {}
            for ch in first:
                values = [point["params"][ch][model] for point in points]
                by_gain = {}
                for gain in GAINS:
                    by_signal = {}
                    for intensity in SIGNALS:
                        full = [ratio_at(row,intensity,gain,"full") for row in values]
                        diag = [ratio_at(row,intensity,gain,"inputDiagonal") for row in values]
                        by_signal[str(intensity)] = {"fullMedianRatio":statistics.median(full),
                                                    "diagonalMedianRatio":statistics.median(diag),
                                                    "fullStrictBetter":sum(r < 1 for r in full),
                                                    "diagonalStrictBetter":sum(r < 1 for r in diag),
                                                    "covarianceChangesPreference":sum((a < 1)!=(b < 1) for a,b in zip(full,diag,strict=True))}
                    roots = {kind:[crossover(v,gain,kind) for v in values] for kind in ("full","inputDiagonal")}
                    by_gain[str(gain)] = {"scaleResults":by_signal,
                                         "positiveCrossoversBySiteAdu":roots,
                                         "noPositiveCrossoverByModel":{kind:sum(not v for v in values)
                                                                      for kind,values in roots.items()}}
                by_channel[ch] = by_gain
            by_model[model] = by_channel
        summaries[region] = by_model
    return summaries

b,d,out = map(Path,sys.argv[1:])
bias,dark = load(b,BIAS_REPORT),load(d,DARK_REPORT)
if bias["nativeExecutions"] != 0 or dark["nativeExecutions"] != 0:
    raise ValueError("Source scope differs")
groups = bind(bias,dark)
if sum(map(len,groups.values())) != 42:
    raise ValueError("Changed geometry count")
report = {"schema":"BKL046_CFA_EMPIRICAL_DARK_BIAS_VARIANCE_TRADEOFF_V1",
          "pins":{"bias":BIAS_REPORT,"dark":DARK_REPORT},
          "gainHypothesesElectronsPerAdu":GAINS, "unitProfileScaleAdu":SIGNALS,
          "sourceShotNoiseIndependentModeled":True, "gainMeasured":False,
          "crossChannelCovarianceExamined":False, "scientificClosures":0, "nativeExecutions":0,
          "params":groups,"summary":evaluate(groups)}
with out.open("x", encoding="utf-8",newline="\n") as writer:
    writer.write(json.dumps(report,sort_keys=True,indent=2,allow_nan=False)+"\n")
