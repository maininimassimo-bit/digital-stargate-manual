from collections import defaultdict
from hashlib import sha256
import json
from math import comb
from pathlib import Path
import sys
from zipfile import ZipFile

source, packages = map(Path, sys.argv[1:3])
sys.path.insert(0,str(packages))
import numpy as np

PINS = {
  292:"1b13ee2d8103240beccff6a996628bbce70d823fafa15b55e664b68ee2df42f4",
  293:"9468374c7187375826a78c912ea1ce880a261194e5c46079872aa0479b5c80b8",
}

def read(archive, no, row):
    raw=archive.read(row["member"])
    if sha256(raw).hexdigest()!=row["sha256"] or len(raw)!=row["bytes"] or (no in PINS and PINS[no]!=row["sha256"]):
        raise ValueError(f"Original {no} differs")
    return json.loads(raw)

def paired(joint, separate, seed):
    counts = dict(both=int(np.sum(joint & separate)),jointOnly=int(np.sum(joint & ~separate)),
                  separateOnly=int(np.sum(~joint & separate)),neither=int(np.sum(~joint & ~separate)))
    n = counts["jointOnly"]+counts["separateOnly"]
    k = min(counts["jointOnly"], counts["separateOnly"])
    p = min(1.0,2*sum(comb(n,i) for i in range(k+1))/2**n) if n else 1.0
    draws = np.random.default_rng(seed).multinomial(len(joint),np.array(list(counts.values()))/len(joint),size=20000)
    js = draws[:,1]-draws[:,2]
    band = np.quantile(js/len(joint),[.025,.975])
    return dict(counts=counts,jointFraction=float(joint.mean()),separateFraction=float(separate.mean()),
                jointMinusSeparate=float((counts["jointOnly"]-counts["separateOnly"])/len(joint)),
                bootstrap95Band=band.tolist(),exactMcNemarPUnadjusted=p)

def audit(proto, report, seed):
    if (proto["datasetsPerRegime"]!=256 or proto["independentFramesPerDataset"]!=8
        or report["nativeExecutions"]!=0 or report["completeStudy"]):
        raise ValueError("Frozen experiment geometry differs")
    by_regime=defaultdict(list)
    for row in report["datasetMetrics"]:
        by_regime[row["regime"]].append(row)
    summaries={row["regime"]:row for row in report["summaries"]}
    result=[]
    crit=proto["intervals"]["criticalT7"]
    for index, cfg in enumerate(proto["regimes"]):
        name=cfg["id"]
        rows=sorted(by_regime[name],key=lambda row:row["dataset"])
        if [row["dataset"] for row in rows] != list(range(256)):
            raise ValueError("Duplicate or missing datasets")
        mean,joint,separate,cov = (np.array([row[key] for row in rows]) for key in
            ("meanFlux","jointVariance","separateVariance","apertureSkyCovariance"))
        if min(joint.min(), separate.min())<=0:
            raise ValueError("Nonpositive archived variances")
        np.testing.assert_allclose(separate-joint,4*cov,atol=5e-12,rtol=1e-10)
        out={"regime":name,"datasets":len(rows),"heldOut":report["separateVerificationPerformed"],
             "meanFlux":float(mean.mean()),"meanSeparateMinusJointVariance":float((separate-joint).mean()),
             "medianSeparateToJointHalfWidth":float(np.median(np.sqrt(separate/joint)))}
        for e,label,observed in (
                (proto["knownTargetFluxElectrons"],"Target","knownFlux"),
                (cfg["expectedFluxOperatorMean"],"Operator","operatorExpectation")):
            j=abs(mean-e) <= crit*np.sqrt(joint)
            s=abs(mean-e) <= crit*np.sqrt(separate)
            for estimator,values in (("joint",j),("separate",s)):
                if any(bool(value)!=row[estimator+label+"Covered"] for value,row in zip(values,rows,strict=True)):
                    raise ValueError("Archived per-dataset coverage differs")
                if int(values.sum())!=summaries[name][estimator+label+"Coverage"]:
                    raise ValueError("Archived coverage total differs")
            out[observed]={"endpoint":e,"bias":float((mean-e).mean()),
                           **paired(j,s,seed+100*index+(label=="Operator"))}
        result.append(out)
    return result

manifest_raw=(source/"inventario-residui-33.json").read_bytes()
manifest = json.loads(manifest_raw)
records={r["ordinal"]:r for r in manifest["originals"]}
audit_rows={}
with ZipFile(source/"BKL046-originali-residui-33.zip") as archive:
    for label, p, r, seed in (("development",292,293,293),("verification",299,300,300)):
        protocol=read(archive,p,records[p])
        original=read(archive,r,records[r])
        if original["protocolSha256"]!=records[p]["sha256"]:
            raise ValueError("Report not bound to exact protocol")
        audit_rows[label]=audit(protocol,original,seed)
print(json.dumps(dict(schema="BKL046_ESTIMATED_SKY_PAIRED_INTERVAL_AUDIT_V1",
                      inventorySha256=sha256(manifest_raw).hexdigest(),
                      archives=[{"ordinal":i,"sha256":records[i]["sha256"]} for i in (292,293,299,300)],
                      campaigns=audit_rows,bootstrapDraws=20000,newIndependentFields=0,
                      nativeExecutions=0,scientificClosures=0),indent=2,allow_nan=False))
