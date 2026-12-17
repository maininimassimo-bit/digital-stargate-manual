"""Select eligible matches from detector counts and metadata, without flux inputs."""
from collections import defaultdict
from datetime import date
import json
from math import isfinite
from pathlib import Path
import re
import sys

ROLES=("nominalFirst","offsetFirst")


def pair(row):
    assert set(row)=={"field","runs","counts"}
    assert type(row["field"]) is str and re.fullmatch(r"[0-9]{4}",row["field"])
    assert type(row["runs"]) is list and len(row["runs"])==2
    assert all(type(run) is int and run>0 for run in row["runs"])
    assert row["runs"][0]!=row["runs"][1]
    matrix=row["counts"]
    assert type(matrix) is list and len(matrix)==4
    assert all(type(r) is list and len(r)==4
               and all(type(n) is int and 0<=n<=20000 for n in r) for r in matrix)
    scale_ccds=(0,2,3)
    reference=[i+1 for i in scale_ccds if any(matrix[i][j] for j in scale_ccds)]
    partner=[j+1 for j in scale_ccds if any(matrix[i][j] for i in scale_ccds)]
    stars=sum(matrix[i][j] for i in scale_ccds for j in scale_ccds)
    target=matrix[1][1]
    reason=[]
    if target<12:
        reason.append("TARGET_STARS_BELOW_12")
    if stars<12:
        reason.append("SCALE_STARS_BELOW_12")
    if min(len(reference),len(partner))<2:
        reason.append("SCALE_DETECTOR_COVERAGE")
    return dict(field=row["field"],runs=row["runs"],targetStars=target,scaleStars=stars,
                scaleReferenceCCDs=reference,scalePartnerCCDs=partner,reasons=reason,eligible=not reason)


def select(payload):
    assert set(payload)=={"schema","mode","selectionInputs"}
    assert payload["schema"]=="BKL046_IGAPS_APERTURE_COUNTS_ONLY_V1"
    assert payload["mode"] in ("RETROSPECTIVE_REGRESSION","PROSPECTIVE_COVERAGE")
    checked=[]
    by_night=defaultdict(list)
    seen=set()
    for item in payload["selectionInputs"]:
        assert set(item)=={"night","priority",*ROLES}
        assert date.fromisoformat(item["night"]).isoformat()==item["night"]
        a,b=(pair(item[role]) for role in ROLES)
        runs=a["runs"]+b["runs"]
        assert a["field"]!=b["field"] and len(set(runs))==4
        rank=item["priority"]
        assert type(rank) is list and len(rank)==5 and rank[-2:]==[a["runs"],b["runs"]]
        assert all(type(v) in (int,float) and isfinite(v) and v>=0 for v in rank[:3])
        identity=tuple(runs)
        assert identity not in seen
        seen.add(identity)
        outcome=dict(night=item["night"],priority=rank,nominalFirst=a,offsetFirst=b,
                     eligible=a["eligible"] and b["eligible"])
        checked.append(outcome)
        by_night[item["night"]].append(outcome)
    options=[sorted((choice for choice in matches if choice["eligible"]),key=lambda item:item["priority"])
             for _,matches in sorted(by_night.items())]
    best=[]

    def visit(index,chosen,used_fields,used_runs):
        nonlocal best
        remaining=len(options)-index
        if len(chosen)+remaining<=len(best):
            return
        if index==len(options):
            best=list(chosen)
            return
        for item in options[index]:
            a,b=(item[role] for role in ROLES)
            names={a["field"],b["field"]}
            runs=set(a["runs"]+b["runs"])
            if names.isdisjoint(used_fields) and runs.isdisjoint(used_runs):
                visit(index+1,[*chosen,item],used_fields|names,used_runs|runs)
        visit(index+1,chosen,used_fields,used_runs)

    visit(0,[],set(),set())
    selected=[]
    for item in best:
        a,b=(item[role] for role in ROLES)
        selected.append(dict(night=item["night"],fields=[a["field"],b["field"]],
                             runs=sorted(a["runs"]+b["runs"])))
    return dict(schema="BKL046_IGAPS_ELIGIBILITY_REPORT_V1",mode=payload["mode"],
                evaluatedMatches=checked,selected=selected,selectionUsesResidual=False,
                scientificClosure=False)


if __name__=="__main__":
    input_path,output_path=map(Path,sys.argv[1:])
    value=select(json.loads(input_path.read_bytes()))
    raw=(json.dumps(value,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
    with output_path.open("xb") as report:
        report.write(raw)
    print("Eligible nights",len(value["selected"]))
