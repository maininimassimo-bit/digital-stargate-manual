"""Attribute support lost in matched CTE and subpixel saturation analysis."""
import ast
import hashlib
from io import BytesIO
from itertools import product
import json
from math import ceil
from pathlib import Path
import sys
from zipfile import ZipFile

archive, deps, raw_source, flc_source, geometry, recomposition, common, protocol, out = map(Path,sys.argv[1:])
plan_raw=protocol.read_bytes()
plan=json.loads(plan_raw)
archive_raw=archive.read_bytes()
assert hashlib.sha256(archive_raw).hexdigest()==plan["archiveSha256"]
with ZipFile(BytesIO(archive_raw)) as bundle:
    code=bundle.read("misura.py").decode("utf-8-sig")
    previous=bundle.read("riscontro-1.json")
    assert previous==bundle.read("riscontro-2.json")
    historic=bundle.read("protocollo.json")

base=json.loads(previous)
assert hashlib.sha256(historic).hexdigest()==base["protocolSha256"]
prefix=code[:code.index("deep_results=[]")]
prefix=prefix.replace(
    'deps, raw_source, flc_source, geometry, recomposition, common, protocol, out=map(Path,sys.argv[1:])',
    'deps, raw_source, flc_source, geometry, recomposition, common=DEPS, RAW, FLC, GEOMETRY, RECOMPOSITION, COMMON')
assert prefix.count('raw=protocol.read_bytes()')==1
prefix=prefix.replace('raw=protocol.read_bytes()','raw=HISTORIC')
env=dict(DEPS=deps,RAW=raw_source,FLC=flc_source,GEOMETRY=geometry,
         RECOMPOSITION=recomposition,COMMON=common,HISTORIC=historic)
exec(compile(prefix,"pinned_support_inputs.py","exec"),env)
np=env["np"]
aperture=env["aperture"]
n_aperture=int(aperture.sum())
threshold=ceil(n_aperture*env["geo"]["minimumApertureCoverage"])
assert n_aperture==317 and threshold==308
xx,yy=env["xx"],env["yy"]
products=("FLT","FLC")
clean=env["clean"]
rates=env["rates"]
cap=env["cap"]
analysis=[]


def count(arr):
    return int(arr.sum())


for deep,orig in enumerate(base["results"]):
    assert orig["status"]=="MEASURED"
    sc={p:env["photos"]["component"](env["samples"][p][deep][1],cap,env["cfg"]["expectedComponentPixels"])
        for p in products}
    assert np.array_equal(sc["FLT"],sc["FLC"])
    defects={}
    for p in products:
        defects[p+"_long"]=clean[p][deep]|sc[p]
        defects[p+"_short1"]=clean[p][2]
        defects[p+"_short2"]=clean[p][3]
    warped={}
    for p,g in product(products,repeat=2):
        each=[]
        for i,solution in enumerate(orig["alignment"][g],2):
            _,valid=env["warp"]["interpolator"](rates[p][i],clean[p][i],xx,yy,solution["dx"],solution["dy"])
            name=f"{p}_using_{g}_short{i-1}"
            warped[name]=valid
            each.append(valid)
        assert len(each)==2
    joint_integer=aperture&np.logical_and.reduce(list(defects.values()))
    joint=joint_integer&np.logical_and.reduce(list(warped.values()))
    assert count(joint)==orig["matchedPixels"]
    failures={}
    all_masks=defects|warped
    for name,value in all_masks.items():
        others=np.logical_and.reduce([mask for tag,mask in all_masks.items() if tag!=name])
        failures[name]=dict(individuallyLost=count(aperture&~value),uniqueLost=count(aperture&others&~value))
    levels={}
    for p in products:
        prev=aperture&np.logical_and.reduce([v for k,v in defects.items() if k.startswith(p+"_")])
        fit=prev&np.logical_and.reduce([v for k,v in warped.items() if k.startswith(f"{p}_using_{p}_")])
        levels[p]=dict(integer=count(prev),ownAlignment=count(fit),ownAlignmentCoverageMeetsDiagnostic=count(fit)>=threshold)
    analysis.append(dict(exposure=orig["exposure"],aperture=n_aperture,thresholdPixels=threshold,
                         jointInteger=count(joint_integer),jointWarped=count(joint),lossesByMask=failures,byProduct=levels))
report=dict(schema=plan["schema"],protocolSha256=hashlib.sha256(plan_raw).hexdigest(),
            originalReportSha256=hashlib.sha256(previous).hexdigest(),reproducesOriginalSupport=True,
            results=analysis,scientificClosures=0,nativeExecutions=0)
with out.open("x",encoding="utf-8",newline="\n") as f:
    json.dump(report,f,indent=2,sort_keys=True,allow_nan=False)
    f.write("\n")
print(json.dumps([{k:r[k] for k in ("exposure","jointInteger","jointWarped","byProduct")} for r in analysis]))
