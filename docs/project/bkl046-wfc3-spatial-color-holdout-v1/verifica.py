from hashlib import sha256
import json
from math import hypot
from pathlib import Path
from statistics import median,quantiles
import sys

base=Path(__file__).resolve().parent
pins={
 "fieldSha256":Path(r"O:\BKL046-WFC3-EE-ammassi-v1\riscontro.json"),
 "standardTransferSha256":Path(r"O:\BKL046-WFC3-EE-standard-trasferimento-v1\riscontro.json"),
 "externalInventorySha256":Path(r"O:\BKL046-WFC3-calibratori-indipendenti-v1\riscontro.json"),
}
colors=("F438W-F606W","F606W-F814W","F438W-F814W")

def digest(raw):
    return sha256(raw).hexdigest()

def read(path,pin):
    raw=path.read_bytes()
    assert digest(raw)==pin,path
    return json.loads(raw.decode("utf-8-sig"))

def point(row):
    return tuple(row["referencePeak"])

def empirical(rows):
    a,b=(median(r["observed"][color] for r in rows) for color in colors[:2])
    return dict(zip(colors,(a,b,a+b),strict=True))

def errors(rows,kind,color):
    absolute=[abs(row["residual"][kind][color]) for row in rows]
    return dict(median=median(absolute),p90=quantiles(absolute,n=10,method="inclusive")[8],
                withinTen=sum(value<=10 for value in absolute))

def holdout(rows,axis,standards):
    order=sorted(rows,key=lambda r:(point(r)[axis],point(r)[1-axis]))
    mid=len(order)//2
    halves=(order[:mid],order[mid:])
    cases=[]
    for direction,training in enumerate(halves):
        subjects=halves[1-direction]
        assert len(training)>=5 and not {point(row) for row in training}&{point(row) for row in subjects}
        bulk=empirical(training)
        for item in subjects:
            x,y=point(item)
            near=sorted(training,key=lambda r:(hypot(x-point(r)[0],y-point(r)[1]),point(r)))[:3]
            local=empirical(near)
            observed=item["observed"]
            residual=dict(zero=observed,table=item["errors"]["physicalChip"],
                standards={c:observed[c]-standards[c] for c in colors},
                complementaryMedian={c:observed[c]-bulk[c] for c in colors},
                complementaryNearestThree={c:observed[c]-local[c] for c in colors})
            cases.append(dict(peak=[x,y],trainingHalf=direction,
                nearestTrainingSources=[dict(peak=point(row),distance=hypot(x-point(row)[0],y-point(row)[1])) for row in near],
                residual=residual))
    assert len(cases)==len({tuple(row["peak"]) for row in cases})==len(rows)
    summary={color:{kind:errors(cases,kind,color) for kind in cases[0]["residual"]} for color in colors}
    return dict(cases=cases,summary=summary)

def main():
    assert sys.argv[1:] in ([],["--verify"])
    pin=(base/"protocollo.sha256").read_text().strip()
    p=read(base/"protocollo.json",pin)
    field,reference,inventory=(read(path,p[key]) for key,path in pins.items())
    assert not inventory["qualifiedVisits"] and len(inventory["triplets"])==16
    assert all(row["state"]=="INCOMPLETE_OR_AMBIGUOUS_SUPPORT" for row in inventory["triplets"])
    cluster,=[row for row in field["fields"] if row["target"]=="NGC104"]
    chips={}
    for region in cluster["chips"]:
        c=str(region["chip"])
        rows=region["sourceRows"]
        standards=reference["chips"][c]["prediction"]
        assert len(rows)=={1:11,2:12}[region["chip"]]
        chips[c]={name:holdout(rows,axis,standards) for axis,name in enumerate(("x","y"))}
    report=dict(protocolSha256=pin,chips=chips,sources=23,externalAdmittedVisits=0,
                independentExposures=False,nativeExecutions=0,scientificClosures=0)
    raw=(json.dumps(report,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
    out=base/"riscontro.json"
    if sys.argv[1:]:
        assert out.read_bytes()==raw
    else:
        with out.open("xb") as handle:
            handle.write(raw)
    for chip,axes in chips.items():
        for axis,row in axes.items():
            s=row["summary"]
            print(chip,axis,json.dumps({c:{n:round(r["p90"],2) for n,r in item.items()} for c,item in s.items()}))

if __name__=="__main__":
    main()
