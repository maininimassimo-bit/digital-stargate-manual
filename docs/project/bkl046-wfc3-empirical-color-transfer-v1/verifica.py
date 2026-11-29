from hashlib import sha256
import json
from math import isclose
from pathlib import Path
from statistics import median,quantiles
import sys

base=Path(__file__).resolve().parent
train=Path(r"O:\BKL046-WFC3-EE-ufficiale-v1\riscontro.json")
application=Path(r"O:\BKL046-WFC3-EE-ammassi-v1\riscontro.json")
colors=("F438W-F606W","F606W-F814W","F438W-F814W")

def digest(raw):
    return sha256(raw).hexdigest()

def checked(path,pin):
    raw=path.read_bytes()
    assert digest(raw)==pin,path
    return raw

def calibrate(visits):
    assert len(visits)>=3
    a,b=(median(row["observed"][color] for row in visits) for color in colors[:2])
    return dict(zip(colors,(a,b,a+b),strict=True))

def summary(errors):
    abs_errors=list(map(abs,errors))
    size=len(abs_errors)
    assert size in (11,12)
    return dict(medianAbsolute=median(abs_errors),
        p90Absolute=quantiles(abs_errors,n=10,method="inclusive")[8],
        withinTen=sum(value<=10 for value in abs_errors))

def chip_model(chip,visits,stars):
    assert len(visits)=={1:4,2:5}[chip]
    assert len(stars)=={1:11,2:12}[chip]
    assert len({(row["star"],row["visit"]) for row in visits})==len(visits)
    prediction=calibrate(visits)
    leaveouts=[(row["visit"],calibrate(visits[:i]+visits[i+1:])) for i,row in enumerate(visits)]
    rows=[]
    for star in stars:
        observed=star["observed"]
        assert set(observed)==set(colors)
        assert isclose(observed[colors[0]]+observed[colors[1]],observed[colors[2]],rel_tol=0,abs_tol=1e-10)
        residuals={color:observed[color]-prediction[color] for color in colors}
        rows.append(dict(peak=star["referencePeak"], observed=observed,physicalChip=star["errors"]["physicalChip"],
                         empirical=residuals,leaveout={visit:{color:observed[color]-ref[color] for color in colors}
                                                       for visit,ref in leaveouts}))
    by_color={}
    for color in colors:
        methods={method:summary([row[method][color] for row in rows]) for method in ("observed","physicalChip","empirical")}
        table=methods["physicalChip"]["medianAbsolute"]
        leaveout_medians={visit:median(abs(row["leaveout"][visit][color]) for row in rows) for visit,_ in leaveouts}
        by_color[color]=dict(methods,leaveoutMedianRange=[min(leaveout_medians.values()),max(leaveout_medians.values())],
            empiricalBetterThanTableForAllLeaveouts=all(value<table for value in leaveout_medians.values()))
    return dict(visits=[dict(star=row["star"],visit=row["visit"],geometry=row["geometry"]) for row in visits],
                prediction=prediction,summary=by_color,rows=rows)

def main():
    assert sys.argv[1:] in ([],["--verify"])
    path=base/"protocollo.json"
    pin=(base/"protocollo.sha256").read_text().strip()
    plan=json.loads(checked(path,pin).decode("utf-8-sig"))
    standards=json.loads(checked(train,plan["standardsSha256"]))
    external=json.loads(checked(application,plan["fieldSha256"]))
    assert standards["scientificClosures"]==external["scientificClosures"]==0
    cluster,=[row for row in external["fields"] if row["target"]=="NGC104"]
    omega,=[row for row in external["fields"] if row["target"]!="NGC104"]
    assert all(not block["sourceRows"] for block in omega["chips"])
    assert len(standards["visits"])==9
    chips={str(block["chip"]):chip_model(block["chip"],
              [row for row in standards["visits"] if row["geometry"]["chip"]==block["chip"]],
              block["sourceRows"]) for block in cluster["chips"]}
    assert len(chips)==2
    result=dict(protocolSha256=pin,trainingVisits=9,externalSources=23,omegaAdmittedSources=0,
        directTransferIndependentField=True,rotationalPSFModelVerified=False,nativeExecutions=0,
        scientificClosures=0,chips=chips)
    raw=(json.dumps(result,indent=2,sort_keys=True,allow_nan=False)+"\n").encode()
    p=base/"riscontro.json"
    if sys.argv[1:]:
        assert p.read_bytes()==raw
    else:
        with p.open("xb") as handle:
            handle.write(raw)
    print(json.dumps({chip:m["summary"] for chip,m in chips.items()}))

if __name__=="__main__":
    main()
