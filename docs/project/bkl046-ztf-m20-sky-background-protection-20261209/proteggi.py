"""Test the held-sector cost of independently supplied signal footprints in M20."""
from hashlib import sha256
from itertools import product
from pathlib import Path
import json
import sys


def verified(path, digest):
    data = path.read_bytes()
    if sha256(data).hexdigest() != digest:
        raise ValueError(f"Hash mismatch: {path}")
    return data


root = Path(__file__).parent
authority = "015d700b8209b892b349d4c233c903f7b6ec22d46b15e596c84c645d36526133"
plan = json.loads(verified(root / "protocollo.json", authority))
archive, transfer, cygnus, wide, masks, prediction, runtime, output = map(Path, sys.argv[1:])
driver = prediction / "misura.py"
source = verified(driver, plan["predictionEngineSha256"]).decode("utf-8")
baseline = json.loads(verified(prediction / "riscontro.json",plan["predictionReceiptSha256"]))
env = {"__file__":str(driver)}
saved = sys.argv
try:
    sys.argv = [str(driver),*map(str,(archive,transfer,cygnus,wide,masks,runtime,output))]
    exec(compile(source[:source.index("\nreceipt = ")],str(driver),"exec"),env)
finally:
    sys.argv = saved

np, sector, centres = (env[k] for k in ("np","sector","centres"))
if len(centres) != baseline["cells"] or env["counts"] != baseline["sectorCounts"]:
    raise ValueError("Held evaluation cohort changed")
pairs = env["plan"]["pairOrder"]
for original, ids in zip(baseline["pairs"],pairs,strict=True):
    if env["scientific_pair"](*ids) != original:
        raise ValueError("Unmasked inherited predictions did not reproduce")


def residual(design, measured, rejected):
    outcome = np.empty_like(measured)
    sizes = []
    for k in range(4):
        test = sector==k
        train = ~test & ~rejected
        coef,_,rank,_ = np.linalg.lstsq(design[train],measured[train],rcond=None)
        if rank!=design.shape[1]:
            raise ValueError("Insufficient independent training directions")
        outcome[test] = measured[test]-design[test]@coef
        sizes.append(int(train.sum()))
    return outcome,sizes


def contrast(first,second,position):
    pixels, normalized = env["measurements"](first,second,env["scales"])
    regions,ellipse,settings = (env[k] for k in ("regions","ellipse","settings"))
    injected = np.array([np.median(v+settings["peakDN"]*np.exp(-.5*ellipse(reg["x"],reg["y"],position)))
                          for reg,v in zip(regions,pixels,strict=True)])
    return normalized,injected


def evaluate(model, design, location, centre, radius, shift, observations):
    x,y = centres.T
    ellipse = env["ellipse"]
    aperture = ellipse(x,y,centre) <= 4
    rejected = ellipse(x,y,centre+np.array([shift,0])) <= radius**2
    rows = []
    for pair,(original,injected) in enumerate(observations):
        before = float((injected-original)[aperture].sum())
        if before <= 0:
            raise ValueError("Invalid inherited injection flux")
        nominal,sizes = residual(design,original,rejected)
        mapped,_ = residual(design,injected,rejected)
        response = float((mapped-nominal)[aperture].sum())/before
        observed_p90 = env["loss"](nominal)
        prior_p90 = baseline["pairs"][pair]["models"][model]["p90HeldNormalizedDN"]
        ratios = [a/b for a,b in zip(observed_p90,prior_p90,strict=True)]
        rows.append({"pair":pair,"heldP90Dn":observed_p90,"ratioToUnmaskedP90":ratios,"trainingCellsBySector":sizes,
                     "retainedFraction":response,"passesFlux":.9<=response<=1.1,
                     "passesPrediction":max(ratios)<=1.1})
    return {"model":model,"position":location,"radiusSigma":radius,"xShiftPixels":shift,
            "excludedTrainingTiles":int(rejected.sum()),"pairs":rows,
            "passesBothPairsFlux":all(x["passesFlux"] for x in rows),
            "passesBothPairsPrediction":all(x["passesPrediction"] for x in rows),
            "passesBothCriteria":all(x["passesFlux"] and x["passesPrediction"] for x in rows)}


cases = []
for location,centre in env["injections"].items():
    observations = [contrast(*pair,centre) for pair in pairs]
    for model,design in env["models_design"].items():
        for radius,shift in product((2.0,2.5,3.0),(0,64,128)):
            cases.append(evaluate(model,design,location,centre,radius,shift,observations))
if len(cases) != 54:
    raise ValueError("Intervention grid mismatch")
receipt = {"schema":plan["schema"],"protocolSha256":authority,"cells":len(centres),
           "unmaskedBaselineExact":True,"testCellsNeverRemoved":True,
           "cases":cases,"independentlyObtainedRealSourceMaskQualified":False,
           "nativeExecutions":0,"scientificClosures":0}
with output.open("x", encoding="utf-8", newline="\n") as writer:
    writer.write(json.dumps(receipt,sort_keys=True,indent=2,allow_nan=False)+"\n")

