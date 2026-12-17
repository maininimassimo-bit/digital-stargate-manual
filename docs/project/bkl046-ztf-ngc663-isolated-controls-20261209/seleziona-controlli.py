"""Freeze isolated NGC 663 calibrators and spatial folds from PS1 and ZTF footprints."""
import csv
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
import sys

ROOT = Path(__file__).parent
PLAN = "53f238330c8ce74270677cb72700b3358084ca569bb22364ec2154aff30c8255"


def checked(path, digest):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != digest:
        raise ValueError(f"Hash mismatch: {path.name}")
    return raw


def number(row, field):
    try:
        return float(row[field])
    except ValueError:
        return float("inf")


def main(wide, runtime):
    sys.path.insert(0,str(runtime))
    sys.path.insert(0,"O:/BKL046-N6-PSF-scipy-1.16.3/site")
    import numpy as np
    from scipy.spatial import cKDTree

    plan = json.loads(checked(ROOT / "protocollo-controlli.json",PLAN))
    cohort = json.loads(checked(ROOT / "coorte-r4.json",plan["cohortSha256"]))
    parent = json.loads(checked(wide / "coorte.json",cohort["catalogParentSha256"]))
    catalog = next(r for r in parent["sources"] if r["file"]=="ps1.csv")
    raw = checked(wide / "ps1.csv",catalog["sha256"])
    rows = list(csv.DictReader(StringIO(raw.decode("utf-8-sig"))))
    if len(rows) != parent["catalogRows"]:
        raise ValueError("Catalog size differs")

    geometry = ROOT / "seleziona-r4.py"
    scope = dict(__name__="frozen_geometry",__file__=str(geometry))
    exec(compile(checked(geometry,plan["pairGeometryEngineSha256"]).decode(),str(geometry),"exec"),scope)
    edges = [edge for row in cohort["selected"]["visits"] for edge in scope["edges"](row)]
    center = (26.5875,61.211666666666666)
    positions = np.array([(float(r["raMean"]),float(r["decMean"])) for r in rows])
    scale = np.array([3600*np.cos(np.deg2rad(center[1])),3600])
    xy = (positions-center)*scale
    tree = cKDTree(xy)
    targets = np.array([pos for r in cohort["candidates"] for pos in r["positions"]])
    target_tree = cKDTree((targets-center)*scale)
    target_ids = {row[k] for row in cohort["candidates"] for k in ("faint","bright")}
    low, high = plan["magnitudeLimits"]
    controls = []
    for i, row in enumerate(rows):
        mag = number(row,"rMeanPSFMag")
        err = number(row,"rMeanPSFMagErr")
        if (row["objID"] in target_ids or not low<=mag<=high or not 0<=err<=plan["maximumRMagError"]
                or not number(row,"nr")>=plan["minimumRDetections"]
                or not abs(mag-number(row,"rMeanKronMag"))<=plan["maxPsfKronDifference"]
                or np.linalg.norm(xy[i])>plan["candidateRadiusArcsec"]):
            continue
        if (len(tree.query_ball_point(xy[i],plan["isolationArcsec"]))!=1
                or target_tree.query_ball_point(xy[i],plan["pairMemberDistanceArcsec"])
                or not scope["covered"]((positions[i],positions[i]),edges,plan["guardWidthArcsec"])):
            continue
        controls.append(dict(id=row["objID"],position=positions[i].tolist(),catalogMagnitude=mag))
    controls.sort(key=lambda c:int(c["id"]))
    splits = []
    for axis, key in enumerate(("ra","dec")):
        ordered = [r["id"] for r in sorted(controls,key=lambda r:(r["position"][axis],int(r["id"])))]
        a, b = ordered[:len(ordered)//2], ordered[len(ordered)//2:]
        for name, train, held in (("low",a,b),("high",b,a)):
            if set(train)&set(held) or len(train)<plan["minimumControlsPerTrainingFold"]:
                raise ValueError("Insufficient independent control split")
            splits.append(dict(axis=key,side=name,train=train,held=held))
    result = dict(schema="BKL046_ZTF_NGC663_ISOLATED_CONTROLS_V1", planSha256=PLAN,
                  cohortSha256=plan["cohortSha256"], catalogSha256=catalog["sha256"],
                  controls=controls,folds=splits,fitsRead=0,photometryMeasured=False,nativeExecutions=0)
    print(json.dumps(result,sort_keys=True,indent=2,allow_nan=False))


if __name__ == "__main__":
    main(*(Path(x) for x in sys.argv[1:]))
