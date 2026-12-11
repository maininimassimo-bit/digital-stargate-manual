"""Measure whether a robust differential M20 fit limits single-visit signal leakage."""
from hashlib import sha256
from pathlib import Path
import json
import sys


def verified(path,digest):
    raw = path.read_bytes()
    if sha256(raw).hexdigest()!=digest:
        raise ValueError(f"Hash mismatch: {path}")
    return raw


root = Path(__file__).parent
authority = "d73e6d428982d123df455c1bf9411018895525cc13e96e58b8eea484e8b351d3"
plan = json.loads(verified(root/"protocollo.json",authority))
archive, transfer, cygnus, wide, masks, prediction, joint, runtime, output = map(Path,sys.argv[1:])
driver = joint/"misura.py"
source = verified(driver,plan["jointEngineSha256"]).decode("utf-8")
baseline = json.loads(verified(joint/"riscontro.json",plan["jointReceiptSha256"]))
env = {"__file__":str(driver)}
saved = sys.argv
try:
    sys.argv = [str(driver),*map(str,(archive,transfer,cygnus,wide,masks,prediction,runtime,output))]
    exec(compile(source[:source.index("\nreceipt = ")],str(driver),"exec"),env)
finally:
    sys.argv = saved

np,sector,design,operator,constraint,incidence = (
    env[k] for k in ("np","sector","design","operator","constraint","incidence"))
if env["p90"]!=baseline["p90HeldDn"] or env["injection_checks"]!=baseline["injections"]:
    raise ValueError("Archived joint fits did not reproduce")
original, visit, contrast = (env[k] for k in ("original","visit","contrasts"))
pred = env["env"]


def robust_fit(d,t,multiplier):
    beta,_,rank,_ = np.linalg.lstsq(d,t,rcond=None)
    if rank!=d.shape[1]:
        raise ValueError("Differential design lost rank")
    if multiplier is None:
        return beta,0
    residual = t-d@beta
    scale = 1.4826*np.median(np.abs(residual-np.median(residual)))
    if not np.isfinite(scale) or scale<=0:
        raise ValueError("Invalid training MAD")
    cutoff = multiplier*scale
    for iteration in range(1,513):
        err = np.abs(t-d@beta)
        weights = np.sqrt(cutoff/np.maximum(err,cutoff))
        update,_,rank,_ = np.linalg.lstsq(d*weights[:,None],t*weights,rcond=None)
        if rank!=d.shape[1]:
            raise ValueError("Weighted train design lost rank")
        if np.max(abs(update-beta))<=1e-10:
            return update,iteration
        beta = update
    raise ValueError("Huber IRLS did not converge")


def correction(data,multiplier):
    result = np.empty_like(visit)
    iterations = []
    for k in range(4):
        test = sector==k
        train = ~test
        matrix = np.kron(operator,design[train])
        beta,count = robust_fit(matrix,data[:,train].reshape(-1),multiplier)
        result[:,test] = (constraint@beta.reshape(3,3))@design[test].T
        iterations.append(count)
    np.testing.assert_allclose(result.sum(axis=0),0,rtol=0,atol=1e-9)
    np.testing.assert_allclose(env["cycles"](incidence@result),0,rtol=0,atol=1e-9)
    return result,iterations


def make_injections():
    for label,center in pred["injections"].items():
        aperture = pred["ellipse"](*env["centres"].T,center)<=4
        profile = [pred["settings"]["peakDN"]*np.exp(-.5*pred["ellipse"](r["x"],r["y"],center))
                   for r in env["regions"]]
        for host in (-1,0,1,2,3):
            members = np.ones(4) if host<0 else np.eye(4)[host]
            dataset = [x+members[:,None]*y for x,y in zip(original,profile,strict=True)]
            vd,edges = env["measure"](dataset)
            yield label,host,aperture,vd,edges


injections = list(make_injections())
base_p90 = np.array(baseline["p90HeldDn"]["joint"])
reports = []
for multiplier in (None,1.,1.5,2.):
    observed,counts = correction(contrast,multiplier)
    p90 = np.array([pred["loss"](r) for r in contrast-incidence@observed])
    if multiplier is None:
        np.testing.assert_allclose(p90,base_p90,rtol=0,atol=1e-10)
    ratios = p90/base_p90
    observed_corrected = visit-observed
    records = []
    for position,host,aperture,data,edges in injections:
        simulated,iterations = correction(edges,multiplier)
        after = (data-simulated-observed_corrected)[:,aperture].sum(axis=1)
        before = (data-visit)[:,aperture].sum(axis=1)
        np.testing.assert_allclose(after.sum(),before.sum(),rtol=0,atol=1e-9)
        if host<0:
            np.testing.assert_allclose(after,before,rtol=0,atol=1e-9)
            np.testing.assert_allclose(edges,contrast,rtol=0,atol=1e-9)
            continue
        ratio = after/before[host]
        leakage = float(np.max(np.abs(np.delete(ratio,host))))
        records.append({"position":position,"injectedVisit":host,"retention":float(ratio[host]),
                        "leakageMaximum":leakage,"responseFractions":ratio.tolist(),"iterationCounts":iterations,
                        "passesTransient":bool(ratio[host]>=.9 and leakage<=.05)})
    reports.append({"huberThresholdTrainingScale":multiplier,"observedIterationCounts":counts,
                    "p90Dn":p90.tolist(),"maxRatioToJointOls":float(ratios.max()),
                    "improvedP90Count":int(np.count_nonzero(ratios<1-1e-10)),
                    "passesAllP90":bool(ratios.max()<=1.1),
                    "singleVisitChecks":records,
                    "passesBothCriteria":bool(ratios.max()<=1.1 and all(r["passesTransient"] for r in records))})
report = {"schema":plan["schema"],"protocolSha256":authority,"cells":len(sector),"baselineJointReplayExact":True,
          "commonAndMeanInvariantsVerified":True,"arms":reports,"nativeExecutions":0,"scientificClosures":0}
with output.open("x", encoding="utf-8", newline="\n") as writer:
    writer.write(json.dumps(report,sort_keys=True,indent=2,allow_nan=False)+"\n")

