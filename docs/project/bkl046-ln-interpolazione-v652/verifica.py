"""Compare explicitly named resampling hypotheses to saved LocalNormalization pixels."""
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import sys
from types import ModuleType
from zipfile import ZipFile

SPATIAL_SHA="27f88f0b1d160cd48c197eebe1d0a7d548f7ec00c2defe73e43b6b8c1552071f"


def sha(raw):
    return sha256(raw).hexdigest()


def load(file,pin):
    raw=file.read_bytes()
    assert sha(raw)==pin
    module=ModuleType("ln_spatial")
    exec(compile(raw,"ln_spatial","exec"),module.__dict__)
    return module


def load_scenes(root,spatial,kernel):
    scenes={}
    for method,folder,name,pin in spatial.PACKS:
        files=kernel.read_archive(root,f"local-normalization-{folder}-analysis-v1",name,pin,58)
        path=root/f"local-normalization-{folder}-analysis-v1"/f"Prove-LocalNormalization-{name}-v1.zip"
        with ZipFile(path) as archive:
            manifest=json.loads(archive.read(f"Archivio-LocalNormalization-{name}-v1.json"))
        source={m["source"].replace("\\","/"):m["archivePath"] for m in manifest["artifacts"]}
        receipt=json.loads(files["evidence/034-receipt.json"])
        assert receipt["build"]==1706
        for config,rows in receipt["normalizationPathsByConfiguration"].items():
            for scene,record in rows.items():
                assert record["valid"] is True
                grids=spatial.decode_xnml(files[source[record["data"]]],scene,kernel)
                before=kernel.pixels(kernel.leaf(files,scene+".xisf"))[1]
                native=kernel.pixels(files[source[record["normalized"]]])[1]
                scenes[(method,config,scene)]={"before":np.asarray(before).reshape(256,256),
                    "native":np.asarray(native).reshape(256,256),
                    **{tag:np.asarray(grids[tag][0]).reshape(32,32) for tag in spatial.GRIDS}}
    assert len(scenes)==16
    return scenes


def coordinates(mode):
    pos=np.arange(256,dtype=np.float64)
    if mode=="origin":
        return pos/8
    if mode=="endpoints":
        return pos*31/255
    if mode=="centers":
        return (pos+0.5)/8-0.5
    raise ValueError(mode)


def kernel_weights(mode,t):
    t=abs(t)
    if mode=="nearest":
        return float(t<=0.5)
    if mode=="linear":
        return max(1-t,0.0)
    if t>=2:
        return 0.0
    b,c={"bspline":(1.,0.),"catmull":(0.,0.5),"mitchell":(1/3,1/3),
        "keys_a-1":(0.,1.)}[mode]
    if t<1:
        return ((12-9*b-6*c)*t**3+(-18+12*b+6*c)*t**2+6-2*b)/6
    return ((-b-6*c)*t**3+(6*b+30*c)*t**2+(-12*b-48*c)*t+8*b+24*c)/6


def edge(index,mode):
    if mode=="clamp":
        return min(max(index,0),31)
    if mode=="mirror":
        folded=index%62
        return min(folded,62-folded)
    if mode=="reflect":
        folded=index%64
        return min(folded,63-folded)
    raise ValueError(mode)


def weight_matrix(mode,coord,boundary):
    weights=np.zeros((256,32),dtype=np.float64)
    for row,pos in enumerate(coordinates(coord)):
        base=int(np.floor(pos))
        points=[int(np.floor(pos+0.5))] if mode=="nearest" else range(base-1,base+3)
        for index in points:
            weights[row,edge(index,boundary)]+=kernel_weights(mode,pos-index)
    assert np.max(np.abs(weights.sum(axis=1)-1))<1e-14
    return weights


def interpolate(row,wy,wx=None):
    if wx is None:
        wx=wy
    return row["before"]*(wy@row["Scale"]@wx.T)+(wy@row["ZeroOffset"]@wx.T)


def metrics(output,expected):
    delta=output-expected
    a=np.abs(delta)
    return {"rmse":float(np.sqrt(np.mean(delta**2))),"maxAbs":float(np.max(a)),
            "innerRmse":float(np.sqrt(np.mean(delta[16:-16,16:-16]**2))),
            "edgeRmse":float(np.sqrt((np.sum(delta**2)-np.sum(delta[16:-16,16:-16]**2))/(65536-224**2)))}


def run(root,spatial_path,kernel_path,out):
    spatial=load(spatial_path,SPATIAL_SHA)
    scenes=load_scenes(root,spatial,spatial.reuse(kernel_path))
    training=("psf","local_scale_on","combined_spatial")
    validation=[key for key,scene in scenes.items() if key!=training and
                any(float(np.ptp(scene[tag]))>0 for tag in ("Scale","ZeroOffset"))]
    validation.sort()
    candidates=[]
    for mode,coord,boundary in product(("nearest","linear","bspline","catmull","mitchell","keys_a-1"),
                                      ("origin","endpoints","centers"),("clamp","mirror","reflect")):
        w=weight_matrix(mode,coord,boundary)
        guess=interpolate(scenes[training],w)
        candidates.append({"kernel":mode,"coordinate":coord,"boundary":boundary,
                           "development":metrics(guess,scenes[training]["native"])})
    candidates.sort(key=lambda result:result["development"]["rmse"])
    # The rankings and development case are retained for audit. Validation never ranks candidates.
    for candidate in candidates[:5]:
        w=weight_matrix(candidate["kernel"],candidate["coordinate"],candidate["boundary"])
        candidate["otherVariableGrids"]=[
            {"case":list(key),**metrics(interpolate(scenes[key],w),scenes[key]["native"])} for key in validation]
    boundary_choices=[]
    best_kernel,best_coordinate=(candidates[0][name] for name in ("kernel","coordinate"))
    for vertical,horizontal in product(("clamp","mirror","reflect"),repeat=2):
        wy=weight_matrix(best_kernel,best_coordinate,vertical)
        wx=weight_matrix(best_kernel,best_coordinate,horizontal)
        output=interpolate(scenes[training],wy,wx)
        boundary_choices.append({"vertical":vertical,"horizontal":horizontal,
            "development":metrics(output,scenes[training]["native"])})
    boundary_choices.sort(key=lambda result:result["development"]["rmse"])
    best=boundary_choices[0]
    wy=weight_matrix(best_kernel,best_coordinate,best["vertical"])
    wx=weight_matrix(best_kernel,best_coordinate,best["horizontal"])
    replay=[]
    for key in sorted(scenes):
        native=scenes[key]["native"]
        reconstruction=interpolate(scenes[key],wy,wx)
        replay.append({"case":list(key),"development":key==training,**metrics(reconstruction,native)})
    result={"schema":"BKL046-LN-spatial-interpolation-replay-v652","developmentCase":list(training),
        "otherVariableGridCases":len(validation),"candidates":candidates,"separateAxisBoundaries":boundary_choices,
        "selectedReplayOnAllModels":replay,"nativeRunsStarted":0,
        "operationalValidation":False,"archiveBuild":1706}
    with out.open("x", encoding="utf-8",newline="\n") as file:
        file.write(json.dumps(result,indent=2)+"\n")


if __name__=="__main__":
    root,spatial,kernel,runtime,out=map(Path,sys.argv[1:])
    sys.path.insert(0,str(runtime))
    import numpy as np
    assert np.__version__=="2.3.5"
    run(root,spatial,kernel,out)
