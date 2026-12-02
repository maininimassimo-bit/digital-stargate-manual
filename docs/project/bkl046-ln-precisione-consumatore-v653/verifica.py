"""Verify the numerical integration model on archived XISF files."""
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import sys
from types import ModuleType

INTERP_SHA="70e9c3981035abb911cc50e3cc0e7cbc8ccfcdc68c038808b57316d3a0976346"
CONSUMER_SHA="817a1fa1f9a04d4e58ddc9ee7783ffd6f3280d312e5e498b9a95ec4fbeb28843"


def load(path,pin):
    code=path.read_bytes()
    assert sha256(code).hexdigest()==pin
    module=ModuleType("verified_interpolator")
    module.np=np
    exec(compile(code,"verified_interpolator","exec"),module.__dict__)
    return module


def stored(array):
    return np.asarray(array, dtype="<f8").tobytes()


def quantize(array):
    return np.asarray(array,dtype="<f4").astype("<f8")


def fit(prediction, observed):
    delta=np.abs(prediction-observed)
    return {"equalSamples":int(np.count_nonzero(prediction==observed)),"maxAbs":float(delta.max()),
        "rmse":float(np.sqrt(np.mean(delta**2)))}


def audit_case(case, raw, expected, alternatives, kernel):
    packed, observed=kernel.pixels(raw)
    observed=np.asarray(observed).reshape(expected.shape)
    predicted=stored(expected)
    assert predicted==packed,case
    return {"case":case,"samplesVerifiedBitExact":observed.size,"sampleSha256":sha256(predicted).hexdigest(),
        "resultExactlyRepresentableAsFloat32":int(np.count_nonzero(quantize(observed)==observed)),
        "alternatives":{name:fit(value,observed) for name,value in alternatives.items()}}


def spatial_cases(root,spatial,model,kernel):
    scenes=model.load_scenes(root,spatial,kernel)
    wy=model.weight_matrix("bspline","origin","clamp")
    wx=model.weight_matrix("bspline","origin","reflect")
    rows=[]
    for method,folder,name,pin in spatial.PACKS:
        files=kernel.read_archive(root,f"local-normalization-{folder}-analysis-v1",name,pin,58)
        for config,route in product(spatial.CONFIGS,("raw_with_xnml","normalized_no_norm")):
            models=[scenes[method,config,name] for name in spatial.SCENES]
            source=np.array([row["native"] for row in models])
            normalized64=np.array([model.interpolate(dict(row,before=quantize(row["before"])),wy,wx)
                                   for row in models])
            qsource=quantize(normalized64) if route=="raw_with_xnml" else quantize(source)
            expected=qsource.mean(axis=0,dtype=np.float64)
            alternatives={"mean_saved_float64":source.mean(axis=0),
                          "mean_saved_float64_then_quantize":quantize(source.mean(axis=0)),
                          "sum_and_divide_float32":np.mean(qsource.astype(np.float32),axis=0).astype(np.float64)}
            if route=="raw_with_xnml":
                alternatives.update(float32_before_model_only=normalized64.mean(axis=0),
                                    float32_after_model_only=quantize(source).mean(axis=0))
            ident=f"{config}_{route}"
            rows.append(audit_case([method,config,route],kernel.leaf(files,ident+"-integration.xisf"),
                                   expected,alternatives,kernel))
    return rows


def affine_cases(root,kernel):
    files=kernel.read_archive(root,"local-normalization-consumer-analysis-v1","consumatore",CONSUMER_SHA,61)
    original={scene:np.asarray(kernel.pixels(kernel.leaf(files,scene+".xisf"))[1]) for scene in kernel.SCENES}
    saved={scene:np.asarray(kernel.pixels(kernel.leaf(files,scene+"_LN.xisf"))[1]) for scene in kernel.SCENES}
    normalized={}
    for scene,values in original.items():
        spec=kernel.read_xnml(kernel.leaf(files,scene+".xnml"),scene)
        normalized[scene]=quantize(quantize(values)*spec["Scale"]["value"]+spec["ZeroOffset"]["value"])
    selections={"raw_no_norm":quantize(list(original.values())),"normalized_no_norm":quantize(list(saved.values())),
      "raw_with_xnml":np.array(list(normalized.values())),
      "raw_missing_combined_xnml":np.array([normalized[scene] for scene in kernel.SCENES if scene!="combined"])}
    results=[]
    for name,data in selections.items():
        predicted=np.mean(data,axis=0,dtype=np.float64)
        alternatives={"multiply_by_reciprocal_after_sum":np.sum(data,axis=0,dtype=np.float64)*(1/len(data))}
        results.append(audit_case(["affine",name],kernel.leaf(files,name+"-integration.xisf"),
                                 predicted,alternatives,kernel))
    return results


def main(root,interpolation,spatial,affine,out):
    model=load(interpolation,INTERP_SHA)
    spatial=model.load(spatial,model.SPATIAL_SHA)
    kernel=spatial.reuse(affine)
    cases=spatial_cases(root,spatial,model,kernel)+affine_cases(root,kernel)
    assert len(cases)==12
    count=sum(row["samplesVerifiedBitExact"] for row in cases)
    assert count==786432
    report={"schema":"BKL046-LN-consumer-numerics-v653","build":1706,"integrationsVerified":len(cases),
            "samplesVerifiedBitExact":count,"weighting":"equal","rejection":"none",
            "model":{"inputPrecision":"Float32","xnmlCalculation":"Float64",
                     "normalizedSamplePrecisionBeforeCombine":"Float32","meanPrecision":"Float64"},
            "cases":cases,"independentRealFields":0,"newNativeRuns":0,"scientificClosure":False}
    with out.open("x", encoding="utf-8",newline="\n") as file:
        file.write(json.dumps(report,indent=2)+"\n")


if __name__=="__main__":
    root,interpolation,spatial,affine,runtime,out=map(Path,sys.argv[1:])
    sys.path.insert(0,str(runtime))
    import numpy as np
    assert np.__version__=="2.3.5"
    main(root,interpolation,spatial,affine,out)
