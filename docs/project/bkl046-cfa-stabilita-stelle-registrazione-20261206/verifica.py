"""Measure M42 and IC 1805 registration sensitivity on frozen, disjoint stars."""
from hashlib import sha256
import json
from pathlib import Path
import sys

ROOT = Path(__file__).parent.parent
CFA = ROOT / "BKL046-CFA-M42-originali-controllo-20261204"
IC = ROOT / "BKL046-CFA-IC1805-Square-registrazione-disgiunta-20261206/verifica-centroidi.py"
IC_SHA = "fe180ee01db05023bb20c4b9e1c4fc04b345db9c9562a6923a3b95e74bb28d4d"
M42_PINS = {
    "dettaglio-fotometria-gaia.json": "00a1890bcb331af2510af5f1afff78e291ed6b77d7762c9400c09b2b80d6a676",
    "riscontro-gaia-dr3-avanzato.json": "98b46ea6fd386c24cb28933e5433b0f16989c167185407865b8804e45de052d3",
}


def read(path, expected):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != expected:
        raise ValueError(f"{path.name}: fingerprint differs")
    return raw


def distribution(np, values):
    return {"median": float(np.median(values)), "p95": float(np.percentile(values, 95)),
            "max": float(np.max(values))}


def affine(np, x, y, held):
    center = x.mean(axis=0)
    scale = x.std(axis=0)
    if np.any(scale <= 0):
        raise ValueError("Degenerate coordinates")
    design = lambda a: np.column_stack((np.ones(len(a)), (a-center)/scale))
    beta, _, rank, singular = np.linalg.lstsq(design(x), y, rcond=None)
    if rank != 3 or singular[0]/singular[-1] > 50:
        raise ValueError("Affine fit is ill-conditioned")
    return design(held) @ beta


def similarity(np, x, y, held):
    u = x[:,0]+1j*x[:,1]
    v = y[:,0]+1j*y[:,1]
    centered = u-u.mean()
    slope = np.vdot(centered,v-v.mean())/np.vdot(centered,centered)
    z = ((held[:,0]+1j*held[:,1])-u.mean())*slope+v.mean()
    return np.column_stack((z.real,z.imag))


def analyze(np, reference, observed, training, held):
    if set(training)&set(held) or len(training)<12 or not len(held):
        raise ValueError("Frozen disjoint training/held membership differs")
    x, y, q, actual = reference[training], observed[training], reference[held], observed[held]
    full = affine(np,x,y,q)

    def errors(p):
        return np.linalg.norm(actual-p, axis=1)

    loo = [affine(np,np.delete(x,i,axis=0),np.delete(y,i,axis=0),q) for i in range(len(x))]
    half = {}
    for axis, name in enumerate(("x","y")):
        ordered = np.lexsort((np.asarray(training), x[:,axis]))
        left,right = np.array_split(ordered,2)
        for label, rows in (("low",left),("high",right)):
            fit = f"{name}-{label}"
            try:
                prediction = affine(np,x[rows],y[rows],q)
            except ValueError as exc:
                half[fit] = {"training":len(rows),"exclusion":str(exc)}
                continue
            half[fit] = {"training":len(rows),"heldResidual":distribution(np,errors(prediction)),
                         "displacementFromFull":distribution(np,np.linalg.norm(prediction-full,axis=1))}
    return {
        "heldCount":len(held),"trainingCount":len(training),
        "heldResidual": {
            "translation":distribution(np,errors(q+np.mean(y-x,axis=0))),
            "similarity":distribution(np,errors(similarity(np,x,y,q))),
            "affine":distribution(np,errors(full)),
        },
        "leaveOneTrainingStarMaxDisplacement":distribution(np,np.max(np.linalg.norm(np.asarray(loo)-full,axis=2),axis=0)),
        "spatialHalfTraining":half,
    }


def m42(np):
    cohort, astrometry = [json.loads(read(CFA/name,pin)) for name,pin in M42_PINS.items()]
    ids = cohort["sourceIds"]
    t = np.flatnonzero(cohort["trainingMask"]).tolist()
    h = np.flatnonzero(np.logical_not(cohort["trainingMask"])).tolist()
    frames = astrometry["results"]
    if (len(t),len(h),len(frames),len(set(ids))) != (20,24,16,44) or [f["name"] for f in frames]!=cohort["frames"]:
        raise ValueError("M42 frozen cohort differs")

    def coords(f):
        points = {r["sourceId"]:r["xyGreen"] for r in f["matches"]}
        return 2*np.asarray([points[sid] for sid in ids])+.5

    reference = coords(frames[0])
    rows = []
    for frame in frames[1:]:
        rows.append({"frame":frame["name"],**analyze(np,reference,coords(frame),t,h)})
    return {"sourcePins":M42_PINS,"analysisFrames":len(rows),"referenceFrame":frames[0]["name"],"frames":rows,
            "pixInsightStarted":False,"scientificClosure":False}


def ic1805():
    namespace = {"__file__":str(IC),"__name__":"fixed_ic1805"}
    exec(compile(read(IC,IC_SHA),str(IC),"exec"),namespace)
    original_fit = namespace["fit"]

    def measured_fit(np, reference, shifts, training, held):
        observed = reference.copy()
        for idx, delta in shifts.items():
            observed[idx] += delta
        measured,predicted,report = original_fit(np,reference,shifts,training,held)
        check = analyze(np,reference,observed,training,held)
        if abs(check["heldResidual"]["affine"]["median"]-report["medianHeldPixelResidual"])>1e-10:
            raise ValueError("Reference affine fit differs")
        report["trainingSensitivity"] = check
        return measured,predicted,report

    namespace["fit"] = measured_fit
    namespace["main"]()


def main():
    if len(sys.argv)>1 and sys.argv[1]=="ic1805":
        sys.argv.pop(1)
        ic1805()
        return
    runtime,out = map(Path,sys.argv[1:])
    sys.path.insert(0,str(runtime))
    import numpy as np
    report = m42(np)
    with out.open("x", encoding="utf-8", newline="\n") as f:
        json.dump(report,f,indent=2,allow_nan=False)
        f.write("\n")


if __name__=="__main__":
    main()
