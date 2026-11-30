from collections import Counter,defaultdict
from hashlib import sha256
import json
from pathlib import Path
import sys
from zipfile import ZipFile

def encode(value):
    return (json.dumps(value,allow_nan=False,sort_keys=True,indent=2)+"\n").encode()

def h(raw):
    return sha256(raw).hexdigest()

def load(raw,expected):
    if h(raw)!=expected:
        raise ValueError("changed data digest")
    return json.loads(raw)

def main(base, protocol_path, source_2003, source_2013, reference_archive, estimator_path):
    plan=json.loads(protocol_path.read_bytes())
    if h(reference_archive.read_bytes())!=plan["referenceArchiveSha256"]:
        raise ValueError("wrong reference archive")
    with ZipFile(reference_archive) as z:
        references=load(z.read("riscontro.json"),plan["referenceMeasurementsSha256"])
    raw=estimator_path.read_bytes()
    if h(raw)!=plan["estimatorSha256"]:
        raise ValueError("wrong estimator")
    candidate={"__name__":"exact_v231"}
    exec(compile(raw,str(estimator_path),"exec"),candidate)
    estimate,checked,scores=(candidate[name] for name in ("estimate","checked","scores"))
    sources={"2003":source_2003,"2013":source_2013}
    ref=dict(zip(sources,references,strict=True))
    seen={run for pair in references for run in pair["runs"]}
    summary=[]
    detail=[]
    for epoch, filename in sources.items():
        descriptors=plan["sources"][epoch]
        all_fields=load(filename.read_bytes(),descriptors["sha256"])["fieldMeasurements"]
        if set(all_fields)!=set(descriptors["fields"]):
            raise ValueError("unexpected fields")
        other="2013" if epoch=="2003" else "2003"
        for field,data in sorted(all_fields.items()):
            runs=data["runs"]
            if runs!=descriptors["fields"][field] or len(set(runs))!=2 or seen.intersection(runs):
                raise ValueError("shared or unexpected exposure")
            seen.update(runs)
            tiles=data["tiles"]
            if len({(t["ccd"],*t["center"]) for t in tiles})!=len(tiles):
                raise ValueError("duplicate field tile")
            grouped=defaultdict(list)
            for tile in tiles:
                grouped[(tile["ccd"],tile["partnerCCD"])].append(tile)
            for side in plan["sides"]:
                for cohort in plan["cohorts"]:
                    folds=[]
                    all_predictions=[]
                    for (a,b),group in sorted(grouped.items()):
                        if cohort=="localCcdDisjoint":
                            train=[t for t in tiles if t["ccd"]!=a and t["partnerCCD"]!=b]
                        else:
                            selected=epoch if cohort=="referenceSameYear" else other
                            train=ref[selected]["tiles"]
                        meta=dict(fold=[a,b],trainingTiles=len(train),testTiles=len(group))
                        if len(train)<plan["minimumTrainingTiles"]:
                            folds.append(dict(meta,status="INSUFFICIENT_TRAINING"))
                            continue
                        prediction=estimate(train,side)
                        folds.append(dict(meta,status="EVALUATED",prediction=prediction))
                        for row in group:
                            all_predictions.append(dict(fold=[a,b],center=row["center"],prediction=prediction,observed=checked(row,side)))
                    if len(all_predictions)!=sum(x["testTiles"] for x in folds if x["status"]=="EVALUATED"):
                        raise ValueError("missing predictions")
                    index=dict(epoch=epoch,field=field,runs=runs,side=side,training=cohort)
                    summary.append(dict(index,originallySelected=len(tiles),evaluated=len(all_predictions),
                                        folds=folds,scores=scores(all_predictions) if all_predictions else None))
                    detail.append(dict(index,predictions=all_predictions))
    changes=[]
    for cohort in plan["cohorts"]:
        for side in plan["primarySides"]:
            outcomes=Counter()
            for group in summary:
                if group["side"]!=side or group["training"]!=cohort:
                    continue
                values=group["scores"]
                if values is None:
                    outcomes["unscored"]+=1
                    continue
                errors={role:[values[key][role]["medianAbsoluteRelativeError"] for key in ("independent","covariance")]
                        for role in plan["quantities"]}
                if any(after==before for before,after in errors.values()):
                    outcomes["tie"]+=1
                    continue
                improved=[role for role,(before,after) in errors.items() if after<before]
                outcomes["both" if len(improved)==2 else improved[0]+"Only" if improved else "neither"]+=1
            changes.append(dict(training=cohort,side=side,fields=dict(sorted(outcomes.items()))))
    common=dict(protocolSha256=h(protocol_path.read_bytes()),targetExposurePairs=8,referenceExposurePairs=2,
                newAcquisitions=0,nativeRuns=0,scientificClosures=0)
    for leaf,value in (("riepilogo.json",dict(common,groups=summary,changeByField=changes)),
                       ("predizioni.json",dict(common,groups=detail))):
        with (base/leaf).open("xb") as out:
            out.write(encode(value))
    print(json.dumps(changes))

if __name__=="__main__":
    main(*map(Path,sys.argv[1:]))
