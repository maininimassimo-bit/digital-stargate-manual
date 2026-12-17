"""Propagate measured dark-frame covariance through the two frozen CFA operators."""
from hashlib import sha256
import json
from pathlib import Path
import sys

CAL_DRIVER = "38fe7eb08bdc1cab60861bd7da6379335ded51249a5395b22b4f40c2521acc4f"
CAL_REPORT = "4f7852305babaae0cec73635767c09a449c20170b65891bea0d95dc183d8577d"
OP_DRIVER = "555209b3dcb5487f0363581d548a11750bc4b9bcdcef467e08bfeae01bf31f3d"
OP_REPORT = "1e5f1c6ff923410d783ae5b81a2b78348112e14e546e51998778bce689f05b8a"

def read(path, expected):
    value = path.read_bytes()
    if sha256(value).hexdigest() != expected:
        raise ValueError(f"{path.name}: pin differs")
    return value

base, packages, dll, wfc, ztf, output = map(Path, sys.argv[1:])
cal = base/"BKL046-CFA-Calibratori-Covarianza-Nativa-20261207"
operator = base/"BKL046-CFA-Debayer-Covarianza-20261207"
calibration = {}
geometry = {}

def setup(path, expected, boundary, argv, env):
    code = read(path, expected).decode("utf-8-sig")
    previous = sys.argv
    try:
        sys.argv = [str(path), *map(str, argv)]
        exec(compile(code[:code.index(boundary)], str(path), "exec"), env)
    finally:
        sys.argv = previous

setup(cal/"covarianza-calibratori.py", CAL_DRIVER, '\np = checked(',
      (base, packages, dll, output), calibration)
setup(operator/"covarianza-cfa.py", OP_DRIVER, '\ngroups=[]',
      (wfc, ztf, base/"BKL046-CFA-Dither-Fasi-WFC3-ZTF-20261207"/"riscontro.json",
       base/"BKL046-CFA-Bayer-Copertura-Geometrie-20261207"/"riscontro.json",
       base/"BKL046-CFA-Debayer-Ordine-Geometrie-20261207"/"riscontro.json"), geometry)
prior_cal = json.loads(read(cal/"riscontro.json", CAL_REPORT))
prior_op = json.loads(read(operator/"riscontro.json", OP_REPORT))
np = calibration["np"]
SIZE = geometry["SIDE"]
STRIDE = SIZE+1
if SIZE != 13 or STRIDE%2:
    raise ValueError("Unexpected patch geometry")

def empirical(stack, names, expected):
    observed = [names[i:i+2] for i in range(0,len(names)-1,2)]
    if observed != [row["members"] for row in expected["pairs"]]:
        raise ValueError("Calibration pairs differ")
    tiles = np.asarray(stack)
    values = {(iy,ix):[] for iy in range(2) for ix in range(2)}
    for i in range(0,len(names)-1,2):
        typical = np.median(np.delete(tiles,[i,i+1],axis=0),axis=0)
        data = (tiles[i]-tiles[i+1])/np.sqrt(2.)
        for raw, control in zip(data, typical, strict=True):
            valid = np.ones_like(raw,dtype=bool)
            for y in range(2):
                for x in range(2):
                    cut = np.s_[y::2,x::2]
                    midpoint = np.median(control[cut])
                    threshold = max(calibration["MASK_MIN"],10*1.4826*np.median(np.abs(control[cut]-midpoint)))
                    valid[cut] = np.abs(control[cut]-midpoint) <= threshold
                    raw[cut] -= np.median(raw[cut][valid[cut]])
            for y in range(0,raw.shape[0]-STRIDE+1,STRIDE):
                for x in range(0,raw.shape[1]-STRIDE+1,STRIDE):
                    for iy,ix in values:
                        patch = np.s_[y+iy:y+iy+SIZE,x+ix:x+ix+SIZE]
                        if valid[patch].all():
                            values[iy,ix].append(raw[patch].ravel())
    covariances, counts = {}, {}
    for parity, sample in values.items():
        if len(sample) < 400:
            raise ValueError("Too few complete held-out calibration patches")
        vectors = np.asarray(sample)
        centered = vectors-vectors.mean(axis=0)
        cov = centered.T@centered/(len(centered)-1)
        if not np.all(np.diag(cov)>0):
            raise ValueError("Empirical covariance has invalid diagonal")
        covariances[parity] = cov
        counts["".join(map(str,parity))] = len(sample)
    return covariances, counts

def calibrators():
    checked = calibration["checked"]
    directory = calibration["m8root"]
    p = checked(directory/"protocollo.json",calibration["PINS"]["m8Protocol"])
    manifest = checked(directory/"riscontro.json",calibration["PINS"]["m8Members"])
    m8coords = list(calibration["product"](p["positionsY"],p["positionsX"]))
    models = {}
    for group in ("dark","shortDark"):
        leaf,pin = p["archivePins"][group]
        records = sorted(manifest["sourceMembers"][group],key=lambda r:r["date"])
        with calibration["zip_open"](directory/leaf,pin) as z:
            stack = [calibration["m8_tiles"](z,r,m8coords) for r in records]
        models["m8m20/"+group] = empirical(stack,[r["file"] for r in records],prior_cal["m8m20"][group])
    directory = calibration["ic"]
    manifest = checked(directory/"riscontro.json",calibration["PINS"]["icMembers"])
    coords = list(calibration["product"]([456,1236,2016],[716,1890,3062]))
    with calibration["zip_open"](directory/"HeartNebula.zip",calibration["PINS"]["icArchive"]) as z:
        for group,exposure in (("biases",1),("darks",60)):
            records = sorted(manifest["inputs"][group],key=lambda r:r["dateTimeOriginal"])
            records = [r for r in records if r["iso"]==800 and r["secondsNumerator"]==exposure and r["secondsDenominator"]==1]
            stack = [calibration["ic_tiles"](z,r,coords) for r in records]
            models["ic1805/"+group] = empirical(stack,[r["member"] for r in records],prior_cal["ic1805"][group])
    return models

def variances(weights, placements, blocks):
    full, diagonal = 0., 0.
    for w,parity in zip(weights.reshape(-1,SIZE*SIZE),placements,strict=True):
        matrix = blocks[parity]
        full += float(w@matrix@w)
        diagonal += float((w*w)@np.diag(matrix))
    if min(full,diagonal) <= 0:
        raise ValueError("Nonpositive aperture variance")
    return {"fullVarianceAdu2":full,"inputDiagonalVarianceAdu2":diagonal,
            "fullOverInputDiagonal":full/diagonal}

def measure(frames, reference, models):
    points = []
    for prior in reference["points"]:
        exposures = geometry["geometry"](frames[0][0],frames,prior["pixel"])
        phase = [(int(e[5][0]%2),int(e[4][0]%2)) for e in exposures]
        spectra = {}
        for ch in "RGB":
            methods = {mode:geometry["normalized_operator"](exposures,"RGGB",ch,mode) for mode in geometry["SUPPORTED_MODES"]}
            mask = geometry["APERTURE"] & np.logical_and.reduce([item[1] for item in methods.values()])
            control = prior["patterns"]["RGGB"][ch]
            if mask.sum() != control["commonAperturePixels"]:
                raise ValueError("Common aperture differs")
            weights = {}
            for mode,(matrix,_,signal) in methods.items():
                expected = geometry["noise_stats"](matrix,signal,mask,geometry["MIXED_REGIMES"]["readDominated"],False)
                np.testing.assert_allclose(expected["fullVariance"],control["modes"][mode]["readDominated"]["fullVariance"],rtol=1e-12)
                weights[mode] = matrix[mask].sum(axis=0)*geometry["ELECTRON_WEIGHTS"]
            model_rows = {}
            for model,(blocks,_) in models.items():
                row = {mode:variances(w,phase,blocks) for mode,w in weights.items()}
                first,second = row["directCfa"],row["strictBilinear"]
                model_rows[model] = {**row,"strictOverDirectFull":second["fullVarianceAdu2"]/first["fullVarianceAdu2"],
                                     "strictOverDirectDiagonal":second["inputDiagonalVarianceAdu2"]/first["inputDiagonalVarianceAdu2"]}
            spectra[ch] = model_rows
        points.append({"pixel":prior["pixel"],"channels":spectra})
    summary = {model:{ch:{metric+"P10P50P90":np.percentile(
        [p["channels"][ch][model][metric] for p in points],[10,50,90]).tolist()
        for metric in ("strictOverDirectFull","strictOverDirectDiagonal")}
        for ch in "RGB"} for model in models}
    return {"region":reference["instrumentRegion"],"summary":summary,"points":points}

models = calibrators()
reference = {g["instrumentRegion"]:g for g in prior_op["groups"]}
groups = {}
for chip in (1,2):
    key = f"WFC3/UVIS{chip}"
    groups[key] = measure([geometry["wfc_frame"](ref,chip) for ref in geometry["wfc_ids"]],reference[key],models)
key = "ZTF/Orion CCD8 q1"
groups[key] = measure([geometry["ztf_frame"](ref) for ref in geometry["ztf_ids"]],reference[key],models)
report = {"schema":"BKL046_CFA_EMPIRICAL_DARK_COVARIANCE_PROPAGATION_V1",
          "pins":{"calibratorDriver":CAL_DRIVER,"calibratorReport":CAL_REPORT,"operatorDriver":OP_DRIVER,"operatorReport":OP_REPORT},
          "calibratorPatchCountsByOriginParity":{k:counts for k,(_,counts) in models.items()},
          "groups":groups,"assumesIndependentExposures":True,"includesSourceShotNoise":False,
          "localCovarianceEstimatedFromPooledDarkPatches":True,"observedCfaScienceGeometry":False,
          "nativeExecutions":0,"scientificClosures":0}
with output.open("x", encoding="utf-8", newline="\n") as writer:
    writer.write(json.dumps(report,sort_keys=True,indent=2,allow_nan=False)+"\n")
