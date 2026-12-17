"""Sensitivity to removing one aperture from the fixed M20 holdout comparison."""
import ast
import csv
import gzip
from hashlib import file_digest
import json
from pathlib import Path
import sys

import numpy as np


root = Path(sys.argv[1])
spectra = root / "BKL046-M20-LVM-Fibre-15922-20261209"
validated = root / "BKL046-M20-LVM-SFrame-Righe-Appaiate-20261209" / "aperture-complete.json"
positions = root / "BKL046-M20-VPHAS-Confidenza-Centro-20261209" / "campioni.csv.gz"
response = root / "BKL046-M20-VPHAS-PSF-Tripla-20261209" / "riscontro.csv.gz"
RADIUS = 17.65
SCALE = 180 * 3600 / np.pi


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def read_csv(path):
    with gzip.open(path, "rt", newline="") as stream:
        return list(csv.DictReader(stream))


def directions(ra, dec):
    lon, lat = np.deg2rad(ra), np.deg2rad(dec)
    return np.array([np.cos(lat) * np.cos(lon), np.cos(lat) * np.sin(lon), np.sin(lat)])


def local_integrator(path):
    assert digest(path) == "c4c80a570da51a43cee05135d2b319d4333e225d9529126b634d05d32fd108f9"
    tree = ast.parse(path.read_bytes())
    node, = [part for part in tree.body if isinstance(part, ast.FunctionDef) and part.name == "local"]
    namespace = {"np": np}
    exec(compile(ast.Module(body=[node],type_ignores=[]), path.name, "exec"), namespace)
    return namespace["local"]


def support():
    previous = json.loads(validated.read_bytes())
    for item in (positions,response,spectra/"riscontro.csv",spectra/"diretto.npz"):
        assert digest(item) == previous["sha256"][item.name], item
    position_rows = read_csv(positions)
    filter_rows = [row for row in read_csv(response) if row["target"] == "3.0"]
    keys = lambda rows: [(row["group"],row["gridIndex"]) for row in rows]
    assert keys(position_rows) == keys(filter_rows)
    selected = [(position, row) for position,row in zip(position_rows,filter_rows,strict=True) if row["group"] == "field"]
    assert len(selected) == 16641
    vecs = directions([float(position["raDeg"]) for position,_ in selected],
                      [float(position["decDeg"]) for position,_ in selected]).T
    values = np.array([[float(row[k]) if row[k] else np.nan for k in ("haValue","rValue","iValue")]
                       for _,row in selected])
    good = np.array([min(int(row[k]) for k in ("haMin","rMin","iMin")) >= 90 for _,row in selected])
    assert good.sum() == 9203 and np.isfinite(values[good]).all()
    dap = {}
    with (spectra/"riscontro.csv").open(newline="") as stream:
        for row in csv.DictReader(stream):
            if row["fluxPM"] and row["errorPM"] and float(row["errorPM"]) > 0:
                flux = float(row["fluxPM"])
                if flux / float(row["errorPM"]) >= 10:
                    dap.setdefault(int(row["fiber"]), {})[row["line"]] = flux
    ra0, dec0 = np.deg2rad([270.675,-22.971666666666668])
    center = directions(270.675,-22.971666666666668)
    east = np.array([-np.sin(ra0),np.cos(ra0),0])
    north = np.array([-np.sin(dec0)*np.cos(ra0),-np.sin(dec0)*np.sin(ra0),np.cos(dec0)])
    local = local_integrator(spectra/"misura.py")
    cohort = []
    with np.load(spectra/"diretto.npz",allow_pickle=False) as data:
        vectors = directions(data["ra"],data["dec"]).T
        x = np.arctan2(vectors@east,vectors@center) * SCALE
        y = np.arcsin(vectors@north) * SCALE
        for j,key in enumerate(data["fiber"]):
            if abs(x[j])+RADIUS > 450 or abs(y[j])+RADIUS > 450 or len(dap.get(int(key),{})) != 3:
                continue
            measured = [local(data["wave"],data["flux"][j],data["ivar"][j],data["mask"][j],line,2.5)
                        for line in (6562.85,6583.45,6548.05)]
            if any(line is None or line["snrDiagonal"] < 10 for line in measured):
                continue
            inside = np.sum((vecs - vectors[j]) ** 2,axis=1) <= (2*np.sin(RADIUS/(2*SCALE))) ** 2
            if inside.any() and good[inside].all():
                ha,r,i = values[inside].mean(axis=0)
                cohort.append([x[j],y[j],ha,r,i,sum(dap[int(key)].values()),sum(line["flux"] for line in measured)])
    return np.array(cohort),previous


def evaluate(features, response, train, test):
    normalized = (features - features[train].mean(axis=0))/features[train].std(axis=0)
    design = np.c_[np.ones(len(normalized)),normalized]
    coefficients = np.linalg.lstsq(design[train],response[train],rcond=None)[0]
    return np.sqrt(np.mean((design[test]@coefficients-response[test])**2))


cohort,previous=support()
assert len(cohort) == previous["apertures"],len(cohort)
x,y,h,r,i,dap,direct = cohort.T
baseline = np.column_stack([r,i])
output = []
for fold in previous["folds"]:
    if not fold.get("estimable", True):
        continue
    sx,sy = fold["quadrant"]
    test = np.flatnonzero((sx*x>=0)&(sy*y>=0))
    train = np.flatnonzero(np.hypot(np.minimum(sx*x,0),np.minimum(sy*y,0))>2*RADIUS)
    assert (len(train),len(test)) == (fold["train"],fold["test"])
    result = {}
    for name,predictor in [("dap_sum",dap),("direct_sum",direct)]:
        augmented = np.column_stack([r,i,predictor])
        def gain(fit,score):
            return float(1-evaluate(augmented,h,fit,score)/evaluate(baseline,h,fit,score))
        full = gain(train,test)
        assert np.isclose(full,fold["relativeImprovement"][name],rtol=0,atol=1e-10)
        minus_train = [gain(train[train!=j],test) for j in train]
        minus_test = [gain(train,test[test!=j]) for j in test]
        def interval(values):
            return [round(min(values),8),round(max(values),8)]
        result[name] = dict(fullGain=round(full,8),omitTrainOne=interval(minus_train),
                            omitTestOne=interval(minus_test),individualDeletions=len(minus_train)+len(minus_test))
    output.append(dict(quadrant=fold["quadrant"],train=len(train),test=len(test),models=result))
print(json.dumps(dict(apertures=len(cohort),folds=output,baselineReproduced=True,sourceExposure=15922,
                      absoluteCalibrationAccepted=False,nativeTrial=False,scientificClosure=False),sort_keys=True))
