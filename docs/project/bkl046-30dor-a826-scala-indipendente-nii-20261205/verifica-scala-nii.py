"""Test whether the A826 H-alpha contrast persists under adjacent [N II] scaling."""
from hashlib import file_digest
import json
from pathlib import Path
import runpy
import sys
import tempfile

root,work,runtime,scipy,output=map(Path,sys.argv[1:])


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream,"sha256").hexdigest()


parent=root/"BKL046-30Dor-A826-residuo-ha-oh-20261205/verifica-residuo-ha-oh.py"
if digest(parent)!="cb75145e852c76ec2443e12b5fc6ce3f9e86c13ad7e0325a61446294e79a39e5":
    raise ValueError("Frozen A826 residual calculation differs")
with tempfile.TemporaryDirectory(prefix="A826-NII-scale-",dir=work) as temporary:
    temp=Path(temporary)/"reference.json"
    old=sys.argv
    try:
        sys.argv=[str(parent),str(root),str(work),str(runtime),str(scipy),str(temp)]
        evidence=runpy.run_path(str(parent))
    finally:
        sys.argv=old
    if digest(temp)!="f70c2db3b1962e30558e5055965c326ea8855fee5edf8e405d2124255f0bbe8a":
        raise ValueError("Replayed control differs from published residual evidence")

np=evidence["np"]
nii=evidence["nii"]
ha_shapes=evidence["ha_shapes"]
oh_shapes=evidence["oh_shapes"]
calc=evidence["model_group"]
wave=evidence["wave"]
regions=nii["regions"]


def line_strength(record,line,group="joint"):
    fit=record["joint"] if group=="joint" else record["individual"][line]
    if not fit["valid"]:
        raise ValueError("Invalid [N II] control fit")
    peak=fit["lines"][line]["peak"]
    width=fit["widthKmS"]
    return peak*width  # the fixed conversion to integrated flux cancels in each line ratio


def evaluate(signal):
    contrasts={str(n):float(signal[5]-.5*(signal[5-n]+signal[5+n])) for n in (1,2)}
    fits=[]
    for sigma,h in ha_shapes.items():
        for shift,o in oh_shapes.items():
            report=calc(signal,h,o)
            fits.append({"haSigmaA":sigma,"ohShiftA":shift,"ha":report["ha"]["rmsHeldOutCore"],
                         "oh":report["oh"]["rmsHeldOutCore"],"joint":report["joint"]["rmsHeldOutCore"],
                         "haSignedAmplitude":report["ha"]["signedAmplitudes"][0]})
    return {"coreContrast":contrasts,"heldOutCases":fits,"difference":signal.tolist()}


report={}
for method in ("nearest","bilinear"):
    for name in regions:
        valid,data=evidence["spectral_values"](method,regions[name])
        records=nii["results"][method][name]["cubes"]
        if nii["results"][method][name]["commonSpaxels"]!=valid:
            raise ValueError("Residual and [N II] reference support differ")
        group={}
        for test,reference in (("A826","A785"),("A826","A818"),("A785","A818")):
            goal,side=data[test]
            ref,ref_side=data[reference]
            identifier=f"{test}-{reference}"
            scales={"equal":1.,"sidebands":float(side@ref_side/(ref_side@ref_side))}
            for line in ("NII6548","NII6583"):
                scales[line]=line_strength(records[test],line)/line_strength(records[reference],line)
                scales[line+"Independent"]=line_strength(records[test],line,"single")/line_strength(records[reference],line,"single")
            scales["NIIGeometricMean"]=float(np.sqrt(scales["NII6548"]*scales["NII6583"]))
            measured={key:{"scale":value,**evaluate(goal-value*ref)} for key,value in scales.items()}
            group[identifier]=measured
        report[f"{method}/{name}"]={"validSpatialPixels":valid,"pairs":group}

synthetic_spectrum=np.array([5.,7.,6.,8.,12.,16.,12.,8.,6.,7.,5.])
scale=.41
fake_signal=scale*synthetic_spectrum-scale*synthetic_spectrum
if (any(v!=0 for v in evaluate(fake_signal)["coreContrast"].values())
    or any(case["haSignedAmplitude"]!=0 for case in evaluate(fake_signal)["heldOutCases"])):
    raise ValueError("Common-line scale did not remove the synthetic multiplicative difference")
result={"wavelengthAngstrom":wave.tolist(),"results":report,
        "scope":"observed residual after rescaling by adjacent [N II] amplitudes",
        "scaleAssumption":"repeat line ratios provide an empirical same-aperture flux scale",
        "usesCelestialSameSupport":True,"scientificEquivalenceVerified":False}
with output.open("x",encoding="utf-8",newline="\n") as out:
    json.dump(result,out,sort_keys=True,indent=2)
    out.write("\n")
print(json.dumps({area:{pair:{k:v["coreContrast"]["2"] for k,v in scales.items()}
                        for pair,scales in item["pairs"].items()}
                  for area,item in report.items() if area.endswith("target25")}))