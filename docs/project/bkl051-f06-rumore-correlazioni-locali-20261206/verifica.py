"""Measure whether pixel-lag and block-sum variance match an independent-noise model."""
from hashlib import sha256
import json
from pathlib import Path, PureWindowsPath
import runpy
from statistics import median
import sys

AXES_SHA = "80d218df02c905bb1bcdea41118c1d153b251f913cdca9d8d163746f43f1b2e0"
READER_SHA = "15899b4e72417c2b2a4fd192328e99d8e9aa9b55fbbe61bbc1a447974f603754"
LAGS = [(0,i) for i in (1,2,4,8,16)] + [(i,0) for i in (1,2,4,8,16)] + [(1,1),(2,2)]
BLOCKS = (2,4,8,16)


def checked(path, expected):
    data = path.read_bytes()
    if sha256(data).hexdigest() != expected:
        raise ValueError(f"{path.name}: fingerprint differs")
    return data


def spatial(np, residual, expected_variance):
    h,w = residual.shape
    sample_var = float(np.var(residual,ddof=1))
    if not np.isclose(sample_var,expected_variance,rtol=2e-12,atol=1e-10):
        raise ValueError("Interaction variance does not reproduce")
    pop_var = sample_var*(h*w-1)/(h*w)
    correlations = {}
    for dy,dx in LAGS:
        x = residual[:h-dy,:w-dx]
        y = residual[dy:,dx:]
        observed = float(np.mean(x*y)/pop_var)
        white = (-1/(h-1) if dy else 1)*(-1/(w-1) if dx else 1)
        correlations[f"{dy},{dx}"] = {"observed":observed,"projectedIidReference":white,
                                      "excess":observed-white,"pixelPairs":x.size}
    blocks = {}
    for side in BLOCKS:
        for origin in (0, side//2):
            nr,nc = (h-origin)//side,(w-origin)//side
            span = residual[origin:origin+nr*side,origin:origin+nc*side]
            totals = span.reshape(nr,side,nc,side).sum(axis=(1,3))
            empirical = float(np.var(totals,ddof=1))/(side*side*sample_var)
            # Writing an IID array through the same row/column projection induces
            # covariance even in an independent detector. Correct for both that and
            # subtraction of the mean of the particular block sums used below.
            d = (side-side*side/h)*(side-side*side/w)
            avg = (side/nr-side*side/h)*(side/nc-side*side/w)
            iid_var = nr*nc/(nr*nc-1)*(d-avg)
            iid_pixel_var = (h-1)*(w-1)/(h*w-1)
            projected_reference = iid_var/(side*side*iid_pixel_var)
            blocks[f"{side},{origin}"] = {"blockCount":totals.size,"rawFactor":empirical,
                "projectedIidReference":projected_reference,"normalizedVarianceFactor":empirical/projected_reference}
    return {"interactionVariance":sample_var,"lag":correlations,"blocks":blocks}


def interval(values):
    return [min(values),median(values),max(values)]


def main(root,output):
    prior = json.loads(checked(root/"BKL051-F06-rumore-componenti-assi-20261206/riscontro.json", AXES_SHA))
    r = root/"BKL051-F06-deriva-flat-M51-20261204/verifica.py"
    checked(r,READER_SHA)
    u = runpy.run_path(str(r))
    material = json.loads(u["pinned"](u["MATERIAL"]/"material.json",u["MATERIAL_SHA"]))
    contract = u["bound_json"](material["calibrationContract"])
    refs = {r["inputRef"]:r for r in contract["snapshot"]["rows"]}
    sys.path.insert(0,str(u["RUNTIME"]))
    import numpy as np
    prefix = PureWindowsPath("K:/DigitalStarGate/BKL051/work")
    files = {}

    def image(ref):
        info = refs[ref]
        if ref in files or info["sha256"] != prior["flatFileSha256"][ref]:
            raise ValueError("Pair disjointness or frame fingerprint differs")
        relative = PureWindowsPath(info["path"]).relative_to(prefix)
        if ".." in relative.parts:
            raise ValueError("Frame path escapes the archived work root")
        files[ref] = info["sha256"]
        return u["pixels"](np,info,dict(info,path=root.joinpath(*relative.parts)))

    details = []
    for band in prior["filterStatistics"]:
        series = []
        for group in band["byDate"]:
            cases = []
            for pair in group["pairs"]:
                src,dst = pair["inputRefs"]
                left,right = image(src),image(dst)
                residual = left.astype(np.float64)-pair["q"]*right
                residual -= float(residual.mean())
                row,column = residual.mean(axis=1),residual.mean(axis=0)
                residual -= row[:,None]+column
                cases.append({"inputRefs":[src,dst],"shape":list(residual.shape),
                              **spatial(np,residual,pair["varianceADU2"]["interaction"])})
            series.append({"date":group["date"],"exposureSeconds":group["exposureSeconds"],"cases":cases,
                           "lagExcessRange":{k:interval([r["lag"][k]["excess"] for r in cases])
                                             for k in cases[0]["lag"]},
                           "normalizedBlockVarianceRange":{k:interval([
                               r["blocks"][k]["normalizedVarianceFactor"] for r in cases]) for k in cases[0]["blocks"]}})
        details.append({"filter":band["filter"],"groups":series})
    if len(files) != 56 or files != prior["flatFileSha256"]:
        raise ValueError("Archived pairs differ")
    result = {"schema":"BKL051_F06_FLAT_LOCAL_COVARIANCE_V1","axesReportSha256":AXES_SHA,
              "headerReaderSha256":READER_SHA,"verifiedFileCount":len(files),"pairCount":28,
              "method":"Scaled differences, centered with full row and column means removed",
              "whiteReferenceAccountsForProjection":True,"pairsAreHistoricalOnly":True,
              "matchDarksUsed":False,"physicalGainQualified":False,"canonicalAdmission":False,"filters":details}
    with output.open("x", encoding="utf-8", newline="\n") as f:
        json.dump(result,f,indent=2,allow_nan=False)
        f.write("\n")


if __name__ == "__main__":
    main(*map(Path,sys.argv[1:]))