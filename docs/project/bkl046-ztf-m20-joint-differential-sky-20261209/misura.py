"""Fit and test a zero-sum inter-visit sky model on M20."""
from hashlib import sha256
from itertools import combinations
from pathlib import Path
import json
import sys


def verified(path,digest):
    raw = path.read_bytes()
    if sha256(raw).hexdigest()!=digest:
        raise ValueError(f"Hash mismatch: {path}")
    return raw


root = Path(__file__).parent
authority = "554d5690bded7a57dcc401fdb3fde49517fcb1ac33395381d7e7b7d94d39cc5e"
plan = json.loads(verified(root/"protocollo.json",authority))
archive, transfer, cygnus, wide, masks, prediction, runtime, output = map(Path,sys.argv[1:])
driver = prediction/"misura.py"
source = verified(driver,plan["skyPredictionEngineSha256"]).decode("utf-8")
baseline = json.loads(verified(prediction/"riscontro.json",plan["skyPredictionReceiptSha256"]))
env = {"__file__":str(driver)}
saved = sys.argv
try:
    sys.argv = [str(driver),*map(str,(archive,transfer,cygnus,wide,masks,runtime,output))]
    exec(compile(source[:source.index("\nreceipt = ")],str(driver),"exec"),env)
finally:
    sys.argv = saved

np = env["np"]
regions, scales, centres, sector = (env[k] for k in ("regions","scales","centres","sector"))
if len(regions)!=baseline["cells"] or env["counts"]!=baseline["sectorCounts"] or scales.tolist()!=baseline["scales"]:
    raise ValueError("Frozen cohort or scales changed")
for row,pair in zip(baseline["pairs"],env["plan"]["pairOrder"],strict=True):
    if env["scientific_pair"](*pair)!=row:
        raise ValueError("Previous pairwise fits did not reproduce")
design = env["models_design"]["affine"]
pairs = list(combinations(range(4),2))
pair_index = {pair:i for i,pair in enumerate(pairs)}
incidence = np.zeros((len(pairs),4))
for k,(i,j) in enumerate(pairs):
    incidence[k,i],incidence[k,j] = -1,1
constraint = np.vstack((np.eye(3),-np.ones((1,3))))
operator = incidence@constraint
original = [r["values"]*scales[:,None] for r in regions]


def measure(pixels):
    visit = np.stack([np.median(v,axis=1) for v in pixels],axis=1)
    contrasts = np.array([[np.median(v[j]-v[i]) for v in pixels] for i,j in pairs])
    return visit,contrasts


def predict(observed):
    visit = np.empty((4,len(sector)))
    individual = np.empty_like(observed)
    for k in range(4):
        test = sector==k
        train = ~test
        train_design = design[train]
        matrix = np.kron(operator,train_design)
        beta,_,rank,_ = np.linalg.lstsq(matrix,observed[:,train].reshape(-1),rcond=None)
        if rank!=9:
            raise ValueError("Constrained plane design lost full rank")
        coefficient = (constraint@beta.reshape(3,3))
        visit[:,test] = coefficient@design[test].T
        edge_coeff,_,_,_ = np.linalg.lstsq(train_design,observed[:,train].T,rcond=None)
        individual[:,test] = edge_coeff.T@design[test].T
        alternate,_,_,_ = np.linalg.lstsq(operator,edge_coeff.T,rcond=None)
        np.testing.assert_allclose(coefficient,constraint@alternate,rtol=0,atol=1e-10)
    np.testing.assert_allclose(visit.sum(axis=0),0,rtol=0,atol=1e-10)
    return visit,individual


def cycles(edges):
    result = []
    for i,j,k in combinations(range(4),3):
        difference = edges[pair_index[i,j]]+edges[pair_index[j,k]]-edges[pair_index[i,k]]
        result.append(float(np.percentile(abs(difference),90)))
    return result


visit,contrasts = measure(original)
corrections,standalone = predict(contrasts)
joint = incidence@corrections
np.testing.assert_allclose(cycles(joint),0,rtol=0,atol=1e-10)
p90 = {name:[env["loss"](r) for r in contrasts-p] for name,p in (
    ("uncorrected",np.zeros_like(contrasts)),("standalone",standalone),("joint",joint))}


def injection(name,center,arm):
    weights = np.array((1,1,1,1) if arm=="commonSky" else (0,1,0,0))
    aperture = env["ellipse"](*centres.T,center)<=4
    adjusted = [values+weights[:,None]*env["settings"]["peakDN"]*np.exp(-.5*env["ellipse"](
                    region["x"],region["y"],center))
                for region,values in zip(regions,original,strict=True)]
    new_visit,new_edges = measure(adjusted)
    new_corrections,_ = predict(new_edges)
    before = (new_visit-visit)[:,aperture].sum(axis=1)
    after = ((new_visit-new_corrections)-(visit-corrections))[:,aperture].sum(axis=1)
    if abs(after.sum()-before.sum())>1e-9:
        raise ValueError("Ensemble aperture flux is not conserved")
    if arm=="commonSky":
        np.testing.assert_allclose(new_edges,contrasts,rtol=0,atol=1e-10)
        np.testing.assert_allclose(after,before,rtol=0,atol=1e-9)
    unit = before[np.flatnonzero(weights)[0]]
    if unit<=0:
        raise ValueError("Invalid injected reference flux")
    return {"arm":arm,"position":name,"apertureCells":int(aperture.sum()),"beforeDNCell":before.tolist(),
            "afterDNCell":after.tolist(),"responseRelativeToOneInjectedVisit":(after/unit).tolist()}


injection_checks = [injection(name,center,arm) for name,center in env["injections"].items()
                    for arm in ("commonSky","oneVisitOnly")]
receipt = {"schema":plan["schema"],"protocolSha256":authority,"cells":len(sector),"sectorCounts":env["counts"],
           "visitPairs":[[env["nights"][i],env["nights"][j]] for i,j in pairs],
           "p90HeldDn":p90,"p90LoopClosureDn":{k:cycles(a) for k,a in (
                    ("observedDifferences",contrasts),("standalonePrediction",standalone),("jointPrediction",joint))},
           "injections":injection_checks,"zeroSumGaugeVerified":True,"absoluteCalibrationQualified":False,
           "nativeExecutions":0,"scientificClosures":0}
with output.open("x", encoding="utf-8", newline="\n") as writer:
    writer.write(json.dumps(receipt,sort_keys=True,indent=2,allow_nan=False)+"\n")

