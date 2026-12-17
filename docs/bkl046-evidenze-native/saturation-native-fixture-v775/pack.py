from hashlib import sha256
import ast
import json
from pathlib import Path
import sys

base, selection, raw, pam, packages, extras, growth, prior, flux_ledger, repair_src, repair_ledger, out=map(Path,sys.argv[1:])
def pin(path,digest):
    value=path.read_bytes()
    if sha256(value).hexdigest()!=digest:
        raise ValueError(f"{path.name} pin mismatch")
    return value

engine=pin(prior,"9eee546c2a6a116d3bf957b632a69e9222f629a2d7571a44ea7138e1c2c0ca1e").decode()
repair=pin(repair_src,"a2eabfbbf87954c7187709224fdf10bcd5426fafcb5aebc8cedf7f7878934cb9")
oracle=json.loads(pin(repair_ledger,"859c06e24d21a0e295b272fc2c2c18897b4dec5f647b360747160afeFd3ffe1d".lower()))
if engine.count("\nrows=[]")!=1:
    raise ValueError("Pinned engine boundary")
sys.argv=[str(prior),str(base),str(selection),str(raw),str(pam),str(packages),str(out),str(extras),str(growth)]
ns={"__name__":"fixed_engine"}
exec(compile(engine.split("\nrows=[]")[0],str(prior),"exec"),ns)
np=ns["np"]
helpers={"normalize","weight_for","score","jumps","peaks"}
defs=[node for node in ast.parse(repair).body if isinstance(node,ast.FunctionDef) and node.name in helpers]
if len(defs)!=len(helpers):
    raise ValueError("Missing scored repair convention")
env={"ns":ns,"np":np}
exec(compile(ast.Module(body=defs,type_ignores=[]),str(repair_src),"exec"),env)
locations={tuple(r["referencePixel"]) for r in json.loads(pin(flux_ledger,
    "baac8d04375405e501372ccfef16bb3cefc3a4d30ecc37f19e92bd91b700d46f"))["rows"]
    if r["group"]=="REPEATED_COLUMN_CANDIDATE" and r["measurements"][0]["status"]=="OK"}
if len(oracle["rows"])!=32 or len(locations)!=4:
    raise ValueError("Scenario count")
names={}

def plane(a,mask=False):
    if a.shape!=(45,45) or not np.isfinite(a).all() or a.min()<0 or a.max()>1:
        raise ValueError("Out-of-range plane")
    pv=np.pad(a,((9,10),(9,10)),constant_values=0 if mask else .5).astype("<f4")
    b=pv.tobytes(order="C")
    h=sha256(b).hexdigest()
    leaf=names.get(h)
    if leaf is None:
        leaf=f"plane-{len(names)+1:03}.f32"
        with (out/leaf).open("xb") as file:
            file.write(b)
        names[h]=leaf
    assert len(b)==16384 and (out/leaf).read_bytes()==b
    return {"name":leaf,"sha256":h},pv[9:54,9:54].astype(float)

manifest=[]
methods=("long_only","core_only","trail_hard","trail_taper_two","trail_taper_three")
largest=0.0
for row in oracle["rows"]:
    key=tuple(row["pixel"])
    if key not in locations:
        raise ValueError("Scenario star changed")
    frames=ns["stamps"](np.asarray(key))
    ap,_=ns["region_for"](frames,True,5,2,70000)
    stem,_=ns["region_for"](frames,True,3,1,70000)
    if ap is None or stem is None:
        raise ValueError("Reference aperture missing")
    indices=[ns["ordered_ids"].index(root) for root in row["roots"]]
    normalized=[env["normalize"](frames[i],ns["times"][i],ns["ring"]&~ap) for i in indices]
    scale=2.1*max(np.max(np.abs(a)) for a,_ in normalized)
    valid=np.logical_and.reduce([d==0 for _,d in normalized])
    pixels,decoded=[],[]
    for a,_ in normalized:
        identity,readback=plane(.5+a/scale)
        pixels.append(identity)
        decoded.append((readback-.5)*scale)
    guide,ref,long=decoded
    synthetic=[np.zeros_like(ap,float),(ns["rsq"]<=9).astype(float),env["weight_for"](stem,0),
               env["weight_for"](stem,2),env["weight_for"](stem,3)]
    weights={}
    for name,w in zip(methods,synthetic):
        identity,decoded_mask=plane(w,True)
        weights[name]=identity
        expected=row["methods"][name]
        obtained={"status":"REPLACEMENT_SUPPORT_DQ"} if np.any((decoded_mask>0)&~valid) else \
                 env["score"](long+(guide-long)*decoded_mask,ref,valid,ap,stem)
        if expected["status"]!=obtained["status"]:
            raise ValueError("Quantized status differs")
        if expected["status"]=="OK":
            for metric in ("peakCount","referencePeakCount"):
                if expected[metric]!=obtained[metric]:
                    raise ValueError("Quantized peak count differs")
            for metric in ("apertureRelativeError","coreRmsRelativeToReferencePeak","boundaryGradientRmsRelativeToReferencePeak"):
                largest=max(largest,abs(expected[metric]-obtained[metric]))
    manifest.append({"pixel":list(key),"roots":row["roots"],"scale":float(scale),"guideReferenceLong":pixels,
                     "support":plane(valid,True)[0],"aperture":plane(ap,True)[0],
                     "trailBoundary":plane(stem,True)[0],"weights":weights,"expected":row["methods"]})

if len(manifest)!=32 or largest>=1e-5:
    raise ValueError(f"Float32 fixture tolerance failure {largest}")
report={"schema":"bkl046-saturation-repair-image-fixture-v1","width":64,"height":64,"channels":1,
        "type":"float32-little-endian","dataOriginPixels":[9,9],"dataSizePixels":[45,45],
        "decode":"(sample - 0.5) * scenario.scale; masks are unscaled",
        "metricAbsoluteSerializationTolerance":1e-5,"maximumObservedSerializationDifference":largest,
        "scenarios":manifest,"uniquePlanes":len(names),"nativeExecuted":False,"scientificClosures":0}
(out/"fixture.json").write_text(json.dumps(report,indent=2,sort_keys=True),encoding="utf-8")
print(json.dumps({"scenarios":len(manifest),"planes":len(names),"serializationError":largest}))