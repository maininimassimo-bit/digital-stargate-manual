"""Exact design audit of exposure order, dose contrasts and per-session quadratic drift."""
from argparse import ArgumentParser
from fractions import Fraction as F
from hashlib import sha256
from itertools import combinations, permutations
import json
from pathlib import Path

CURRENT = ("low","middle","high")
CONTRASTS = {"middleMinusLow":(1,0),"highMinusMiddle":(-1,1)}
PROPOSAL_SHA = "52c4e12ef61bfd0cf7a2ddc421893462f84859dfeb3960d7333c0b0c76481f6b"
HISTORY_SHA = "5dc06829061ec3e1040638bd6c9827b02b9d7890a77087bc50b027ecd418e9e1"


def pin(path, expected):
    raw = path.read_bytes()
    if sha256(raw).hexdigest()!=expected:
        raise ValueError(f"{path.name}: fingerprint differs")
    return raw


def mirror(seq):
    return seq+seq[::-1]


def dot(x,y):
    return sum(a*b for a,b in zip(x,y,strict=True))


def reduced(matrix):
    a = [list(map(F,row)) for row in matrix]
    pivot = 0
    for j in range(len(a[0])-1):
        chosen = next((i for i in range(pivot,len(a)) if a[i][j]),None)
        if chosen is None:
            continue
        a[chosen],a[pivot] = a[pivot],a[chosen]
        value = a[pivot][j]
        a[pivot] = [x/value for x in a[pivot]]
        for k,row in enumerate(a):
            if k!=pivot and row[j]:
                a[k] = [v-row[j]*w for v,w in zip(row,a[pivot],strict=True)]
        pivot += 1
        if pivot==len(a):
            break
    if any(row[-1] for row in a[pivot:]):
        return None
    return a[:pivot]


def estimator(columns, target):
    basis = reduced([(*x,v) for x,v in zip(columns,target,strict=True)])
    if basis is None:
        return None
    independent = [r[:-1] for r in basis]
    rhs = [r[-1] for r in basis]
    gram = [[dot(x,y) for y in independent]+[b] for x,b in zip(independent,rhs,strict=True)]
    solved = reduced(gram)
    multipliers = [row[-1] for row in solved]
    weights = [dot(multipliers,x) for x in zip(*independent,strict=True)]
    assert [dot(weights,x) for x in columns]==list(target)
    return weights


def design(second, dropped=(), times=None, curvature=True):
    rows = []
    if times is None:
        times = [[F(i) for i in range(-5,6,2)] for _ in range(2)]
    for visit,order in enumerate((mirror(CURRENT),mirror(second))):
        for slot,(level,t) in enumerate(zip(order,times[visit],strict=True)):
            if visit*6+slot in dropped:
                continue
            attributes = [int(level=="middle"),int(level=="high")]
            for session in range(2):
                block = [1,t] + ([t*t] if curvature else [])
                attributes.extend(block if visit==session else [0]*len(block))
            rows.append(attributes)
    return list(zip(*rows,strict=True))


def complete(second, dropped=(), times=None, curvature=True):
    columns = design(second,dropped,times,curvature)
    result = {}
    for key,c in CONTRASTS.items():
        w = estimator(columns,c+(0,)*(len(columns)-2))
        if w is None:
            result[key] = None
        else:
            result[key] = {"weights":[str(x) for x in w],"varianceUnitPairNoise":str(dot(w,w))}
    return result


def exclusions(second, size, base):
    worst = F(0)
    missing = []
    for dropped in combinations(range(12),size):
        result = complete(second,dropped)
        lost = [k for k in result if result[k] is None]
        if lost:
            missing.append({"omittedPairOrdinalsZeroBased":dropped,"lostContrasts":lost})
        for key,row in result.items():
            if row:
                ratio = F(row["varianceUnitPairNoise"])/F(base[key]["varianceUnitPairNoise"])
                worst = max(worst,ratio)
    return {"caseCount":len(list(combinations(range(12),size))),
            "contrastsLostByCase":missing,"worstFiniteVarianceFactorVersusComplete":str(worst)}


def model():
    first = ("low","middle","high")
    fixed = complete(first)
    assert all(value is None for value in fixed.values())
    baseline = complete(first,curvature=False)
    templates = ((F(-1,2),F(1,2),0,0,F(1,2),F(-1,2)),(0,F(-1,2),F(1,2),F(1,2),F(-1,2),0))
    times = list(range(-5,6,2))
    assert all(dot(w,times)==0 for w in templates)
    leakage=[dot(w,[t*t for t in times]) for w in templates]
    assert leakage == [-16,-8]
    records=[]
    for second in permutations(CURRENT):
        base = complete(second)
        row = {"secondSessionOrder":mirror(second),"complete":base}
        if all(base.values()):
            row["varianceFactorsVersusOnlyLinearDrift"] = {
                k:str(F(base[k]["varianceUnitPairNoise"])/F(baseline[k]["varianceUnitPairNoise"]))
                for k in base
            }
            row["oneFlatPairMissing"]=exclusions(second,1,base)
            row["twoFlatPairsMissing"]=exclusions(second,2,base)
        records.append(row)
    q = {dose:(25,9,1)[i] for i,dose in enumerate(CURRENT)}
    first_shift = [q[b]-q[a] for a,b in zip(CURRENT,CURRENT[1:])]
    for row in records:
        second_q = {dose:(25,9,1)[i] for i,dose in enumerate(row["secondSessionOrder"][:3])}
        v = [second_q[b]-second_q[a] for a,b in zip(CURRENT,CURRENT[1:])]
        determinant = first_shift[0]*v[1]-first_shift[1]*v[0]
        row["betweenSessionQuadraticConfoundingDeterminant"] = determinant
        assert all(row["complete"].values()) == (determinant!=0)
    q_by_level = {"low":25,"middle":9,"high":1}
    dose_only = [q_by_level[level]-25 for level in mirror(CURRENT)]
    drift_only = [t*t-25 for t in times]
    assert dose_only==drift_only
    ranked = [r for r in records if all(r["complete"].values())]
    best = min(ranked,key=lambda r:max(map(F,r["varianceFactorsVersusOnlyLinearDrift"].values())))
    return {"existingSequenceBothSessions":mirror(CURRENT),
            "identicalIllustrativePairResponsesFromDoseOnlyOrDriftOnly":dose_only,
            "minimaxSecondSessionOrderUnderUnitPairNoise":best["secondSessionOrder"],
            "linearOnlyCompleteReference":baseline,"quadraticDriftCompleteUnderExistingOrder":fixed,
            "equalSpacingWithinSessionSimpleMeanLinearLeakage":[0,0],
            "equalSpacingWithinSessionSimpleMeanQuadraticLeakage":[str(x) for x in leakage],
            "secondSessionOrderAudit":records}


def main():
    parser = ArgumentParser(description=__doc__)
    for name in ("proposal","historical_report","output"):
        parser.add_argument(name,type=Path)
    arg = parser.parse_args()
    proposal = pin(arg.proposal,PROPOSAL_SHA).decode()
    if 'order=LEVELS+tuple(reversed(LEVELS))' not in proposal:
        raise ValueError("Frozen dose order differs")
    history = json.loads(pin(arg.historical_report,HISTORY_SHA))
    assert history["septemberFlatPairs"] == 8 and history["verifiedDarkFrames"] == 20
    assert history["instrumentSerialAttested"] is False and history["controlledIlluminationUsed"] is False
    report = {
        "schema":"BKL051_F06_EQUAL_DURATION_LAG_DOSE_ORDER_AUDIT_V1",
        "sourceProposalSha256":PROPOSAL_SHA,"historicalReportSha256":HISTORY_SHA,
        "pairTimeCoordinates":[-5,-3,-1,1,3,5],
        "scope":"Two sessions and pair-level response at one exposure duration. Two mean band contrasts shared across sessions.",
        "withinSessionCovarianceModel":"Independent offset and linear or quadratic drift by session, ordinal pair midpoint.",
        "estimatedUnitPairNoiseVarianceIsIllustrative":True,
        "actualPairMidpointsMeasured":False,"dosePhysicallyMeasured":False,"frozenRosterChanged":False,
        "admissionRequested":False,"scientificClosure":False,**model(),
    }
    with arg.output.open("x", encoding="utf-8", newline="\n") as f:
        json.dump(report,f,indent=2,allow_nan=False)
        f.write("\n")


if __name__=="__main__":
    main()
