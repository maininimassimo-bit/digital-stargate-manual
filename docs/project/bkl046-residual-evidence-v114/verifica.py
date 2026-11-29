"""Independently recalculate the frozen endpoint from the persisted aperture rows."""
from fractions import Fraction
from hashlib import sha256
from itertools import product
import json
from math import isclose,log
from pathlib import Path
from statistics import median
import sys

ROLES=("nominalFirst","offsetFirst")


def recompute(rows):
    seen={row["sourceId"] for row in rows}
    assert len(seen)==len(rows)
    train=[]
    trial=[]
    for row in rows:
        a,b=row["fluxA"],row["fluxB"]
        if a<=0 or b<=0:
            continue
        ids=(row["ccd"],row["partnerCCD"])
        datum=log(a/b)
        if 2 not in ids:
            train.append((ids,datum))
        elif ids==(2,2):
            trial.append(datum)
    ordered=[sorted({ids[k] for ids,_ in train}) for k in (0,1)]
    good=len(train)>=12 and all(len(c)>=2 for c in ordered)
    # The median of shifted values equals their median minus the same constant.
    return len(trial),len(train),ordered,good and len(trial)>=12,(
        median(trial)-median(d for _,d in train) if good and trial else None)


def main(root):
    raw=(root/"riepilogo.json").read_bytes()
    summary=json.loads(raw)
    data=(root/"misure.json").read_bytes()
    assert sha256(data).hexdigest()==summary["detailsSha256"]
    apertures=json.loads(data)
    assert len(apertures)==22 and len(summary["nights"])==11
    contrasts=[]
    failed=[]
    for night in summary["nights"]:
        levels=[]
        for role in ROLES:
            row=night[role]
            count,train,detectors,eligible,value=recompute(apertures[row["field"]])
            assert (count,train,detectors,eligible)==(row["ccd2Both"],row["calibratorStars"],
                [row["calibratorReferenceCCDs"],row["calibratorPartnerCCDs"]],row["eligible"])
            if value is None:
                assert row["medianSignedLogResidual"] is None
            else:
                assert isclose(value,row["medianSignedLogResidual"],rel_tol=0,abs_tol=5e-15)
            if eligible:
                levels.append(value)
            else:
                failed.append(dict(night=night["night"],role=role,field=row["field"],
                    ccd2Stars=count,calibratorStars=train,calibratorDetectorCounts=list(map(len,detectors))))
        eligible=len(levels)==2
        assert eligible==night["eligible"]
        if eligible:
            residual=levels[1]-levels[0]
            assert isclose(residual,night["orderContrast"],rel_tol=0,abs_tol=5e-15)
            contrasts.append(night["orderContrast"])
        else:
            assert night["orderContrast"] is None
    signs=sum(x>0 for x in contrasts)
    assert summary["eligibleNights"]==len(contrasts) and summary["positiveEligibleNights"]==signs
    if len(contrasts)==11:
        numerator=sum(sum(draw)>=signs for draw in product((0,1),repeat=11))
        assert summary["oneSidedExactP"]==float(Fraction(numerator,2048))
    else:
        assert summary["oneSidedExactP"] is None and not summary["promoteDirectionalContrast"]
    report=dict(reportSha256=sha256(raw).hexdigest(),verifiedFromApertureRows=True,
                failedPairs=failed,eligibleNights=len(contrasts),positiveEligibleNights=signs,
                descriptiveMedianLogContrast=median(contrasts) if contrasts else None,
                oneSidedExactP=summary["oneSidedExactP"],scientificClosure=False)
    with (root/"verifica.json").open("x",encoding="ascii") as target:
        json.dump(report,target,sort_keys=True,indent=2)
    print(json.dumps(report))


if __name__=="__main__":
    main(Path(sys.argv[1]))
