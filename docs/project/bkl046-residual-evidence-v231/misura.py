from collections import defaultdict
from hashlib import sha256
import json
from math import isclose, isfinite, sqrt
from pathlib import Path
from statistics import median
import sys
from zipfile import ZipFile

def require(ok,reason):
    if not ok:
        raise ValueError(reason)

def read_pinned(name,pin):
    raw=name.read_bytes()
    require(sha256(raw).hexdigest()==pin,"input digest changed: "+name.name)
    return raw

def rho(observed):
    return observed["cross"]/sqrt(observed["varA"]*observed["varB"])

def checked(tile,side):
    row=tile["apertures"][str(side)]
    values=[row[key] for key in ("varA","varB","sum","difference","cross","correlation")]
    require(all(isfinite(value) for value in values),"nonfinite original statistic")
    a,b,plus,minus,cross,r=values
    require(min(a,b,plus,minus)>0 and abs(r)<1
            and isclose((a+b)/2+cross,plus,rel_tol=1e-12,abs_tol=1e-12)
            and isclose((a+b)/2-cross,minus,rel_tol=1e-12,abs_tol=1e-12)
            and isclose(rho(row),r,rel_tol=1e-12,abs_tol=1e-12),"original covariance identity changed")
    return row

def estimate(train,side):
    rows=[checked(tile,side) for tile in train]
    a,b=(median(row[key] for row in rows) for key in ("varA","varB"))
    r=median(rho(row) for row in rows)
    variance=(a+b)/2
    cross=r*sqrt(a*b)
    require(min(a,b,variance-cross,variance+cross)>0,"inadmissible prediction")
    return dict(varA=a,varB=b,correlation=r,independent=dict(sum=variance,difference=variance),
                covariance=dict(sum=variance+cross,difference=variance-cross))

def scores(groups):
    outcomes={}
    for mode in ("independent","covariance"):
        by_branch={}
        for branch in ("sum","difference"):
            folds=defaultdict(list)
            for row in groups:
                folds[tuple(row["fold"])].append(row["prediction"][mode][branch]/row["observed"][branch]-1)
            values=[value for group in folds.values() for value in group]
            by_branch[branch]=dict(
                medianAbsoluteRelativeError=median(map(abs,values)),
                medianSignedRelativeError=median(values),
                foldBalancedMedianAbsoluteRelativeError=median(median(map(abs,group)) for group in folds.values()),
                foldMedianAbsoluteRange=[min(median(map(abs,v)) for v in folds.values()),
                                         max(median(map(abs,v)) for v in folds.values())])
        outcomes[mode]=by_branch
    return outcomes

def run(protocol,data):
    require([pair["runs"] for pair in data]==protocol["acceptedEpochPairs"],"night pair order differs")
    summaries=[]
    evidence=[]
    for index,pair in enumerate(data):
        tiles=pair["tiles"]
        require(len({(t["ccd"],*t["center"]) for t in tiles})==len(tiles),"duplicate evaluation tile")
        groups=defaultdict(list)
        for tile in tiles:
            groups[(tile["ccd"],tile["partnerCCD"])].append(tile)
        for side in protocol["sides"]:
            for model in ("withinEpoch","crossEpoch"):
                accepted=[]
                folds=[]
                for (ccd,partner),group in sorted(groups.items()):
                    if model=="withinEpoch":
                        train=[t for t in tiles if t["ccd"]!=ccd and t["partnerCCD"]!=partner]
                        require(all(t["ccd"]!=ccd and t["partnerCCD"]!=partner for t in train),"detector overlap")
                        require(not any(t in train for t in group),"test tile in training")
                    else:
                        train=data[1-index]["tiles"]
                    meta=dict(fold=[ccd,partner],trainingTiles=len(train),testTiles=len(group))
                    if len(train)<protocol["minimumTrainingTiles"]:
                        require(model=="withinEpoch","cross-night training incomplete")
                        folds.append(dict(meta,status="INSUFFICIENT_TRAINING"))
                        continue
                    predicted=estimate(train,side)
                    require(predicted==estimate(list(reversed(train)),side),"training order affected prediction")
                    folds.append(dict(meta,status="EVALUATED",trained=predicted))
                    for tile in group:
                        row=dict(fold=[ccd,partner],center=tile["center"],observed=checked(tile,side),
                                 prediction=predicted)
                        accepted.append(row)
                require(len(accepted)==sum(f["testTiles"] for f in folds if f["status"]=="EVALUATED"),
                        "evaluation coverage differs")
                key=dict(runs=pair["runs"],side=side,training=model)
                summaries.append(dict(key,tiles=len(accepted),preselectedTiles=len(tiles),folds=folds,
                                      scores=scores(accepted) if accepted else None))
                evidence.append(dict(key,tiles=accepted))
    return summaries,evidence

def main(protocol_file,archive_file,directory):
    protocol=json.loads(protocol_file.read_bytes())
    read_pinned(archive_file,protocol["sourceArchiveSha256"])
    with ZipFile(archive_file) as z:
        data=z.read("riscontro.json")
        upstream=z.read("protocollo-finale.json")
    for raw,key in ((data,"dataSha256"),(upstream,"upstreamProtocolSha256")):
        require(sha256(raw).hexdigest()==protocol[key],key)
    summary,evidence=run(protocol,json.loads(data))
    meta=dict(protocolSha256=sha256(protocol_file.read_bytes()).hexdigest(),
        upstreamSourceSha256=protocol["dataSha256"],newScientificCases=0,scientificClosures=0,
        nativeRuns=0,targetMarginalsUsedForTraining=False)
    for name,content in (("riepilogo.json",dict(meta,groups=summary)),("predizioni.json",dict(meta,groups=evidence))):
        with (directory/name).open("xb") as file:
            file.write((json.dumps(content,allow_nan=False,sort_keys=True,indent=2)+"\n").encode())
    for row in summary:
        branches=row["scores"]
        print(row["runs"][0],row["side"],row["training"],row["tiles"],[
            round(branches[mode]["difference"]["medianAbsoluteRelativeError"],4) for mode in ("independent","covariance")])

if __name__=="__main__":
    main(*map(Path,sys.argv[1:]))
