"""Check whether 30 Dor A826 archived contrasts share a feasible central value."""
from hashlib import file_digest
import json
from pathlib import Path
import sys

root, work, runtime, output = map(Path, sys.argv[1:])
PLAN = "2ac4f9b0774b5eb7176b474e92a1ab86f11762667b53c1c63ef372c34530c885"


def pinned(path, expected):
    with path.open("rb") as stream:
        if file_digest(stream,"sha256").hexdigest()!=expected:
            raise ValueError(f"Hash differs for {path.name}")
    return path


plan=json.loads(pinned(work/"protocollo.json",PLAN).read_bytes())
prior=root/"BKL046-30Dor-A826-supporto-per-canale-20261205"
source=pinned(prior/"verifica.py",plan["sourceSha256"])
previous=json.loads(pinned(prior/"riscontro.json",plan["priorReportSha256"]).read_bytes())
candidate=source.read_text(encoding="utf-8")
end=candidate.rindex("\nwith output.open(")
globals_={"__name__":"archival_convex_support","__file__":str(source)}
old=sys.argv
try:
    sys.argv=[str(source),str(root),str(runtime),str(output)]
    exec(compile(candidate[:end],str(source),"exec"),globals_)
finally:
    sys.argv=old
if globals_["report"]!=previous or globals_["TOLERANCE"]!=plan["tolerance"]:
    raise ValueError("Frozen single-contrast report could not be reproduced")
np=globals_["np"]
eps=plan["tolerance"]


def constraints(lower,upper,final):
    """For each wing pair, invert the observed contrast into a central-flux interval."""
    observed=[]
    for d in (1,2):
        levels=[2-d,2+d]
        sides=final[levels].mean(axis=0)
        contrast=final[2]-sides
        observed.append((contrast+lower[levels].mean(axis=0)-eps,
                         contrast+upper[levels].mean(axis=0)+eps))
    separate=[np.maximum(l,lower[2])<=np.minimum(h,upper[2]) for l,h in observed]
    joint_lower=np.maximum.reduce([observed[0][0],observed[1][0],lower[2]])
    joint_upper=np.minimum.reduce([observed[0][1],observed[1][1],upper[2]])
    joint=joint_lower<=joint_upper
    actual=joint & (final[2]>=joint_lower-eps) & (final[2]<=joint_upper+eps)
    gap=np.maximum(joint_lower-final[2],np.maximum(0.,final[2]-joint_upper))
    return separate,joint,actual,gap


# Both contrast estimates individually permit a value in [0,2], but their
# joint constraints require that value to be close to .25 and 1.75 at once.
fixture_min=np.zeros(5)
fixture_max=np.array([0.,0.,2.,0.,0.])
fixture_final=np.array([-1.75,-.25,0.,-.25,-1.75])
separate,joint,_,_=constraints(fixture_min,fixture_max,fixture_final)
if not all(separate) or joint:
    raise ValueError("Joint-conflict control did not discriminate")
_,joint,actual,_=constraints(fixture_min,fixture_max,np.array([0.,0.,1.,0.,0.]))
if not joint or not actual:
    raise ValueError("Compatible control unexpectedly rejected")


results={}
final=globals_["combined"]
for mode,stack in globals_["modes"].items():
    flux=np.stack([image for image,_ in stack])
    valid=np.stack([valid for _,valid in stack])
    strict=np.broadcast_to(valid.all(axis=1,keepdims=True),valid.shape)
    for rule,usable in (("completePose",strict),("perChannel",valid)):
        supported=usable.any(axis=0).all(axis=0)&globals_["reference_valid"].all(axis=0)
        low=np.min(np.where(usable,flux,np.inf),axis=0)
        high=np.max(np.where(usable,flux,-np.inf),axis=0)
        separate,joint,actual,gap=constraints(low,high,final)
        for name,region in globals_["regions"].items():
            mask=supported&region
            both=mask&separate[0]&separate[1]
            passing=mask&joint
            if np.any(passing&~both):
                raise ValueError("Joint constraints passed an incompatible single contrast")
            passed_actual=mask&actual
            missed=passing&~passed_actual
            discrepancy=gap[missed]
            results[f"{mode}/{rule}/{name}"]={
                "supportedSpaxels":int(mask.sum()),
                "passesBothSeparately":int(both.sum()),
                "passesBothTogether":int(passing.sum()),
                "passesWithObservedCentre":int(passed_actual.sum()),
                "jointConflictAlthoughSeparatePass":int((both&~passing).sum()),
                "medianCentreMoveWhenOnlyCentreFails":float(np.median(discrepancy)) if discrepancy.size else None,
            }
report={"protocolSha256":PLAN,"priorSingleContrastResultReproduced":True,"results":results,
        "tolerance":eps,"mixingWeightsInferred":False,"scientificEquivalenceVerified":False}
with output.open("x",encoding="utf-8",newline="\n") as out:
    json.dump(report,out,sort_keys=True,indent=2,allow_nan=False)
    out.write("\n")
