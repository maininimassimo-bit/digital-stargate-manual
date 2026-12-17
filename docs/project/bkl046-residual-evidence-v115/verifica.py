"""Regress coverage from sealed inputs without consuming a photometric residual."""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
from proietta import load,tally
from seleziona import select


def pin(raw):
    return sha256(raw).hexdigest()


def fixture():
    def field(name,run):
        matrix=[[0]*4 for _ in range(4)]
        matrix[1][1]=12
        matrix[0][2]=6
        matrix[2][3]=6
        return dict(field=name,runs=[run,run+1],counts=matrix)

    def match(night,priority,a,b):
        return dict(night=night,nominalFirst=a,offsetFirst=b,
                    priority=[priority,2,20,a["runs"],b["runs"]])

    preferred=match("2003-11-01",1,field("1001",100),field("1002",200))
    alternative=match("2003-11-01",2,field("1003",300),field("1004",400))
    second=match("2003-11-02",1,field("1001",500),field("1005",600))
    options=dict(schema="BKL046_IGAPS_APERTURE_COUNTS_ONLY_V1",mode="PROSPECTIVE_COVERAGE",
                 selectionInputs=[preferred,second,alternative])
    result=select(options)["selected"]
    assert len(result)==2 and result[0]["fields"]==["1003","1004"]
    injected=deepcopy(options)
    injected["selectionInputs"][0]["nominalFirst"]["fluxA"]=5
    try:
        select(injected)
    except AssertionError:
        pass
    else:
        raise AssertionError("Photometric data accepted by the selector")


def main(root,source,cohort_path):
    plan=json.loads((root/"protocollo.json").read_bytes())
    original=load(source/"misure.json",plan["retrospectiveInputs"]["misure.json"])
    previous=load(source/"verifica.json",plan["retrospectiveInputs"]["verifica.json"])
    raw=load(cohort_path,plan["sealedDemoCohortSha256"])
    counts=json.loads((root/"conteggi.json").read_bytes())
    assert counts["selectionInputs"]==tally(raw,original)
    swapped={field:[dict(row,fluxA=row["fluxB"],fluxB=row["fluxA"]) for row in rows]
             for field,rows in original.items()}
    assert counts["selectionInputs"]==tally(raw,swapped)
    answer=select(counts)
    actual=json.loads((root/"eligibilita.json").read_bytes())
    assert actual==answer and len(actual["selected"])==previous["eligibleNights"]==7
    refused=[]
    for match in actual["evaluatedMatches"]:
        for mode in ("nominalFirst","offsetFirst"):
            row=match[mode]
            if not row["eligible"]:
                refused.append(dict(field=row["field"],ccd2Stars=row["targetStars"],
                    calibratorStars=row["scaleStars"],role=mode,night=match["night"]))
    expected=[{key:row[key] for key in refused[0]} for row in previous["failedPairs"]]
    assert refused==expected
    prior=json.loads((root/"eligibilita-primo.json").read_bytes())
    assert actual==prior
    fixture()
    checked=dict(eligibilitySha256=pin((root/"eligibilita.json").read_bytes()),eligibleNights=7,
                 refused=refused,residueSignFlipDidNotAffectCounts=True,foreignFieldRejected=True,
                 maximumDisjointSelectionFixturePassed=True,retrospectiveOnly=True,
                 prospectiveCohortSelected=False,scientificClosure=False)
    with (root/"verifica.json").open("x",encoding="ascii") as stream:
        json.dump(checked,stream,sort_keys=True,indent=2)
    print(json.dumps(checked))


if __name__=="__main__":
    main(*map(Path,sys.argv[1:]))
