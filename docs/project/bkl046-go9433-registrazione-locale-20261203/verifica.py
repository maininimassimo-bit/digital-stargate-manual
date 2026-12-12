from hashlib import sha256
import json
from pathlib import Path
import sys

PHYSICAL_PROTOCOL="5a46d45967c7e179955205696f38326afe5daef3be6af48e07f7b317b694b79d"


def checked(path,pin):
    content=path.read_bytes()
    if sha256(content).hexdigest()!=pin:
        raise ValueError(f"Pin differs: {path.name}")
    return content


def as_json(path,pin):
    return json.loads(checked(path,pin))


def read_engine(root,deps,disk,scope):
    path=root/"bkl046-ngc104-go9433-crowding-v761"/"flux-crowding.py"
    source=checked(path,scope["engineSha256"]).decode()
    boundary="\none,reg1=visit("
    anchor="        offsets.append(delta)"
    if source.count(boundary)!=1 or source.count(anchor)!=1:
        raise ValueError("Archived registration boundary changed")
    source=source.partition(boundary)[0].replace(anchor,anchor+
        "\n        captured.append((i,point.copy(),delta.copy(),i%3==0))")
    namespace={"__name__":"fixed_registration","__file__":str(path),"captured":[]}
    previous=sys.argv
    try:
        sys.argv=[str(path),str(root/"bkl046-ngc104-go9433-fits-v756"),
                  str(root/"bkl046-ngc104-go9433-short-matches-v757"/"short-matches.json"),
                  str(disk),str(deps),str(root/"bkl046-ngc104-go9433-pam-v759")]
        exec(compile(source,str(path),"exec"),namespace)
    finally:
        sys.argv=previous
    return namespace


def fit(rows,selected,targets,np):
    close_ordinals={ordinal for uid,_ in targets for ordinal in uid}
    pair_xy=np.vstack([pos for _,pos in targets]) if targets else None
    data=[(pos,offset,is_test) for i,pos,offset,is_test in rows
          if selected[i] not in close_ordinals and
          (pair_xy is None or np.linalg.norm(pair_xy-pos,axis=1).min()>12)]
    train=np.asarray([pos for pos,_,is_test in data if not is_test])
    train_dr=np.asarray([off for _,off,is_test in data if not is_test])
    tests=np.asarray([pos for pos,_,is_test in data if is_test])
    truth=np.asarray([off for _,off,is_test in data if is_test])
    if len(train)<30 or len(tests)<20:
        raise ValueError("Too few isolated centroid anchors")
    median=np.median(train_dr,axis=0)
    valid=np.linalg.norm(train_dr-median,axis=1)<1
    train,train_dr=train[valid],train_dr[valid]
    if len(train)<30:
        raise ValueError("Insufficient robust training data")
    median=np.median(train_dr,axis=0)
    def local(q):
        distance=np.linalg.norm(train-q,axis=1)
        nearest=np.argsort(distance,kind="stable")[:24]
        return np.median(train_dr[nearest],axis=0),float(distance[nearest[-1]])
    held_offsets=np.asarray([local(test)[0] for test in tests])
    errors=np.linalg.norm(truth-median,axis=1)
    local_errors=np.linalg.norm(truth-held_offsets,axis=1)
    diagnostics=[]
    for pair,predicted in targets:
        offset,distance=local(predicted[0])
        diagnostics.append({"pair":pair,"globalToLocalShiftPx":list(map(float,offset-median)),
                            "farthestTrainingAnchorPx":distance})
    return {"train":len(train),"heldOut":len(tests),
            "globalP90Px":float(np.quantile(errors,.9)),"localP90Px":float(np.quantile(local_errors,.9)),
            "globalP50Px":float(np.median(errors)),"localP50Px":float(np.median(local_errors)),
            "targetPredictions":diagnostics}


def main(root,deps,protocol,out):
    reference=as_json(root/"BKL046-GO9433-coppie-saturazione-fisica-20261203"/"protocollo.json",PHYSICAL_PROTOCOL)
    engine=read_engine(root,deps,out.parent,reference)
    np=engine["np"]
    pairs=as_json(root/"bkl046-go9433-observed-close-pairs"/"report.json",reference["observedPairsSha256"])["pairs"]
    repeats=root/"bkl046-ngc104-go9433-repeat-v763"
    baseline=as_json(root/"bkl046-ngc104-go9433-crowding-v761"/"flux-ledger.json",reference["baselineSha256"])
    recovered=as_json(repeats/"repeat-ledger.json",reference["repeatSha256"])
    extra=as_json(repeats/"fits-manifest.json",reference["extraManifestSha256"])
    if recovered["additionalFrames"]!=extra or len(pairs)!=11:
        raise ValueError("Frozen cohort inventory differs")
    engine["manifest"].update({r["root"]:r|{"file":str((repeats/r["file"]).resolve())} for r in extra})
    results=[]
    for visit,(short,*longs) in reference["visits"].items():
        coord,chipkey=("first","sourceExtension") if visit=="visit01" else ("second","targetExtension")
        short_set=engine["read"](short,10)
        for frame_i,rootname in enumerate(longs):
            loaded=engine["read"](rootname,340)
            records=baseline["registration"][visit] if frame_i==0 else recovered["registration"][rootname]
            for ext,short_image in short_set.items():
                data,dq,long_wcs,chip,_=loaded[ext]
                if chip!=short_image[3]:
                    raise ValueError("Detector chip permutation differs")
                short_wcs=short_image[2]
                selected=[(i,r) for i,r in enumerate(engine["sources"]) if r[chipkey]==ext]
                def predict(centres):
                    return long_wcs.all_world2pix(short_wcs.all_pix2world(np.asarray(centres),0),0,
                                                  quiet=True,maxiter=30,tolerance=1e-5)
                guess=predict([r[coord] for _,r in selected])
                engine["captured"].clear()
                _,legacy=engine["registration"](guess,data,dq)
                if legacy!=records[str(ext)]:
                    raise ValueError("Archived exact registration failed replay")
                targets=[]
                for pair in pairs:
                    content=pair[visit]
                    if content["points"][0]["extension"]!=ext:
                        continue
                    targets.append((pair["sourceOrdinals"],predict([p["measuredCenter"] for p in content["points"]])))
                row=fit(engine["captured"],[i for i,_ in selected],targets,np)
                results.append(dict(exposure=rootname,visit=visit,extension=ext,exactBaselineReplayed=True,**row))
    if len(results)!=12 or sum(len(r["targetPredictions"]) for r in results)!=66:
        raise ValueError("Unexpected frame or target coverage")
    report={"rows":results,"protocolSha256":sha256(protocol.read_bytes()).hexdigest(),
            "nativeExecutions":0,"scientificClosures":0}
    with out.open("x",encoding="utf-8",newline="\n") as f:
        json.dump(report,f,indent=2,sort_keys=True,allow_nan=False)
        f.write("\n")


if __name__=="__main__":
    main(*(Path(value) for value in sys.argv[1:]))
