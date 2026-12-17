from hashlib import sha256
import json
from pathlib import Path
import sys

SOURCE_PIN = "cbe45bac1b7f69364899eb2ac45175e352e36ad09b0b57c2c92c030cf4e9efd9"
PHASES = ((0,0),(8,0),(0,8),(8,8),(4,12))
SIDES = (1,3,7)
EXPOSURES = ("pointed","offset")
PIXEL_LIMIT = 2e-7
VARIANCE_LIMIT = 1e-5
SCHEMA = "BKL046_IGAPS_BILINEAR_RESULT_INVENTORY_V1"

sys.path.insert(0,sys.argv.pop(1))
import numpy as np


def sha(raw):
    return sha256(raw).hexdigest()


def encoded(value):
    return (json.dumps(value,indent=2,sort_keys=True,allow_nan=False)+"\n").encode()


def save(path,value):
    with path.open("xb") as out:
        out.write(encoded(value))


def relative_bytes(folder, name):
    path = folder/name
    if Path(name).name != name or path.is_symlink():
        raise ValueError("OPERATOR_PATH_INVALID")
    return path.read_bytes()


def source_cases(folder):
    raw = (folder/"manifest-scienza.json").read_bytes()
    if sha(raw)!=SOURCE_PIN:
        raise ValueError("INPUT_MANIFEST_SHA256")
    manifest=json.loads(raw)
    cases=manifest["cases"]
    if (manifest["geometry"]!=[64,64] or manifest["interior"]!=[1,63]
        or len(cases)!=266 or len({c["id"] for c in cases})!=266):
        raise ValueError("INPUT_MANIFEST_DOMAIN")
    return cases


def frame(folder, info, shape, error):
    raw = relative_bytes(folder,info["name"])
    if len(raw)!=4*shape**2 or len(raw)!=info["bytes"] or sha(raw)!=info["sha256"]:
        raise ValueError(error)
    return np.frombuffer(raw,dtype="<f4").astype(np.float64).reshape(shape,shape)


def name_for(case,exposure,dx,dy):
    return f"{case['id']}-{exposure}-px{dx}-py{dy}.f32"


def expected_frames(case,folder):
    inputs={e:frame(folder,case["inputs"][e],64,"INPUT_BYTES_OR_HASH") for e in EXPOSURES}
    for dx,dy in PHASES:
        fx,fy=dx/16,dy/16
        for e,patch in inputs.items():
            reference=np.zeros((62,62))
            for y,wy in enumerate((1-fy,fy)):
                for x,wx in enumerate((1-fx,fx)):
                    reference+=wy*wx*patch[1+y:63+y,1+x:63+x]
            yield dx,dy,e,reference


def expected_names(cases):
    return {name_for(c,e,x,y) for c in cases for x,y in PHASES for e in EXPOSURES}


def inventory(cases,folder):
    top=json.loads((folder/"uscite.json").read_bytes())
    if top["schema"]!=SCHEMA or top["inputManifestSha256"]!=SOURCE_PIN:
        raise ValueError("OUTPUT_MANIFEST_BINDING")
    rows=top["images"]
    names=expected_names(cases)
    entries={r["name"]:r for r in rows}
    actual={p.name for p in folder.iterdir() if p.name!="uscite.json"}
    if len(rows)!=len(names) or entries.keys()!=names or actual!=names:
        raise ValueError("OUTPUT_SET_EXACTNESS")
    return entries


def compare(source,folder):
    cases=source_cases(source)
    rows=inventory(cases,folder)
    output=[]
    for c in cases:
        grouped={}
        for dx,dy,e,expected in expected_frames(c,source/"ingressi"):
            name=name_for(c,e,dx,dy)
            actual=frame(folder,rows[name],62,"OUTPUT_BYTES_OR_HASH")
            if not np.isfinite(actual).all() or actual.min()<0 or actual.max()>1:
                raise ValueError("OUTPUT_SAMPLE_INVALID")
            error=float(np.max(np.abs(actual-expected)))
            grouped.setdefault((dx,dy),{})[e]=(error,actual)
        expected_variance={tuple(r["phase16"]):r["differenceVariance"] for r in c["reference"]}
        for phase,images in grouped.items():
            a,b=(images[e][1] for e in EXPOSURES)
            difference=(a-b)*c["decodeScale"]/np.sqrt(2)
            metrics={}
            for side in SIDES:
                windows=np.lib.stride_tricks.sliding_window_view(
                    difference,(side,side))[::side+2,::side+2]
                observed=float(np.var(windows.sum(axis=(-2,-1)),ddof=1))
                exp=expected_variance[phase][str(side)]
                relative=abs(observed/exp-1)
                metrics[str(side)]=dict(observed=observed,expected=exp,error=relative,
                                         passed=relative<=VARIANCE_LIMIT)
            pixels={e:images[e][0] for e in EXPOSURES}
            passed=max(pixels.values())<=PIXEL_LIMIT and all(m["passed"] for m in metrics.values())
            output.append(dict(id=c["id"],phase16=phase,pixelMaxAbsError=pixels,
                               apertureVariance=metrics,passed=passed))
    if len(output)!=1330:
        raise ValueError("OUTPUT_COVERAGE")
    failures=sum(not row["passed"] for row in output)
    return dict(schema="BKL046_IGAPS_BILINEAR_NUMERIC_COMPARISON_V1",inputManifestSha256=SOURCE_PIN,
                classification="NUMERICAL_ONLY",allPassed=failures==0,failures=failures,
                images=len(rows),varianceComparisons=len(output)*3,rows=output)


def fixture(source,folder):
    folder.mkdir()
    images=[]
    for c in source_cases(source):
        for dx,dy,e,expected in expected_frames(c,source/"ingressi"):
            name=name_for(c,e,dx,dy)
            raw=expected.astype("<f4").tobytes()
            with (folder/name).open("xb") as out:
                out.write(raw)
            images.append(dict(name=name,bytes=len(raw),sha256=sha(raw)))
    save(folder/"uscite.json",dict(schema=SCHEMA,inputManifestSha256=SOURCE_PIN,images=images))


if __name__=="__main__":
    mode,source,folder,*report=sys.argv[1:]
    if mode=="fixture" and not report:
        fixture(Path(source),Path(folder))
    elif mode=="compare" and len(report)==1:
        result=compare(Path(source),Path(folder))
        save(Path(report[0]),result)
        raise SystemExit(0 if result["allPassed"] else 2)
    else:
        raise SystemExit("Usage: compare|fixture SOURCE OUTPUT [REPORT]")
