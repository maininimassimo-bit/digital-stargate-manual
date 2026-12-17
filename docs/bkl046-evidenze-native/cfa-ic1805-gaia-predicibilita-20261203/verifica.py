"""Replay Gaia registration, then score held-out predictions of residual vectors."""
from hashlib import sha256
import json
from math import hypot
from pathlib import Path
import sys

CODE = "2b6cebd517fc367ae899390d5333c18d214b02b41dd1522f8da1d6a3c0d48326"
GAIA = "1670e598211ff0a4a87c217422a8f84905c62eab180f2c38cb7a7f40fcaf65aa"
GREEN = "5aa721557e500f9fcb3ee03cfcb4f8a12c84a90797e9cdd425169cd8481f2588"
MIN_HISTORY = 8
MIN_OTHER_TILE = 12


def require(ok, label):
    if not ok:
        raise ValueError(label)


def pinned(path, expected):
    raw = path.read_bytes()
    require(sha256(raw).hexdigest()==expected,"PIN:"+path.name)
    return raw


def replay(root, vc, deps, output):
    folder=root/"BKL046-CFA-IC1805-Gaia-registrazione-v1"
    script=folder/"confronto.py"
    source=pinned(script,CODE).decode()
    before, sentinel, _ = source.partition('with output.open("x"')
    require(bool(sentinel),"NO_WRITE_BOUNDARY")
    needle='            rows.append({"member":member["member"],"starOrdinal":k,'
    require(before.count(needle)==1,"NO_VECTOR_OBSERVER_BOUNDARY")
    before=before.replace(needle,'            vectors.append(np.asarray(values))\n'+needle)
    scope={"__file__":str(script),"vectors":[]}
    prior=sys.argv
    try:
        sys.argv=[str(value) for value in (script,root,vc,deps,output)]
        exec(compile(before,str(script),"exec"),scope)
    finally:
        sys.argv=prior
    baseline=json.loads(pinned(folder/"riscontro.json",GAIA))
    require(json.loads(json.dumps(scope["report"]))==baseline,"GAIA_BASELINE_NOT_REPRODUCED")
    return scope


def compare(scope, parity):
    np = scope["np"]
    rows = scope["rows"]
    tiles = scope["stars"]["referenceTiles"]
    frames = [r["member"] for r in scope["members"][1:]]
    values = np.asarray(scope["vectors"])
    require(values.shape==(1123,4,2) and len(frames)==38,"VECTOR_SCOPE")
    selected = {(row["member"],row["starOrdinal"]) for row in parity["rows"]
                if hypot(*row["differenceXY"])<=.30}
    groups = {f:[] for f in frames}
    for i, row in enumerate(rows):
        if (row["member"],row["starOrdinal"]) in selected:
            groups[row["member"]].append(i)
    require(sum(len(indices) for indices in groups.values())==630,"CUT_CHANGED")

    history = {}
    scored = []
    for frame, indices in groups.items():
        for i in indices:
            star = rows[i]["starOrdinal"]
            prev = history.get(star,[])
            other = [j for j in indices if tiles[rows[j]["starOrdinal"]] != tiles[star]]
            if len(prev)<MIN_HISTORY or len(other)<MIN_OTHER_TILE:
                continue
            observed = values[i,2]
            persistent=np.median(values[prev,2],axis=0)
            frame_shift=np.median(values[other,2],axis=0)
            scored.append({"frame":frame,"star":star,"history":len(prev),"otherTileStars":len(other),
                           "normPx":np.linalg.norm([observed,observed-persistent,observed-frame_shift,
                                                    values[i,3]],axis=1).tolist()})
        for i in indices:
            history.setdefault(rows[i]["starOrdinal"],[]).append(i)
    require(len(scored)>20,"INSUFFICIENT_COMMON_EVALUATION")

    def summary(cohort):
        norms=np.asarray([r["normPx"] for r in cohort])
        return {"pairs":len(cohort),"stars":len({r["star"] for r in cohort}),
                "frames":len({r["frame"] for r in cohort}),
                "p90Px":np.quantile(norms,.9,axis=0).tolist(),
                "medianPx":np.median(norms,axis=0).tolist(),
                "within0.30Px":(norms<=.30).sum(axis=0).tolist()}

    # Quantify both corrections on identical held-out rows. Leave-group-out is
    # a sensitivity summary of those scored rows, without treating them as IID.
    bounds={}
    for key in ("star","frame"):
        score=[]
        for value in sorted({r[key] for r in scored}):
            reduced=summary([r for r in scored if r[key]!=value])["p90Px"]
            score.append([reduced[1]-reduced[0],reduced[2]-reduced[0]])
        bounds[key]=[np.min(score,axis=0).tolist(),np.max(score,axis=0).tolist()]
    output = {"schema":"BKL046_IC1805_GAIA_RESIDUAL_PREDICTABILITY_V1",
              "sourceReportSha256":GAIA,"parityReportSha256":GREEN,
              "gaiaBaselineReproduced":True,"pairedGreenGaia":1123,"selectedBeforeSupport":630,
              "minimumEarlierFramesPerStar":MIN_HISTORY,"minimumOtherTileStarsInTargetFrame":MIN_OTHER_TILE,
              "residualDefinitions":["gaiaDifferentialUncorrected","subtractSameStarPriorMedian",
                                     "subtractOtherTilesSameFrameMedian","directDetectorReference"],
              "commonEvaluation":summary(scored),"differenceP90SensitivityPx":bounds,
              "noNativeExecutions":True,"scientificClosures":0}
    vectors = [{"member":row["member"],"starOrdinal":row["starOrdinal"],"vectorsPx":values[i].tolist(),
                "selected":(row["member"],row["starOrdinal"]) in selected} for i,row in enumerate(rows)]
    return output,vectors


def write(path, data):
    with path.open("x", encoding="utf-8",newline="\n") as out:
        json.dump(data,out,sort_keys=True,indent=2,allow_nan=False)
        out.write("\n")


if __name__=="__main__":
    root,vc,deps,result,vectors=map(Path,sys.argv[1:])
    scope=replay(root,vc,deps,result)
    data=json.loads(pinned(root/"BKL046-CFA-IC1805-parita-verdi-v1"/"riscontro.json",GREEN))
    report,detail=compare(scope,data)
    write(vectors,detail)
    report["vectorArchiveSha256"]=sha256(vectors.read_bytes()).hexdigest()
    write(result,report)
