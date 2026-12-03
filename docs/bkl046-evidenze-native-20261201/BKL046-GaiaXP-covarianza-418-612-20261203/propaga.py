import csv
import hashlib
import json
import sys
from pathlib import Path
from xml.etree import ElementTree as ET

root, xp, curves, model_path, runtime = map(Path, sys.argv[1:6])
sys.path.insert(0, str(runtime))
import numpy as np

MODEL_PIN = "3ee2f70a8f0d54de450963354674bd72ab8c00cc5b96d40bbd271c2e4bd8b05d"
XP_PIN = "f9d4bfa59979286a7f77423a9a850ec0886d9148ab4acafd3c678b882d8c3023"
PINS = {
    "J0378": "4fd42b14dbdc87336651a506d40b2a111c6c8e9cff2bc6dfdade86b49dea7f94",
    "J0395": "379c32a5e91c7fa6d0c030afdb5848383a4d5c51ea03e09fa7ba733794063804",
}
SEED, DRAW_COUNT = 418612, 20000
rows = (418,612)
K = 2.5/np.log(10)

def checked(path, expected):
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != expected:
        raise ValueError(f"Hash mismatch: {path.name}")
    return raw

def passband(name, grid):
    tree = ET.fromstring(checked(curves / f"{name}.xml", PINS[name]))
    arr = np.asarray([[float(e.text) for e in row] for row in tree.findall(".//{*}TR")])
    wave, trans = arr.T
    wave = wave/10
    if np.any(np.diff(wave)<=0) or np.any(trans<0):
        raise ValueError("Invalid passband")
    edges = np.union1d(grid, wave)
    edges = edges[(edges >= grid[0]) & (edges <= grid[-1])]
    a,b = edges[:-1], edges[1:]
    mid = (a+b)/2
    w = np.zeros(len(grid))
    for sample, multiplier in ((a,1),(mid,4),(b,1)):
        left = np.searchsorted(grid, sample, side="right")-1
        left = np.clip(left,0,len(grid)-2)
        share = (sample-grid[left])/(grid[left+1]-grid[left])
        filt = np.interp(sample,wave,trans,left=0,right=0)
        weight = (b-a)*multiplier/6*filt*sample
        np.add.at(w,left,weight*(1-share))
        np.add.at(w,left+1,weight*share)
    # Fixed factors cancel in the differential color between two stars.
    return w

def decode(row, band, matrix):
    array = lambda tag: np.array(json.loads(row[f"{band}_{tag}"]),dtype=float)
    coeff, sigma, packed = (array(tag) for tag in ("coefficients","coefficient_errors","coefficient_correlations"))
    if (coeff.shape != (55,) or sigma.shape != (55,) or packed.shape != (1485,)
        or not all(np.isfinite(a).all() for a in (coeff,sigma,packed)) or np.any(sigma<=0)
        or int(row[f"{band}_basis_function_id"]) != {"bp":56,"rp":57}[band]):
        raise ValueError("Continuous XP arrays or basis differ")
    corr = np.eye(55)
    i,j = np.tril_indices(55,k=-1)
    corr[i,j] = corr[j,i] = packed
    factor = matrix @ (sigma[:,None] * np.linalg.cholesky(corr))
    return matrix@coeff, factor, float(np.linalg.eigvalsh(corr)[0])

def color(bands):
    return -K*(np.log(bands[...,0]) - np.log(bands[...,1]))

def read_row(ident, model, weights, grid, ingress, catalogue):
    source = catalogue[ident]
    raw = checked(root/f"coeff-{ident}.csv",ingress["sources"][str(ident)]["sha256"])
    row, = csv.DictReader(raw.decode().splitlines())
    if row["source_id"] != source["gaiaDr3SourceId"]:
        raise ValueError("Wrong Gaia source")
    products = [decode(row, band,model[band]) for band in ("bp","rp")]
    mean = sum(x[0] for x in products)
    path = xp/f"xp-{ident:03}.tsv"
    sample = checked(path,source["responseSha256"])
    observed = np.asarray(sorted((int(r[3]),float(r[4]),float(r[5])) for line in sample.decode().splitlines()
                                 if len(r:=line.split())==6 and r[0]==row["source_id"]))
    np.testing.assert_array_equal(grid,observed[:,0])
    published = observed[:,1]
    sigma_sampled = observed[:,2]
    formal_diag = np.sqrt(sum(np.sum(x[1]**2,axis=1) for x in products))
    compare = {}
    for key,actual,reference in (("flux",mean,published),("sigma",formal_diag,sigma_sampled)):
        ratio = float(np.dot(reference,actual)/np.dot(reference,reference))
        delta = float(np.linalg.norm(actual-ratio*reference)/np.linalg.norm(actual))
        if ratio<=0 or delta>1e-4:
            raise ValueError((ident,key,ratio,delta))
        compare[key] = {"scaleModelOverCatalogue":ratio,"relativeRMS":delta}
    flux = weights@mean
    if np.any(flux<=0) or np.any(weights@np.maximum(0,mean)<=0):
        raise ValueError("Bad nominal integrals")
    gradient = -K*(weights[0]/flux[0]-weights[1]/flux[1])
    contributions = [float(np.linalg.norm(gradient@x[1])) for x in products]
    linear = {"bpRpUncorrelatedSigmaMag":float(np.hypot(*contributions)),
              "bpRpUnknownCrossSigmaRangeMag":[abs(contributions[0]-contributions[1]),sum(contributions)],
              "diagonalSampleSigmaMag":float(np.linalg.norm(gradient*formal_diag)),
              "componentSigmasMag":contributions}
    return dict(mean=mean,factors=[x[1] for x in products],compare=compare,lin=linear,
                catalog=row["source_id"],corrMin=[x[2] for x in products])

def q(x):
    return [float(t) for t in np.quantile(x,[.025,.16,.5,.84,.975])]

with model_path.open("rb") as stream:
    if hashlib.file_digest(stream,"sha256").hexdigest()!=MODEL_PIN:
        raise ValueError("GaiaXPy model differs")
with np.load(model_path,allow_pickle=False) as store:
    grid=store["config/XpMerge/sampleMeanWavelengths"]
    model={band:store[f"config/XpSampling/{band}SampledBases"].reshape(len(grid),55)
            *store[f"config/XpMerge/{band}Weights"][:,None] for band in ("bp","rp")}
if not np.array_equal(grid,np.arange(336.,1021.,2.)):
    raise ValueError("Unexpected Gaia sampling")
weights=np.stack([passband(name,grid) for name in PINS])
catalogue={x["nativeRow"]:x for x in json.loads(checked(xp/"riscontro.json",XP_PIN))["matches"]}
raw=(root/"ingressi.json").read_bytes()
products=[read_row(i,model,weights,grid,json.loads(raw),catalogue) for i in rows]
rng=np.random.default_rng(SEED)
diff_signed,diff_clipped=[],[]
rejected=0
for _ in range(DRAW_COUNT//500):
    samples=[p["mean"]+sum(rng.standard_normal((500,55))@factor.T for factor in p["factors"]) for p in products]
    signed=[sample@weights.T for sample in samples]
    clipped=[np.maximum(0,sample)@weights.T for sample in samples]
    good=np.all(np.column_stack(signed+clipped)>0,axis=1)
    diff_signed.extend(color(signed[1][good])-color(signed[0][good]))
    diff_clipped.extend(color(clipped[1][good])-color(clipped[0][good]))
    rejected+=int(np.sum(~good))
shift=np.asarray(diff_clipped)-np.asarray(diff_signed)
nominal={kind:float(color(weights@transform(products[1]["mean"]))-color(weights@transform(products[0]["mean"])))
         for kind,transform in (("signed",lambda a:a),("clipped",lambda a:np.maximum(0,a)))}
linear_pair=float(np.linalg.norm([x["lin"]["bpRpUncorrelatedSigmaMag"] for x in products]))
print(json.dumps(dict(manifestSha256=hashlib.sha256(raw).hexdigest(),modelSha256=MODEL_PIN,
    nominalDifferentialMag=nominal, linearPairSigmaMag=linear_pair,
    sources={str(i):{k:p[k] for k in ("catalog","corrMin","compare","lin")} for i,p in zip(rows,products)},
    monteCarlo=dict(seed=SEED,attempted=DRAW_COUNT,nonPositiveRejected=rejected,
                    conditionalIndependence=["BP/RP","between sources"],
                    probabilities=[.025,.16,.5,.84,.975],signedMag=q(diff_signed),clippedMag=q(diff_clipped),
                    pairedClippingShiftMag=q(shift))),indent=2,allow_nan=False))
